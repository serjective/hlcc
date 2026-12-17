#!/usr/bin/env python3
"""Three-way check of compiled C programs.

For every tests/c/run/*.c: the MIR interpreter's result for main, the exit
status of the program hlcc compiled (linked by the system linker), and the
exit status of the same file compiled by the system compiler must agree.
With "osu" as a third argument the programs are compiled by Osu, hlcc's
own backend, instead of LLVM.
Usage: check_c_run.py C_SMOKE LEVEL [osu]"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(command):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=300)

def main():
    smoke, level = Path(sys.argv[1]).resolve(), sys.argv[2]
    backend = sys.argv[3:]
    if backend not in ([], ["osu"]):
        raise SystemExit(__doc__)
    cases = sorted((ROOT / "tests/c/run").glob("*.c"))
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        for case in cases:
            compiled = run([smoke, case, scratch / "hlcc.o", level, *backend])
            if compiled.returncode != 0:
                raise RuntimeError(f"{case}: hlcc failed\n{compiled.stdout.decode()}{compiled.stderr.decode()}")
            interpreted = int(compiled.stdout.decode().strip()) & 0xff
            linked = run(["cc", scratch / "hlcc.o", "-o", scratch / "hlcc"])
            if linked.returncode != 0:
                raise RuntimeError(f"{case}: link failed\n{linked.stderr.decode()}")
            native = run([scratch / "hlcc"]).returncode
            reference_build = run(["cc", "-std=c17", "-Wall", "-Wextra", "-Werror", f"-O{level}", case, "-o", scratch / "cc"])
            if reference_build.returncode != 0:
                raise RuntimeError(f"{case}: system compiler rejected it\n{reference_build.stderr.decode()}")
            reference = run([scratch / "cc"]).returncode
            if not (interpreted == native == reference):
                raise RuntimeError(f"{case} at O{level}: interpreter {interpreted}, hlcc native {native}, cc {reference}")
            print(f"agree {reference:3}  {case.relative_to(ROOT)}")
        external = sorted((ROOT / "tests/c/run/external").glob("*.c"))
        for case in external:
            compiled = run([smoke, case, scratch / "hlcc.o", level, "native", *backend])
            if compiled.returncode != 0:
                raise RuntimeError(f"{case}: hlcc failed\n{compiled.stdout.decode()}{compiled.stderr.decode()}")
            linked = run(["cc", scratch / "hlcc.o", "-o", scratch / "hlcc"])
            if linked.returncode != 0:
                raise RuntimeError(f"{case}: link failed\n{linked.stderr.decode()}")
            reference_build = run(["cc", "-std=c17", "-Wall", "-Wextra", "-Werror", f"-O{level}", case, "-o", scratch / "cc"])
            if reference_build.returncode != 0:
                raise RuntimeError(f"{case}: system compiler rejected it\n{reference_build.stderr.decode()}")
            ours, theirs = run([scratch / "hlcc"]), run([scratch / "cc"])
            if ours.returncode != theirs.returncode or ours.stdout != theirs.stdout or not theirs.stdout:
                raise RuntimeError(f"{case} at O{level}: hlcc {ours.returncode} {ours.stdout!r}, cc {theirs.returncode} {theirs.stdout!r}")
            print(f"agree {theirs.returncode:3}  {case.relative_to(ROOT)} ({len(theirs.stdout)} bytes of output)")
        abi = ROOT / "tests/c/run/abi"
        flags = ["-std=c17", "-Wall", "-Wextra", "-Werror", f"-O{level}"]
        outputs = []
        for ours in ((), ("caller",), ("callee",), ("caller", "callee")):
            objects = []
            for half in ("caller", "callee"):
                target = scratch / f"{half}.o"
                if half in ours:
                    flat = run(["cc", "-E", "-P", abi / f"{half}.c"])
                    (scratch / f"{half}.i.c").write_bytes(flat.stdout)
                    built = run([smoke, scratch / f"{half}.i.c", target, level, "native", *backend])
                else:
                    built = run(["cc", *flags, "-c", abi / f"{half}.c", "-o", target])
                if built.returncode != 0:
                    raise RuntimeError(f"abi {half} ({'hlcc' if half in ours else 'cc'}): {built.stdout.decode()}{built.stderr.decode()}")
                objects.append(target)
            linked = run(["cc", *objects, "-o", scratch / "abi"])
            if linked.returncode != 0:
                raise RuntimeError(f"abi link: {linked.stderr.decode()}")
            ran = run([scratch / "abi"])
            outputs.append((ran.returncode, ran.stdout))
        if len(set(outputs)) != 1 or not outputs[0][1]:
            raise RuntimeError(f"abi at O{level}: builds disagree\n" + "\n".join(f"{code} {out!r}" for code, out in outputs))
        print(f"agree {outputs[0][0]:3}  tests/c/run/abi (hlcc caller, hlcc callee, both, neither)")
    print(f"PASS c run O{level}{' with Osu' if backend else ''} ({len(cases)} programs, {len(external)} calling the C library, 1 mixed-compiler ABI program)")

main()
