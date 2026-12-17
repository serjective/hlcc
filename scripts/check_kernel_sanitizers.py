#!/usr/bin/env python3
"""Builds the Linux kernel with each of its sanitizers, compiled by hlcc, and runs their own tests.

    check_kernel_sanitizers.py [--vm NAME] [--tree DIR] [--work DIR] [--backend osu] [--only KIND[,KIND]] EMULATOR INITRAMFS

Runs in the lima machine as scripts/check_kernel.py does (same --vm, --tree,
--work and pinned source). KIND is one of

    kasan    generic KASAN, inline checks with the stack instrumented, and KCOV
    swtags   KASAN with software tags (pointer tags in the top byte)
    kcsan    KCSAN, the data race detector
    ubsan    UBSAN's checks for undefined behaviour

and all four are built by default, one after the other, in one directory of
the machine ($WORK/sanitizer, about 3 GB, replaced each time). Each is the
kernel's defconfig without debug information plus the sanitizer and its KUnit
suite, built as an Image only (no modules; for ubsan only the kernel's test
module, lib/test_ubsan.ko, which is a module only). The check:

  1. The configuration took the sanitizer: the compiler probes passed and
     the options are on, and a compile command carries the sanitizer's flags.
  2. The image boots in skopjemu (EMULATOR, with the BusyBox INITRAMFS) and
     the sanitizer's KUnit suite, run at boot, reports no failure. KASAN's
     suite makes bad accesses on purpose and checks that each is reported.
  3. kasan and swtags: no KASAN report outside the suite, in the rest of the
     boot and a short workload; a false report would show a miscompile.
     kasan: a program built by hlcc (tests/kernel/kcov_probe.c) collects
     KCOV coverage of a system call from a disk image.
     kcsan: the boot self test passes.
     ubsan: the boot makes no UBSAN report but the one the emulator causes
     (its PL011 serial port has no clock rate, and pl011_console_get_options
     divides by divisor registers that read 0); test_ubsan.ko, loaded from a
     disk image, gets each report GCC's build gets.
"""
import pathlib
import re
import select
import os
import subprocess
import sys
import time

from check_kernel import SHA256, URL, VERSION

HERE = pathlib.Path(__file__).resolve().parent
BACKEND = ""
PROMPT = b"skopjemu-linux# "
BOX = "/bin/busybox"
COMMON = ["# CONFIG_DEBUG_INFO is not set", "CONFIG_DEBUG_INFO_NONE=y", "CONFIG_KUNIT=y", "CONFIG_FTRACE=y", "CONFIG_ENABLE_DEFAULT_TRACERS=y"]
KINDS = {
    "kasan": {
        "fragment": ["CONFIG_KASAN=y", "CONFIG_KASAN_GENERIC=y", "CONFIG_KASAN_INLINE=y", "CONFIG_KASAN_KUNIT_TEST=y",
                     "CONFIG_KCOV=y", "CONFIG_KCOV_INSTRUMENT_ALL=y"],
        "required": ["KASAN", "KASAN_GENERIC", "KASAN_INLINE", "KASAN_STACK", "KASAN_KUNIT_TEST", "CC_HAS_KASAN_MEMINTRINSIC_PREFIX", "KCOV"],
        "flags": ["-fsanitize=kernel-address", "-fasan-shadow-offset=", "-fsanitize-coverage=trace-pc"],
        "suite": "kasan",
    },
    "swtags": {
        "fragment": ["CONFIG_KASAN=y", "CONFIG_KASAN_SW_TAGS=y", "CONFIG_KASAN_INLINE=y", "CONFIG_KASAN_KUNIT_TEST=y"],
        "required": ["KASAN", "KASAN_SW_TAGS", "KASAN_KUNIT_TEST"],
        "flags": ["-fsanitize=kernel-hwaddress"],
        "suite": "kasan",
    },
    "kcsan": {
        "fragment": ["CONFIG_EXPERT=y", "CONFIG_KCSAN=y", "CONFIG_KCSAN_SELFTEST=y", "CONFIG_KCSAN_KUNIT_TEST=y"],
        "required": ["KCSAN", "KCSAN_SELFTEST", "KCSAN_KUNIT_TEST"],
        "flags": ["-fsanitize=thread"],
        "suite": "kcsan",
    },
    "ubsan": {
        "fragment": ["CONFIG_UBSAN=y", "CONFIG_UBSAN_BOUNDS=y", "CONFIG_UBSAN_SHIFT=y", "CONFIG_UBSAN_DIV_ZERO=y",
                     "CONFIG_UBSAN_UNREACHABLE=y", "CONFIG_UBSAN_BOOL=y", "CONFIG_UBSAN_ENUM=y", "CONFIG_TEST_UBSAN=m"],
        "required": ["UBSAN", "UBSAN_BOUNDS", "UBSAN_BOUNDS_STRICT", "UBSAN_ARRAY_BOUNDS", "UBSAN_SHIFT", "UBSAN_DIV_ZERO",
                     "UBSAN_UNREACHABLE", "UBSAN_BOOL", "UBSAN_ENUM", "TEST_UBSAN"],
        "flags": ["-fsanitize=bounds-strict", "-fsanitize=array-bounds", "-fsanitize=shift", "-fsanitize=integer-divide-by-zero",
                  "-fsanitize=unreachable", "-fsanitize=bool"],
        "suite": None,
    },
}
# What test_ubsan.ko must get reported, as GCC's build of it does. Its left
# shift that overflows is not reported (the kernel builds with
# -fno-strict-overflow), nor its enumeration (GCC checks none in C).
UBSAN_REPORTS = ["shift exponent -1 is negative", "index 4 is out of range for type 'int [4]'",
                 "index -1 is out of range for type 'int [4]'", "load of value 255 is not a valid value for type '_Bool'"]
