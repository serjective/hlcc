#!/usr/bin/env python3
"""Runs public suites of small C programs through `hlcc cc`.

    c-testsuite   220 programs, each with the output it must print
    gcc           655 programs of GCC's C torture tests (execute), as the MIR
                  project distributes them; each must exit 0
    lacc, new, andrewchambers, havoc
                  the other suites of the MIR project's c-tests; a program may
                  have an expected exit status (NAME.c.expectrc) and output
                  (NAME.c.expect or NAME.expect)

A program passes when hlcc compiles and links it and it exits with the
expected status and prints the expected output. Many of the older programs
are C89 that later standards reject (no "int", functions called without a
declaration): a program that does not compile is tried again with
-std=gnu89, with either compiler. The havoc programs are damaged text: there hlcc passes when
it reports errors and exits normally. A program that does not is
also built with the system compiler: when that build behaves the same way
(the same status and output) the difference is the platform's or the
program's, and it is counted separately. Anything else is a failure.

Needs the corpus (scripts/corpus.py) and macOS on arm64.
--backend osu compiles with Osu, hlcc's own backend, instead of LLVM.
Usage: check_c_testsuite.py HLCC [-O0|-O2] [--suite NAME]... [--backend NAME] [--list-failures] [--jobs N]"""
import concurrent.futures
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "build/corpus"
MIR = CORPUS / "mir-1.0.0-c-tests"
SUITES = {
    "c-testsuite": (CORPUS / "c-testsuite-5c72756/tests/single-exec", 220),
    "gcc": (MIR / "gcc", 655),
    "lacc": (MIR / "lacc", 215),
    "new": (MIR / "new", 105),
    "andrewchambers": (MIR / "andrewchambers_c", 67),
    "havoc": (MIR / "havoc", 12),
}


MATH = ["-lm"] if __import__("platform").system() == "Linux" else []

def expectation(test):
    """The exit status and, when the suite gives one, the output."""
    status, output = 0, None
    code = test.with_name(test.name + ".expectrc")
    if code.exists():
        status = int(code.read_text().split()[0])
    for name in (test.name + ".expected", test.name + ".expect", test.stem + ".expect"):
        if test.with_name(name).exists():
            output = test.with_name(name).read_bytes()
            break
    return status, output


def build_and_run(command, program, older):
    for standard in ([], [older]):
        try:
            built = subprocess.run(list(map(str, command)) + standard, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired:
            return "compiler does not finish", ""
        if built.returncode == 0:
            break
        if built.returncode != 1:
            return "compiler fails", f"exit {built.returncode}"
    else:
        errors = [line for line in built.stderr.decode(errors="replace").splitlines() if "error" in line]
        return "does not compile", errors[0] if errors else ""
    try:
        ran = subprocess.run([str(program)], capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "does not finish", b""
    return ran.returncode, ran.stdout


def one(hlcc, level, test, scratch, backend):
    status, output = expectation(test)
    ours = build_and_run([hlcc, "cc", *backend, level, "-o", scratch / (test.name + ".ours"), test, *MATH], scratch / (test.name + ".ours"), "-std=gnu89")
    if test.parent.name == "havoc":
        return ("pass", "") if ours[0] == "does not compile" else ("fail", f"{ours[0]} {ours[1]}")
    if ours[0] == status and (output is None or ours[1] == output):
        return "pass", ""
    theirs = build_and_run(["cc", "-w", level, "-o", scratch / (test.name + ".theirs"), test, *MATH], scratch / (test.name + ".theirs"), "-std=gnu89")
    if theirs == ours or (isinstance(ours[0], str) and isinstance(theirs[0], str) and ours[0] == theirs[0]):
        return "same", ""
    if isinstance(ours[0], str):
        return "fail", f"{ours[0]} {ours[1]}"
    return "fail", f"exit {ours[0]}, expected {status}" if ours[0] != status else "wrong output"


def main():
    hlcc = Path(sys.argv[1]).resolve()
    arguments = sys.argv[2:]
    level = next((argument for argument in arguments if argument.startswith("-O")), "-O0")
    chosen = [arguments[index + 1] for index, argument in enumerate(arguments) if argument == "--suite"] or list(SUITES)
    jobs = next((int(arguments[index + 1]) for index, argument in enumerate(arguments) if argument == "--jobs"), 8)
    backend = [f"--backend={arguments[index + 1]}" for index, argument in enumerate(arguments) if argument == "--backend"]
    failed = False
    for name in chosen:
        directory, count = SUITES[name]
        tests = sorted(directory.glob("*.c"))
        if len(tests) != count:
            raise RuntimeError(f"corpus missing for {name}: run python3 -B scripts/corpus.py")
        with tempfile.TemporaryDirectory() as scratch:
            with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
                results = list(pool.map(lambda test: one(hlcc, level, test, Path(scratch), backend), tests))
        tally = {kind: sum(1 for result in results if result[0] == kind) for kind in ("pass", "same", "fail")}
        print(f"{name} at {level}{' with ' + backend[0][10:] if backend else ''}: {tally['pass']} pass, {tally['fail']} fail, {tally['same']} behave as with the system compiler (of {len(tests)})")
        for test, (kind, detail) in zip(tests, results):
            if kind == "fail":
                print(f"  {test.name}: {detail[:200]}")
        same = [test.name for test, result in zip(tests, results) if result[0] == "same"]
        if same and "--list-failures" in arguments:
            print("  as with the system compiler: " + " ".join(same))
        failed = failed or tally["fail"] != 0
    if failed and "--list-failures" not in arguments:
        sys.exit(1)


main()
