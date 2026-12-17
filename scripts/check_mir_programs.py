#!/usr/bin/env python3
"""Runs programs written as MIR text, for what no frontend produces yet.

Each tests/mir/NAME.mir is read, verified and compiled by Osu
(examples/mir_text), linked with tests/mir/NAME.c, which the system compiler
builds, and run. The C half calls the MIR half and checks its answers against
the same computation written in C; the program must exit 0.

Usage: check_mir_programs.py MIR_TEXT"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=300)


def main():
    reader = Path(sys.argv[1]).resolve()
    programs = sorted((ROOT / "tests/mir").glob("*.mir"))
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        for program in programs:
            built = run([reader, "aarch64-apple-darwin", program, scratch / "mir.o", "object"])
            if built.returncode != 0:
                raise RuntimeError(f"{program.name}: Osu does not compile it\n{built.stderr.decode()}")
            linked = run(["cc", "-std=c17", "-Wall", "-Wextra", "-Werror", "-O0", program.with_suffix(".c"), scratch / "mir.o", "-o", scratch / "program"])
            if linked.returncode != 0:
                raise RuntimeError(f"{program.name}: link failed\n{linked.stderr.decode()}")
            ran = run([scratch / "program"])
            if ran.returncode != 0:
                raise RuntimeError(f"{program.name}: exit {ran.returncode}\n{ran.stdout.decode()}")
            print(f"right  {program.relative_to(ROOT)}: {ran.stdout.decode().strip()}")
    print(f"PASS mir programs ({len(programs)} compiled by Osu from MIR text)")


main()
