#!/usr/bin/env python3
"""Builds the Linux kernel's own Arm64 defconfig, unchanged, with hlcc.

    check_kernel_defconfig.py [--vm NAME] [--tree DIR] [--work DIR] [--backend osu]
                              [--boot EMULATOR INITRAMFS]

Runs in the lima machine as scripts/check_kernel.py does (same --vm, --tree
and --work, same pinned source). The configuration is the kernel's
"defconfig" with nothing switched off, debug information included. The check:

  1. The features the kernel enables only when the compiler passes its
     probes are on (asm goto with outputs, pointer authentication, the
     per-task stack canary, LSE atomics, ...). With gcc in the machine, the
     configuration is compared with gcc's: the two may differ only in the
     names and versions of the compiler and the assembler.
  2. The kernel, its 1,300 modules and vmlinux with DWARF build; no other C
     compiler took part; LLVM's DWARF verifier (when the machine has
     llvm-dwarfdump) passes on sample objects; addr2line names
     start_kernel's definition in init/main.c.
  3. With --boot, the image is copied out and booted by
     scripts/check_kernel_boot.py, then a test disk with these modules is
     made (scripts/make_kernel_test_disk.sh) and
     scripts/check_kernel_devices.py runs the devices, modules, Btrfs RAID6
     and network on it.

With --backend osu every C and assembly file is compiled and assembled by
Osu, hlcc's own backend, in a build directory of its own (defconfig-osu).

The build takes about 16 minutes on four processors, the whole check about 20.
"""
import pathlib
import subprocess
import sys

from check_kernel import SHA256, URL, VERSION

PROBED = [
    "CC_HAS_ASM_GOTO_OUTPUT",
    "CC_HAS_ASM_GOTO_TIED_OUTPUT",
    "CC_HAS_BRANCH_PROT_PAC_RET",
    "ARM64_PTR_AUTH_KERNEL",
    "CC_HAVE_STACKPROTECTOR_SYSREG",
    "STACKPROTECTOR_PER_TASK",
    "ARM64_LSE_ATOMICS",
    "ARM64_MTE",
    "KVM",
    "INIT_STACK_ALL_ZERO",
    "CC_HAS_ZERO_CALL_USED_REGS",
    "CC_HAS_MIN_FUNCTION_ALIGNMENT",
    "CC_HAVE_SHADOW_CALL_STACK",
    "CC_CAN_LINK",
    "DEBUG_INFO",
]
NOT_WITH_OSU = ["CC_HAS_KASAN_SW_TAGS", "AS_HAS_NON_CONST_ULEB128"]
ALLOWED = [
    "CC_VERSION_TEXT", "GCC_VERSION", "CLANG_VERSION", "AS_VERSION", "LD_VERSION",
    "LLD_VERSION", "CC_IS_", "AS_IS_", "PAHOLE_VERSION",
]
SAMPLES = ["init/main.o", "kernel/sched/core.o", "mm/page_alloc.o", "fs/ext4/inode.o", "net/ipv4/tcp.o"]

GUEST = r"""
set -eu
TREE="$1"; WORK="$2"; VERSION="$3"; SHA256="$4"; URL="$5"; PROBED="$6"; ALLOWED="$7"; SAMPLES="$8"; NAME="$9"; BACKEND="${10:-}"
HLCC="$TREE/build/release/hlcc"
[ -x "$HLCC" ] || { echo "no hlcc at $HLCC: build it in the machine first" >&2; exit 2; }
mkdir -p "$WORK/bin" "$WORK/src"
ln -sf "$HLCC" "$WORK/bin/hlcc-cc"
cd "$WORK"
if [ ! -f "linux-$VERSION.tar.xz" ]; then curl -sSLO "$URL"; fi
echo "$SHA256  linux-$VERSION.tar.xz" | sha256sum -c - >/dev/null
[ -d "src/linux-$VERSION" ] || tar -C src -xf "linux-$VERSION.tar.xz"
SOURCE="$WORK/src/linux-$VERSION"
OUT="$WORK/$NAME"
rm -rf "$OUT"; mkdir -p "$OUT"
run() { make -C "$SOURCE" ARCH=arm64 O="$OUT" CC="$WORK/bin/hlcc-cc $BACKEND -fintegrated-as -fgnuc-version=12.4.0" KCFLAGS=-Wno-unknown-warning-option "$@"; }

# 1. The configuration.
run defconfig >/dev/null
grep -q '^CONFIG_CC_VERSION_TEXT="hlcc' "$OUT/.config"
missing=""
for option in $PROBED; do
    grep -q "^CONFIG_$option=y" "$OUT/.config" || missing="$missing $option"
done
[ -z "$missing" ] || { echo "off in hlcc's configuration:$missing" >&2; exit 1; }
compared="no gcc in the machine"
if command -v gcc >/dev/null; then
    rm -rf "$WORK/defconfig-gcc"; mkdir -p "$WORK/defconfig-gcc"
    make -C "$SOURCE" ARCH=arm64 O="$WORK/defconfig-gcc" defconfig >/dev/null
    pattern=$(echo $ALLOWED | sed 's/ /\\|/g')
    differences=$(diff <(grep -v '^#\|^$' "$WORK/defconfig-gcc/.config" | sort) <(grep -v '^#\|^$' "$OUT/.config" | sort) \
        | grep '^[<>]' | grep -v "$pattern" || true)
    [ -z "$differences" ] || { echo "the configuration differs from gcc's:" >&2; echo "$differences" >&2; exit 1; }
    compared="same as $(gcc -dumpfullversion)'s but for the compiler's and assembler's names"
fi

# 2. The build.
if ! run -j"$(nproc)" > "$WORK/$NAME.log" 2>&1; then
    grep -a -E "error|Error" "$WORK/$NAME.log" | head -20 >&2
    exit 1
fi
test -s "$OUT/arch/arm64/boot/Image"
others=$(find "$OUT" -name '.*.o.cmd' | xargs grep -l -E '^savedcmd_[^ ]* := *(gcc|cc|clang) ' 2>/dev/null \
    | grep -v -E '/scripts/|/tools/|/usr/gen_init_cpio|vdso/vdso.so' | wc -l)
[ "$others" = 0 ] || { echo "$others objects were compiled by another compiler" >&2; exit 1; }
objects=$(find "$OUT" -name '*.o' -not -path '*/scripts/*' -not -path '*/tools/*' | wc -l)
modules=$(find "$OUT" -name '*.ko' | wc -l)
dwarf="no llvm-dwarfdump"
verifier=$(ls /usr/lib/llvm-*/bin/llvm-dwarfdump 2>/dev/null | tail -1 || true)
if [ -n "$verifier" ]; then
    for object in $SAMPLES; do
        "$verifier" --verify "$OUT/$object" > /dev/null 2>&1 || { echo "DWARF verifier fails on $object" >&2; exit 1; }
    done
    dwarf="verified"
fi
address=$(nm "$OUT/vmlinux" | grep ' T start_kernel$' | cut -d' ' -f1)
line=$(addr2line -e "$OUT/vmlinux" "0x$address" | sed "s|^$SOURCE/||")
case "$line" in *init/main.c:*) ;; *) echo "addr2line puts start_kernel at $line" >&2; exit 1 ;; esac
echo "objects=$objects modules=$modules image=$(stat -c %s "$OUT/arch/arm64/boot/Image") dwarf=$dwarf start_kernel=$line config: $compared"
"""


