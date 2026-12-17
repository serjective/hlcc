#!/bin/bash
set -u
script=$1; bin=${2:-}; work=${3:-}
for tool in x86_64-linux-gnu-gcc x86_64-linux-gnu-g++ qemu-x86_64; do
    command -v "$tool" > /dev/null || { echo "cross: no $tool"; exit 3; }
done
[ -e /proc/sys/fs/binfmt_misc/qemu-x86_64 ] || { echo "cross: qemu-x86_64 is not registered with binfmt_misc"; exit 3; }
[ "$script" = --probe ] && exit 0
shims=$work-shims
rm -rf "$shims"; mkdir -p "$shims"
for tool in gcc g++ ar strip objcopy objdump nm; do
    printf '#!/bin/sh\nexec /usr/bin/x86_64-linux-gnu-%s "$@"\n' "$tool" > "$shims/$tool"
    chmod +x "$shims/$tool"
done
export QEMU_LD_PREFIX=/usr/x86_64-linux-gnu
# (gdb cannot run an x86-64 program here: a check that uses it goes without.)
export HLD_CHECK_NO_GDB=1
PATH=$shims:$PATH bash "$script" "$bin" "$work"
