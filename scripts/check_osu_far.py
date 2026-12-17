#!/usr/bin/env python3
"""Checks Osu on a function too long for a conditional branch to cross.

An Arm64 conditional branch reaches one megabyte either way. Osu compiles a
function with such branches first; when one does not reach, it compiles the
function again with every conditional branch stepping over a jump. The
program made here has a loop whose body is more than a megabyte of code, so
the branch that leaves the loop cannot reach its end. It is built by Osu at
-O0 and at -O2 and by the system compiler, and all must exit alike; and
Osu's function must really be that long.

Usage: check_osu_far.py HLCC"""
import subprocess
import sys
import tempfile
from pathlib import Path

STEPS = 40000
MEGABYTE = 1 << 20


def run(command):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=600)


def program():
    """A loop of many small steps, each of which the round's number may skip."""
    lines = ["static unsigned adwoa(unsigned rounds) {", "    unsigned sum = 67;", "    for (unsigned round = 0; round < rounds; round++) {"]
    for step in range(STEPS):
        lines.append(f"        if ((round + {step % 7}) & {1 << (step % 5)}) sum += (round * {0x12345 + step}u) ^ {0x9abcdef1 - step}u; else sum ^= {step % 13 + 1};")
    lines += ["    }", "    return sum;", "}", "int main(void) { return (int)(adwoa(3) % 251); }", ""]
    return "\n".join(lines)


def text_size(path):
    listing = run(["size", "-m", path]).stdout.decode()
    for line in listing.splitlines():
        if "__text" in line:
            return int(line.split(":")[1].split()[0])
    raise RuntimeError(f"no text section found in {path}")


def main():
    hlcc = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        source = scratch / "far.c"
        source.write_text(program())
        reference = run(["cc", "-w", "-O0", source, "-o", scratch / "theirs"])
        if reference.returncode != 0:
            raise RuntimeError(reference.stderr.decode())
        expected = run([scratch / "theirs"]).returncode
        for level in ("-O0", "-O2"):
            built = run([hlcc, "cc", "--backend=osu", level, "-c", source, "-o", scratch / "far.o"])
            if built.returncode != 0:
                raise RuntimeError(f"{level}: {built.stderr.decode()}")
            size = text_size(scratch / "far.o")
            if size <= MEGABYTE:
                raise RuntimeError(f"{level}: the function is only {size} bytes; the check needs more than {MEGABYTE}")
            linked = run(["cc", scratch / "far.o", "-o", scratch / "ours"])
            if linked.returncode != 0:
                raise RuntimeError(f"{level}: {linked.stderr.decode()}")
            ours = run([scratch / "ours"]).returncode
            if ours != expected:
                raise RuntimeError(f"{level}: exit {ours}, the system compiler's program exits {expected}")
            print(f"agree {level}: exit {ours}, {size} bytes of code in one function")
    print("PASS osu far branches")


main()
