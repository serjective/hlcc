#!/usr/bin/env python3
"""Boots a Linux arm64 Image that hlcc compiled and talks to its shell.

    check_kernel_boot.py EMULATOR IMAGE INITRAMFS

EMULATOR is a skopjemu-aarch64 binary (direct kernel boot, serial console on
its standard input and output) and INITRAMFS one whose /init ends in a shell
that prints the prompt below. The kernel must say that hlcc built it, run a
few commands through the shell and power the machine off when asked.
"""
import os
import select
import subprocess
import sys
import time

PROMPT = b"skopjemu-linux# "


def fail(message, seen):
    sys.stderr.write(f"FAIL kernel boot: {message}\n--- console ---\n{seen[-3000:].decode('utf-8', 'replace')}\n")
    sys.exit(1)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    emulator, image, initramfs = sys.argv[1:]
    guest = subprocess.Popen([emulator, "--kernel", image, "--initrd", initramfs, "--timeout-ms", "60000"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    seen = bytearray()

    def wait_for(text, seconds):
        start = len(seen)
        deadline = time.time() + seconds
        while text not in seen[start:]:
            if time.time() > deadline:
                guest.kill()
                fail(f"no {text!r} within {seconds} s", seen)
            ready, _, _ = select.select([guest.stdout], [], [], 0.2)
            if ready:
                data = os.read(guest.stdout.fileno(), 65536)
                if not data:
                    fail(f"the emulator ended before {text!r}", seen)
                seen.extend(data)
        return bytes(seen[start:])

    def run(command, seconds=15):
        guest.stdin.write(command.encode() + b"\n")
        guest.stdin.flush()
        return wait_for(PROMPT, seconds).decode("utf-8", "replace")

    boot = wait_for(PROMPT, 45).decode("utf-8", "replace")
    if "Linux version" not in boot or "hlcc" not in boot.split("Linux version", 1)[1].splitlines()[0]:
        guest.kill()
        fail("the kernel does not say that hlcc compiled it", seen)
    box = "/bin/busybox"
    checks = [
        ("uname -sr", "Linux 6."),
        ("echo $((61 + 6))", "67"),
        (f"{box} grep -c processor /proc/cpuinfo", "1"),
        (f"{box} grep -c arch_timer /proc/interrupts", "1"),
        (f"{box} mkdir -p /t && mount -t tmpfs none /t && {box} seq 1 2000 > /t/n && {box} sort -rn /t/n | {box} head -1", "2000"),
        (f"{box} seq 1 5000 | {box} md5sum", "a5a208cd26b07cadade3450fe14d1d93"),
        ("i=0; while [ $i -lt 200 ]; do i=$((i+1)); echo $i | cat > /dev/null; done; echo loops=$i", "loops=200"),
        (f"{box} dmesg | {box} grep -ci -E 'oops|panic|BUG:|unable to handle'", "0"),
    ]
    for command, wanted in checks:
        answer = run(command)
        lines = [line.strip() for line in answer.replace("\r", "").splitlines()[1:]]
        if not any(line == wanted or line.startswith(wanted) for line in lines):
            guest.kill()
            fail(f"{command!r} did not answer {wanted!r}", seen)
    guest.stdin.write(b"poweroff -f\n")
    guest.stdin.flush()
    try:
        status = guest.wait(timeout=20)
    except subprocess.TimeoutExpired:
        guest.kill()
        fail("the machine did not power off", seen)
    if status != 0:
        fail(f"the emulator ended with status {status}", seen)
    version = boot.split("Linux version", 1)[1].splitlines()[0].strip()
    print(f"boots  Linux {version[:100]}")
    print(f"PASS kernel boot ({len(checks)} shell checks, clean power-off)")


if __name__ == "__main__":
    main()
