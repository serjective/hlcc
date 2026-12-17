#!/usr/bin/env python3
"""Builds the Linux kernel for Arm64 with hlcc as its C compiler and assembler.

    check_kernel.py [--vm NAME] [--tree DIR] [--work DIR] [--backend osu] [--boot EMULATOR INITRAMFS]

The kernel build runs in a Linux virtual machine managed by Lima (default
"default"). Use --tree to select the checkout where hlcc was built natively
inside the VM (default ~/hlcc-linux) and --work to select the kernel build
directory (default ~/kernel-hlcc). The script downloads the pinned kernel
source there once and checks its checksum.

The configuration is the kernel's own "tinyconfig" plus what a serial
console, an initramfs and ELF programs need. Every C and assembly file is
compiled by hlcc (CC=hlcc-cc); the machine's GNU ld links. With --boot the
Image is copied out and scripts/check_kernel_boot.py boots it in the given
skopjemu-aarch64 with the given initramfs. With --backend osu every file is
compiled and assembled by Osu, hlcc's own backend, in a build directory of
its own.
"""
import pathlib
import subprocess
import sys

VERSION = "6.12.60"
SHA256 = "a63096b2147411d683cecbf87622bb2ff4885bac2b3641d3d4f10250c89cdcf8"
URL = f"https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-{VERSION}.tar.xz"
FRAGMENT = """CONFIG_PRINTK=y
CONFIG_PRINTK_TIME=y
CONFIG_TTY=y
CONFIG_SERIAL_AMBA_PL011=y
CONFIG_SERIAL_AMBA_PL011_CONSOLE=y
CONFIG_BLK_DEV_INITRD=y
CONFIG_BINFMT_ELF=y
CONFIG_BINFMT_SCRIPT=y
CONFIG_DEVTMPFS=y
CONFIG_DEVTMPFS_MOUNT=y
CONFIG_PROC_FS=y
CONFIG_SYSFS=y
CONFIG_FUTEX=y
CONFIG_POSIX_TIMERS=y
CONFIG_TMPFS=y
CONFIG_RTC_CLASS=y
CONFIG_RTC_DRV_PL031=y
CONFIG_BUG=y
CONFIG_KALLSYMS=y
"""
GUEST = r"""
set -eu
TREE="$1"; WORK="$2"; VERSION="$3"; SHA256="$4"; URL="$5"; OUT="$6"; BACKEND="${7:-}"
HLCC="$TREE/build/release/hlcc"
[ -x "$HLCC" ] || { echo "no hlcc at $HLCC: build it in the machine first" >&2; exit 2; }
mkdir -p "$WORK/bin" "$WORK/src"
ln -sf "$HLCC" "$WORK/bin/hlcc-cc"
cd "$WORK"
if [ ! -f "linux-$VERSION.tar.xz" ]; then curl -sSLO "$URL"; fi
echo "$SHA256  linux-$VERSION.tar.xz" | sha256sum -c - >/dev/null
[ -d "src/linux-$VERSION" ] || tar -C src -xf "linux-$VERSION.tar.xz"
rm -rf "$WORK/$OUT"
mkdir -p "$WORK/$OUT"
run() { make -C "$WORK/src/linux-$VERSION" ARCH=arm64 O="$WORK/$OUT" CC="$WORK/bin/hlcc-cc $BACKEND -fintegrated-as -fgnuc-version=12.4.0" KCFLAGS=-Wno-unknown-warning-option "$@"; }
run tinyconfig >/dev/null
cat >> "$WORK/$OUT/.config"
run olddefconfig >/dev/null 2>&1
grep -q '^CONFIG_CC_VERSION_TEXT="hlcc' "$WORK/$OUT/.config"
if ! run -j"$(nproc)" > "$WORK/$OUT.log" 2>&1; then
    grep -a -E "error|Error" "$WORK/$OUT.log" | head -20 >&2
    exit 1
fi
test -s "$WORK/$OUT/arch/arm64/boot/Image"
# No other compiler took part: every command the build recorded names hlcc.
others=$(find "$WORK/$OUT" -name '.*.o.cmd' | xargs grep -l -E '^savedcmd_[^ ]* := *(gcc|cc|clang) ' 2>/dev/null | grep -v -E '/scripts/|/tools/|/usr/gen_init_cpio|vdso/vdso.so' | wc -l)
objects=$(find "$WORK/$OUT" -name '*.o' -not -path '*/scripts/*' -not -path '*/tools/*' | wc -l)
echo "objects=$objects others=$others image=$(stat -c %s "$WORK/$OUT/arch/arm64/boot/Image")"
[ "$others" = 0 ]
"""


def main():
    arguments = sys.argv[1:]
    vm, tree, work, boot, backend = "default", "~/hlcc-linux", "~/kernel-hlcc", None, ""
    out, name = "check", "Image"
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
            backend, out, name = "--backend=osu", "check-osu", "Image-osu"
        elif option == "--boot" and len(arguments) >= 2:
            boot = (arguments.pop(0), arguments.pop(0))
        else:
            sys.exit(__doc__)
    subprocess.run(["limactl", "shell", vm, "--", "bash", "-c", "cat > /tmp/hlcc-kernel-check.sh"], input=GUEST.encode(), check=True)
    command = f"bash /tmp/hlcc-kernel-check.sh {tree} {work} {VERSION} {SHA256} {URL} {out} {backend}"
    result = subprocess.run(["limactl", "shell", vm, "--", "bash", "-c", command], input=FRAGMENT.encode(), stdout=subprocess.PIPE)
    answer = result.stdout.decode(errors="replace").strip().splitlines()
    if result.returncode != 0 or not answer:
        sys.exit(f"FAIL kernel: the build did not finish; see {out}.log in the work directory of the machine")
    print(f"builds Linux {VERSION} for Arm64{' with Osu' if backend else ''}, tinyconfig with a console and an initramfs ({answer[-1]})")
    if boot:
        here = pathlib.Path(__file__).resolve().parent
        image = here.parent / "build" / "kernel" / name
        image.parent.mkdir(parents=True, exist_ok=True)
        home = subprocess.run(["limactl", "shell", vm, "--", "bash", "-c", f"echo {work}"], stdout=subprocess.PIPE, check=True).stdout.decode().strip()
        subprocess.run(["limactl", "copy", f"{vm}:{home}/{out}/arch/arm64/boot/Image", str(image)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        status = subprocess.run([sys.executable, "-B", str(here / "check_kernel_boot.py"), boot[0], str(image), boot[1]]).returncode
        if status != 0:
            sys.exit(status)
    print("PASS kernel with Osu" if backend else "PASS kernel")


if __name__ == "__main__":
    main()
