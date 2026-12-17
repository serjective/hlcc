#!/usr/bin/env python3
"""Checks hld on real projects: python3 -B scripts/check_link_corpus.py [VM-NAME].

On the Linux machine of scripts/check_linux.py (a lima virtual machine that sees
this repository at the same path), hld is built from this checkout and
scripts/link_corpus.sh builds the corpus projects twice with gcc: once with the
machine's own linker and once with hld (gcc -B). Each run builds SQLite (as a
program and as a shared library), Lua with its makefile, bzip2 with its makefiles
(static and shared library), zstd's library, program and fuzzer, and QuickJS, and
runs what each ships to test itself. The two runs must print the same results.

Needs the corpus (scripts/corpus.py). Not part of `yugoc test`: it takes minutes.
Prints SKIP when there is no such machine.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_link import ROOT, build_on_machine, find_machine, host, must

def run_corpus(machine, work, linker=None):
    command = [str(ROOT / "scripts/link_corpus.sh"), str(ROOT), work]
    if linker:
        command.append(linker)
    started = time.monotonic()
    done = host(["limactl", "shell", machine, "bash", *command], timeout=3600)
    if done.returncode != 0:
        raise RuntimeError(f"corpus with {linker or 'the machine linker'}: exit {done.returncode}\n"
                           f"{done.stdout.decode(errors='replace')[-2000:]}{done.stderr.decode(errors='replace')[-2000:]}")
    said = done.stderr.decode(errors="replace")
    if linker and "linker: hld" not in said:
        raise RuntimeError(f"gcc did not run hld as its linker: {said[:300]!r}")
    times = " ".join(line.split(" ", 1)[1] for line in said.splitlines() if line.startswith("time: "))
    print(f"times with {'hld' if linker else 'the machine linker'}: {times}")
    return done.stdout.decode().splitlines(), time.monotonic() - started

def main():
    machine = find_machine(sys.argv[1] if len(sys.argv) > 1 else "default")
    if machine is None or not (ROOT / "build/corpus/sqlite-amalgamation-3.47.2").exists():
        print("SKIP link corpus: needs the Linux machine and the corpus")
        return
    remote = "/tmp/hld-check-corpus"
    if not build_on_machine(machine, remote):
        print("SKIP link corpus: no yugoc on the Linux machine’s PATH")
        return
    reference, reference_time = run_corpus(machine, f"{remote}/reference")
    ours, our_time = run_corpus(machine, f"{remote}/hld", f"{remote}/bin")
    if ours != reference:
        differing = [f"  machine: {a}\n  hld:     {b}" for a, b in zip(reference, ours) if a != b]
        raise RuntimeError("hld's builds differ from the machine linker's:\n" + "\n".join(differing or [str(reference), str(ours)]))
    for line in ours:
        print(f"agree  {line}")
    print(f"PASS link corpus ({len(ours)} results; builds and tests took {reference_time:.0f} s with the machine linker, {our_time:.0f} s with hld)")

if __name__ == "__main__":
    main()