# The one report of the boot itself, caused by the emulator (see above).
UBSAN_EMULATOR = "amba-pl011.c:2380"
PROBES = {"kasan": "kcov", "ubsan": "ubsan"}

GUEST = r"""
set -eu
TREE="$1"; WORK="$2"; VERSION="$3"; SHA256="$4"; URL="$5"; FRAGMENT="$6"; REQUIRED="$7"; FLAGS="$8"; PROBE="$9"
HLCC="$TREE/build/release/hlcc"
[ -x "$HLCC" ] || { echo "no hlcc at $HLCC: build it in the machine first" >&2; exit 2; }
mkdir -p "$WORK/bin" "$WORK/src"
ln -sf "$HLCC" "$WORK/bin/hlcc-cc"
cd "$WORK"
if [ ! -f "linux-$VERSION.tar.xz" ]; then curl -sSLO "$URL"; fi
echo "$SHA256  linux-$VERSION.tar.xz" | sha256sum -c - >/dev/null
[ -d "src/linux-$VERSION" ] || tar -C src -xf "linux-$VERSION.tar.xz"
OUT="$WORK/sanitizer"
rm -rf "$OUT"; mkdir -p "$OUT"
run() { make -C "$WORK/src/linux-$VERSION" ARCH=arm64 O="$OUT" CC="$WORK/bin/hlcc-cc -fintegrated-as -fgnuc-version=12.4.0" KCFLAGS=-Wno-unknown-warning-option "$@"; }
run defconfig >/dev/null
echo "$FRAGMENT" | tr ';' '\n' >> "$OUT/.config"
run olddefconfig >/dev/null 2>&1
missing=""
# Built in, or a module (lib/test_ubsan.ko can only be one).
for option in $REQUIRED; do grep -q "^CONFIG_$option=[ym]" "$OUT/.config" || missing="$missing $option"; done
[ -z "$missing" ] || { echo "off in the configuration:$missing" >&2; exit 1; }
targets=Image
[ "$PROBE" = ubsan ] && targets="Image lib/test_ubsan.ko"
if ! run -j"$(nproc)" $targets > "$WORK/sanitizer.log" 2>&1; then
    grep -a -E "error|Error" "$WORK/sanitizer.log" | head -20 >&2
    exit 1
fi
for flag in $FLAGS; do
    grep -q -- "$flag" "$OUT/fs/.namei.o.cmd" || { echo "fs/namei.o was compiled without $flag" >&2; exit 1; }
done
if [ "$PROBE" != none ]; then
    staging=$(mktemp -d)
    if [ "$PROBE" = kcov ]; then "$HLCC" cc -O2 -static -Wall -Werror -o "$staging/kcov_probe" "$TREE/tests/kernel/kcov_probe.c"; fi
    if [ "$PROBE" = ubsan ]; then cp "$OUT/lib/test_ubsan.ko" "$staging/"; fi
    rm -f "$WORK/sanitizer-probe.img"; truncate -s 8M "$WORK/sanitizer-probe.img"
    mkfs.ext4 -q -d "$staging" "$WORK/sanitizer-probe.img"
    rm -rf "$staging"
fi
echo "image=$(stat -c %s "$OUT/arch/arm64/boot/Image")"
"""


