#!/usr/bin/env python3
"""Checks the debug information Osu writes (-g) with the system's tools.

tests/c/debug/market.c is compiled and linked by `hlcc cc --backend=osu -g`.
Then

    dwarfdump --verify must find no errors in the object and in the .dSYM
    bundle that dsymutil makes of it, and
    lldb, stopped at a line inside a called function, must show the right
    stack (the function with its arguments, then main, at their lines), the
    values of parameters and locals, a struct through a pointer with its
    bit-field, an enum by name, the caller's struct, and a global; and a
    variable of an inner block inside that block only.

Prints SKIP and exits 0 where there is no lldb.
Usage: check_osu_debug.py HLCC"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests/c/debug/market.c"
COMMANDS = """breakpoint set --file market.c --line 14
breakpoint set --file market.c --line 16
run
frame variable
continue
bt
frame variable
frame variable *one
up
frame variable tilapia
print total
quit
"""
EXPECTED = [
    "at market.c:14:", "(int) sum = 25", "(long) big = 50",
    "(lldb) continue",
    "weigh(one=0x", "extra=20) at market.c:16:",
    "frame #1:", "main at market.c:20:",
    "frame #2:", "start",
    "(lldb) frame variable",
    "(catch_t *) one = 0x", "(int) extra = 20", "(int) sum = 25", "(market) where = kaneshie",
    '(catch_t) *one = (name = "tilapia", weight = 5, ripe = 2)',
    '(catch_t) tilapia = (name = "tilapia", weight = 5, ripe = 2)',
    "(int) 60",
]


def run(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=300, **options)


def main():
    hlcc = Path(sys.argv[1]).resolve()
    if shutil.which("lldb") is None or shutil.which("dwarfdump") is None:
        print("SKIP osu debug (no lldb or dwarfdump)")
        return
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        shutil.copy(SOURCE, scratch / "market.c")
        for command in (["-c", "market.c", "-o", "market.o"], ["market.c", "-o", "market"]):
            built = run([hlcc, "cc", "--backend=osu", "-g", "-O0", *command], cwd=scratch)
            if built.returncode != 0:
                raise RuntimeError(f"hlcc -g: exit {built.returncode}\n{built.stderr.decode()}")
        for described in ("market.o", "market.dSYM"):
            verified = run(["dwarfdump", "--verify", described], cwd=scratch)
            if verified.returncode != 0 or b"No errors." not in verified.stdout:
                raise RuntimeError(f"dwarfdump --verify {described}:\n{verified.stdout.decode()}{verified.stderr.decode()}")
        (scratch / "commands").write_text(COMMANDS)
        said = run(["lldb", "-b", "-s", "commands", "./market"], cwd=scratch).stdout.decode(errors="replace")
        position = 0
        for wanted in EXPECTED:
            found = said.find(wanted, position)
            if found < 0:
                raise RuntimeError(f"lldb did not say {wanted!r} where expected:\n{said}")
            position = found + len(wanted)
        outside = said[said.index("(lldb) continue"):]
        if "big" in outside[outside.index("(lldb) frame variable"):outside.index("(lldb) frame variable *one")]:
            raise RuntimeError(f"lldb lists the block's variable outside its block:\n{said}")
    print(f"PASS osu debug (dwarfdump verifies the object and the dSYM; lldb shows {len(EXPECTED)} expected facts)")


main()
