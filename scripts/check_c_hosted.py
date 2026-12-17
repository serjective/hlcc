#!/usr/bin/env python3
"""Runs the hosted C programs (tests/c/hosted, tests/c/protected) on this machine.

Each program is built by `hlcc cc` and by the system compiler, both with the
platform's own headers, and the two must exit alike and print the same. These
are the programs scripts/check_linux.py runs on Linux; here they run on the
host, which is where Osu's code can run.

tests/c/protected holds what is only safe to build with a stack protector: a
program that overruns a buffer, which the protector must stop.

A program the system compiler does not accept here (it is written for the
other platform) is skipped and named. With --backend osu every program is also built
at -O2, where Osu's optimized tier makes its code; and a program that Osu
refuses is named with the reason and counted as not compiled; the check then
fails only if a program that does compile behaves differently, or if a
program listed in OSU_COMPILES is refused.

Usage: check_c_hosted.py HLCC [--backend osu]"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OSU_COMPILES = {"asm_goto_outputs.c", "asm_records.c", "attributes.c", "flexible_init.c", "hello.c", "inline_asm.c", "int128.c",
                "float_vectors.c", "fused.c", "lane_conversions.c", "long_double.c", "neon.c", "neon_floats.c", "packed.c", "returns_twice.c", "scalar_shapes.c", "smashing.c", "stdatomic.c", "unwinding.c", "variadic.c", "vectors.c"}
FLAGS = {"smashing.c": ["-fstack-protector-all"], "packed.c": ["-mstrict-align"]}


def run(command):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=300)


def main():
    hlcc = Path(sys.argv[1]).resolve()
    backend = []
    if sys.argv[2:] == ["--backend", "osu"]:
        backend = ["--backend=osu"]
    elif sys.argv[2:]:
        raise SystemExit(__doc__)
    agreed, skipped, refused = 0, [], []
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        for source in sorted((ROOT / "tests/c/hosted").glob("*.c")) + sorted((ROOT / "tests/c/protected").glob("*.c")):
            flags = FLAGS.get(source.name, [])
            reference = run(["cc", "-w", "-O0", *flags, source, "-o", scratch / "theirs"])
            if reference.returncode != 0:
                skipped.append(source.name)
                continue
            built = run([hlcc, "cc", *backend, "-w", "-O0", *flags, source, "-o", scratch / "ours"])
            if built.returncode != 0:
                reason = next((line for line in built.stderr.decode(errors="replace").splitlines() if "error" in line), "")
                if not backend or source.name in OSU_COMPILES or "H0300" not in reason:
                    raise RuntimeError(f"{source.name}: hlcc does not compile it\n{built.stderr.decode(errors='replace')}")
                refused.append(f"{source.name} ({reason.split(': ', 1)[-1]})")
                continue
            ours, theirs = run([scratch / "ours"]), run([scratch / "theirs"])
            if (ours.returncode, ours.stdout) != (theirs.returncode, theirs.stdout):
                raise RuntimeError(f"{source.name}: hlcc {ours.returncode} {ours.stdout!r}\nsystem compiler {theirs.returncode} {theirs.stdout!r}")
            if backend:
                again = run([hlcc, "cc", *backend, "-w", "-O2", *flags, source, "-o", scratch / "ours"])
                if again.returncode != 0:
                    raise RuntimeError(f"{source.name} at -O2: hlcc does not compile it\n{again.stderr.decode(errors='replace')}")
                ours = run([scratch / "ours"])
                if (ours.returncode, ours.stdout) != (theirs.returncode, theirs.stdout):
                    raise RuntimeError(f"{source.name} at -O2: hlcc {ours.returncode} {ours.stdout!r}\nsystem compiler {theirs.returncode} {theirs.stdout!r}")
            agreed += 1
            print(f"agree {theirs.returncode:3}  {source.relative_to(ROOT)} ({len(theirs.stdout)} bytes of output)")
        if backend:
            for source in sorted((ROOT / "tests/c/hosted").glob("*.c")):
                if source.name not in OSU_COMPILES or source.name in FLAGS:
                    continue
                built = run([hlcc, "cc", *backend, "-w", "-O0", "-fstack-protector-all", source, "-o", scratch / "ours"])
                reference = run(["cc", "-w", "-O0", source, "-o", scratch / "theirs"])
                if built.returncode != 0 or reference.returncode != 0:
                    raise RuntimeError(f"{source.name} with a stack protector: {built.stderr.decode(errors='replace')}")
                ours, theirs = run([scratch / "ours"]), run([scratch / "theirs"])
                if (ours.returncode, ours.stdout) != (theirs.returncode, theirs.stdout):
                    raise RuntimeError(f"{source.name} with a stack protector: hlcc {ours.returncode} {ours.stdout!r}")
            print("agree       the same programs with -fstack-protector-all")
    if skipped:
        print("skipped, not for this platform's compiler: " + " ".join(skipped))
    for entry in refused:
        print("not compiled by Osu: " + entry)
    print(f"PASS c hosted{' with Osu' if backend else ''} ({agreed} programs agree, {len(refused)} refused, {len(skipped)} skipped)")


main()