def guest(vm, command, **extra):
    return subprocess.run(["limactl", "shell", vm, "--", "bash", "-c", command], **extra)


def main():
    arguments = sys.argv[1:]
    vm, tree, work, boot, backend, name = "default", "~/hlcc-linux", "~/kernel-hlcc", None, "", "defconfig"
    while arguments:
        option = arguments.pop(0)
        if option == "--vm" and arguments:
            vm = arguments.pop(0)
        elif option == "--tree" and arguments:
            tree = arguments.pop(0)
        elif option == "--work" and arguments:
            work = arguments.pop(0)
        elif option == "--backend" and arguments[:1] == ["osu"]:
            arguments.pop(0)
            backend, name = "--backend=osu", "defconfig-osu"
        elif option == "--boot" and len(arguments) >= 2:
            boot = (arguments.pop(0), arguments.pop(0))
        else:
            sys.exit(__doc__)
    guest(vm, "cat > /tmp/hlcc-kernel-defconfig.sh", input=GUEST.encode(), check=True)
    allowed = ALLOWED + (NOT_WITH_OSU if backend else [])
    lists = [" ".join(PROBED), " ".join(allowed), " ".join(SAMPLES)]
    command = f"bash /tmp/hlcc-kernel-defconfig.sh {tree} {work} {VERSION} {SHA256} {URL} " + " ".join(f"'{part}'" for part in lists) + f" {name} {backend}"
    result = guest(vm, command, stdout=subprocess.PIPE)
    answer = result.stdout.decode(errors="replace").strip().splitlines()
    if result.returncode != 0 or not answer:
        sys.exit(f"FAIL kernel defconfig: see the messages above, and {name}.log in the work directory of the machine")
    print(f"builds Linux {VERSION} for Arm64{' with Osu' if backend else ''}, defconfig unchanged ({answer[-1]})")
    if backend:
        print("  probes that may answer otherwise than with gcc, for what Osu does not do (none is on in defconfig): " + " ".join(NOT_WITH_OSU))
    if boot:
        emulator, initramfs = boot
        here = pathlib.Path(__file__).resolve().parent
        local = here.parent / "build" / "kernel"
        local.mkdir(parents=True, exist_ok=True)
        home = guest(vm, f"echo {work}", stdout=subprocess.PIPE, check=True).stdout.decode().strip()
        quiet = {"check": True, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        image = local / f"Image-{name}"
        subprocess.run(["limactl", "copy", f"{vm}:{home}/{name}/arch/arm64/boot/Image", str(image)], **quiet)
        if subprocess.run([sys.executable, "-B", str(here / "check_kernel_boot.py"), emulator, str(image), initramfs]).returncode != 0:
            sys.exit(1)
        maker = (here / "make_kernel_test_disk.sh").read_bytes()
        guest(vm, f"bash -s -- {home}/{name} {home}/{name}-disk.img", input=maker, check=True)
        disk = local / f"disk-{name}.img"
        subprocess.run(["limactl", "copy", f"{vm}:{home}/{name}-disk.img", str(disk)], **quiet)
        devices = [sys.executable, "-B", str(here / "check_kernel_devices.py"), emulator, str(image), initramfs, str(disk)]
        if subprocess.run(devices).returncode != 0:
            sys.exit(1)
    print("PASS kernel defconfig with Osu" if backend else "PASS kernel defconfig")


if __name__ == "__main__":
    main()