def guest(vm, command, **extra):
    return subprocess.run(["limactl", "shell", vm, "--", "bash", "-c", command], **extra)


def fail(kind, message, console=b""):
    tail = console[-3000:].decode("utf-8", "replace") if console else ""
    sys.exit(f"FAIL kernel sanitizers ({kind}): {message}" + (f"\n--- console ---\n{tail}" if tail else ""))


def boot(kind, emulator, image, initramfs, disk, commands, seconds):
    """Boots the image, waits for the shell, runs the commands; returns the console text and each answer."""
    arguments = [emulator, "--machine", "virt-aarch64-v2", "--cpus", "4", "--ram-mib", "1024", "--kernel", str(image),
                 "--initrd", initramfs, "--timeout-ms", str(seconds * 1000)]
    if disk:
        arguments += ["--disk", str(disk), "--disk-format", "raw", "--disk-ephemeral"]
    machine = subprocess.Popen(arguments, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    seen = bytearray()

    def wait_for(text, limit):
        start = len(seen)
        deadline = time.time() + limit
        while text not in seen[start:]:
            if time.time() > deadline:
                machine.kill()
                fail(kind, f"no {text!r} within {limit} s", bytes(seen))
            ready, _, _ = select.select([machine.stdout], [], [], 0.2)
            if ready:
                data = os.read(machine.stdout.fileno(), 65536)
                if not data:
                    fail(kind, f"the emulator ended before {text!r}", bytes(seen))
                seen.extend(data)
        return bytes(seen[start:])

    console = wait_for(PROMPT, seconds).decode("utf-8", "replace").replace("\r", "")
    answers = []
    for command in commands:
        machine.stdin.write(command.encode() + b"\n")
        machine.stdin.flush()
        answers.append(wait_for(PROMPT, 60).decode("utf-8", "replace").replace("\r", ""))
    machine.stdin.write(b"poweroff -f\n")
    machine.stdin.flush()
    try:
        machine.wait(timeout=30)
    except subprocess.TimeoutExpired:
        machine.kill()
        fail(kind, "the machine did not power off", bytes(seen))
    return console, answers


def suite_result(kind, suite, console):
    """The KUnit summary of the suite: pass, fail, skip, total; and the console split at the suite."""
    begin = console.find(f"# Subtest: {suite}")
    summary = re.search(rf"# {suite}: pass:(\d+) fail:(\d+) skip:(\d+) total:(\d+)", console)
    if begin < 0 or not summary:
        fail(kind, f"the KUnit suite '{suite}' did not run to its end", console.encode())
    counts = [int(group) for group in summary.groups()]
    return counts, console[:begin] + console[summary.end():]


def check(kind, vm, tree, work, emulator, initramfs):
    settings = KINDS[kind]
    probe = PROBES.get(kind, "none")
    guest(vm, "cat > /tmp/hlcc-kernel-sanitizer.sh", input=GUEST.replace("hlcc-cc -fintegrated-as", f"hlcc-cc {BACKEND}-fintegrated-as").encode(), check=True)
    parts = [";".join(COMMON + settings["fragment"]), " ".join(settings["required"]), " ".join(settings["flags"]), probe]
    command = f"bash /tmp/hlcc-kernel-sanitizer.sh {tree} {work} {VERSION} {SHA256} {URL} " + " ".join(f"'{part}'" for part in parts)
    built = guest(vm, command, stdout=subprocess.PIPE)
    answer = built.stdout.decode(errors="replace").strip().splitlines()
    if built.returncode != 0 or not answer:
        fail(kind, "the build did not finish; see the messages above and sanitizer.log in the work directory of the machine")
    home = guest(vm, f"echo {work}", stdout=subprocess.PIPE, check=True).stdout.decode().strip()
    local = HERE.parent / "build" / "kernel"
    local.mkdir(parents=True, exist_ok=True)
    quiet = {"check": True, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    image = local / f"Image-{kind}"
    subprocess.run(["limactl", "copy", f"{vm}:{home}/sanitizer/arch/arm64/boot/Image", str(image)], **quiet)
    disk = None
    if probe != "none":
        disk = local / "sanitizer-probe.img"
        subprocess.run(["limactl", "copy", f"{vm}:{home}/sanitizer-probe.img", str(disk)], **quiet)
    commands = []
    if probe == "kcov":
        commands.append(f"mount -t debugfs none /sys/kernel/debug; {BOX} mkdir -p /p && mount -t ext4 /dev/vda /p && /p/kcov_probe")
    if probe == "ubsan":
        commands.append(f"{BOX} mkdir -p /p && mount -t ext4 /dev/vda /p && {BOX} insmod /p/test_ubsan.ko; {BOX} dmesg | {BOX} grep -E 'UBSAN:|out of range|exponent|shift of|load of value'")
    commands += [f"{BOX} seq 1 5000 | {BOX} md5sum",
                 f"{BOX} mkdir -p /t && mount -t tmpfs none /t && {BOX} seq 1 20000 > /t/n && {BOX} sort -rn /t/n | {BOX} head -1"]
    console, answers = boot(kind, emulator, image, initramfs, disk, commands, 600)
    if "Linux version" not in console or "hlcc" not in console.split("Linux version", 1)[1].splitlines()[0]:
        fail(kind, "the kernel does not say that hlcc compiled it", console.encode())
    rest = console
    details = ""
    if settings["suite"]:
        counts, rest = suite_result(kind, settings["suite"], console)
        passed, failed, skipped, total = counts
        if failed != 0 or passed == 0:
            failures = re.findall(r"not ok \d+ (\S+)", console)
            fail(kind, f"KUnit '{settings['suite']}': {passed} passed, {failed} failed ({', '.join(failures[:12])}), {skipped} skipped")
        details = f"KUnit {settings['suite']}: {passed} passed, {skipped} skipped of {total}"
    afterwards = "".join(answers)
    for bad in ["Kernel panic", "Unable to handle", "Internal error", "Oops"]:
        if bad in rest or bad in afterwards:
            fail(kind, f"the console says '{bad}'", console.encode())
    if kind in ("kasan", "swtags"):
        outside = rest.count("BUG: KASAN") + afterwards.count("BUG: KASAN")
        if outside != 0:
            fail(kind, f"{outside} KASAN reports outside the KUnit suite", console.encode())
        details += "; no KASAN report outside it"
    if probe == "kcov":
        found = re.search(r"kcov: (\d+) pcs, all in the kernel", answers[0])
        if not found:
            fail(kind, f"the KCOV probe said: {answers[0].strip()[-300:]}")
        details += f"; KCOV recorded {found.group(1)} pcs of one system call"
    if probe == "ubsan":
        booted = [line for line in console.splitlines() if "UBSAN:" in line and UBSAN_EMULATOR not in line]
        if booted:
            fail(kind, f"{len(booted)} UBSAN reports at boot, the first: {booted[0].strip()}", console.encode())
        missing = [report for report in UBSAN_REPORTS if report not in answers[0]]
        if missing:
            fail(kind, f"test_ubsan.ko was not reported for: {'; '.join(missing)}", answers[0].encode())
        details = f"no UBSAN report at boot but the emulator's {UBSAN_EMULATOR}; test_ubsan.ko got its {len(UBSAN_REPORTS)} reports"
    if kind == "kcsan":
        if not re.search(r"kcsan: selftest: (\d+)/\1 tests passed", console):
            fail(kind, "the KCSAN self test did not pass", console.encode())
        details += "; boot self test passed"
    if "a5a208cd26b07cadade3450fe14d1d93" not in answers[-2] or "20000" not in answers[-1]:
        fail(kind, "the workload did not give its answers", console.encode())
    print(f"runs   {kind}: {answer[-1]}; {details}")


def main():
    arguments = sys.argv[1:]
    vm, tree, work, only = "default", "~/hlcc-linux", "~/kernel-hlcc", list(KINDS)
    while len(arguments) > 2:
        option = arguments.pop(0)
        if option == "--vm":
            vm = arguments.pop(0)
        elif option == "--tree":
            tree = arguments.pop(0)
        elif option == "--work":
            work = arguments.pop(0)
        elif option == "--backend" and arguments[:1] == ["osu"]:
            arguments.pop(0)
            global BACKEND
            BACKEND = "--backend=osu "
        elif option == "--only":
            only = arguments.pop(0).split(",")
        else:
            sys.exit(__doc__)
    if len(arguments) != 2 or any(kind not in KINDS for kind in only):
        sys.exit(__doc__)
    emulator, initramfs = arguments
    for kind in only:
        check(kind, vm, tree, work, emulator, initramfs)
    print(f"PASS kernel sanitizers{' with Osu' if BACKEND else ''} ({', '.join(only)})")


if __name__ == "__main__":
    main()
