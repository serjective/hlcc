#!/usr/bin/env python3
"""Checks Osu's instruction encoder and its -S output against the system assembler.

Each C file is compiled twice by `hlcc cc --backend=osu`, at -O0 and again
at -O2: to an object (-c) and to assembly text (-S). The system assembler assembles the text. The two
objects must then have

    the same bytes in every section (so each instruction Osu encoded is the
    word the system assembler makes of the text Osu's disassembler printed),
    the same symbols, and the same relocations,

and the program linked from the assembled text must behave as the one linked
from Osu's own object does. Osu's own assembler must take the text too and make
the same instructions of it. The run programs are compared a second time with
-g, so that the debug sections Osu writes are what the assembler makes of them.

The files are tests/c/run/*.c, tests/c/run/external/*.c and those of
tests/c/hosted that Osu compiles (128-bit integers, vectors); with --corpus,
also SQLite, Lua, zlib, bzip2 and cJSON from build/corpus (scripts/corpus.py).
Usage: check_osu_assembly.py HLCC [--corpus]"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "build/corpus"
LEVELS = ("-O0", "-O2")


def run(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=600, **options)


def must(result, what):
    if result.returncode != 0:
        raise RuntimeError(f"{what}: exit {result.returncode}\n{result.stdout.decode()}{result.stderr.decode()}")
    return result.stdout.decode()


def sections(path):
    """Name, size and contents of every section, as otool prints them."""
    listing = must(run(["otool", "-l", path]), "otool -l")
    names, current = [], {}
    for line in listing.splitlines():
        words = line.split()
        if len(words) == 2 and words[0] in ("sectname", "segname", "size"):
            current[words[0]] = words[1]
            if words[0] == "size" and "sectname" in current:
                names.append((current["segname"], current["sectname"], current["size"]))
                current = {}
    found = {}
    for segment, section, size in names:
        dump = must(run(["otool", "-s", segment, section, path]), "otool -s")
        found[(segment, section)] = (size, "\n".join(dump.splitlines()[2:]))
    return found


def symbols(path):
    """Each symbol with its address and kind. The assembler adds names of its
    own ("ltmp0") at the start of sections; they are not Osu's to match."""
    lines = must(run(["nm", "-m", path]), "nm").splitlines()
    return sorted(line for line in lines if not line.split()[-1].startswith("ltmp"))


def relocations(path):
    listing = must(run(["otool", "-rv", path]), "otool -r").splitlines()
    return sorted(line for line in listing if line[:1] in "0123456789abcdef" and " " in line)


def compare(hlcc, source, flags, scratch, level="-O0"):
    own, text, assembled = scratch / "own.o", scratch / "own.s", scratch / "assembled.o"
    must(run([hlcc, "cc", "--backend=osu", "-w", level, *flags, "-c", source, "-o", own]), f"{source.name}: -c {level}")
    must(run([hlcc, "cc", "--backend=osu", "-w", level, *flags, "-S", source, "-o", text]), f"{source.name}: -S {level}")
    must(run(["cc", "-c", text, "-o", assembled]), f"{source.name}: the system assembler rejects Osu's text")
    ours, theirs = sections(own), sections(assembled)
    if ours.keys() != theirs.keys():
        raise RuntimeError(f"{source.name}: sections differ: {sorted(ours)} against {sorted(theirs)}")
    for name in ours:
        if ours[name] != theirs[name]:
            raise RuntimeError(f"{source.name}: section {','.join(name)} differs between Osu's object and its assembled text")
    if symbols(own) != symbols(assembled):
        raise RuntimeError(f"{source.name}: symbols differ")
    if relocations(own) != relocations(assembled):
        raise RuntimeError(f"{source.name}: relocations differ")
    marked = [must(run(["otool", "-G", built]), "otool -G").split("\n", 1)[1] for built in (own, assembled)]
    if marked[0] != marked[1]:
        raise RuntimeError(f"{source.name}: the data marked among the instructions differs\n{marked[0]}\n{marked[1]}")
    again = scratch / "again.o"
    must(run([hlcc, "cc", "--backend=osu", "-c", text, "-o", again]), f"{source.name}: Osu's assembler rejects Osu's text at {level}")
    text_section = ("__TEXT", "__text")
    if sections(again).get(text_section) != ours.get(text_section):
        raise RuntimeError(f"{source.name}: Osu's assembler makes other instructions of Osu's text at {level}")
    instructions = int(ours.get(("__TEXT", "__text"), ("0", ""))[0], 16) // 4
    return own, assembled, instructions


def main():
    hlcc = Path(sys.argv[1]).resolve()
    if sys.argv[2:] not in ([], ["--corpus"]):
        raise SystemExit(__doc__)
    total = 0
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        programs = sorted((ROOT / "tests/c/run").glob("*.c")) + sorted((ROOT / "tests/c/run/external").glob("*.c"))
        for hosted in sorted((ROOT / "tests/c/hosted").glob("*.c")):
            refused = run([hlcc, "cc", "--backend=osu", "-w", "-O0", "-c", hosted, "-o", scratch / "probe.o"])
            if refused.returncode == 0:
                programs.append(hosted)
            elif b"H0300" not in refused.stderr:
                raise RuntimeError(f"{hosted.name}: {refused.stderr.decode()}")
        for source in programs:
            for level in LEVELS:
                own, assembled, instructions = compare(hlcc, source, [], scratch, level)
                total += instructions
                outcomes = []
                for built in (own, assembled):
                    must(run(["cc", built, "-o", scratch / "program"]), f"{source.name}: link")
                    ran = run([scratch / "program"])
                    outcomes.append((ran.returncode, ran.stdout))
                if outcomes[0] != outcomes[1]:
                    raise RuntimeError(f"{source.name}: the program from the assembled text behaves differently at {level}")
                print(f"same  {source.relative_to(ROOT)} {level} ({instructions} instructions, exit {outcomes[0][0]})")
        for source in sorted((ROOT / "tests/c/run").glob("*.c")):
            compare(hlcc, source, ["-g"], scratch)
        print("same  tests/c/run/*.c with -g")
        if sys.argv[2:]:
            lua = CORPUS / "lua-5.4.7/src"
            units = [(CORPUS / "sqlite-amalgamation-3.47.2/sqlite3.c", []), (CORPUS / "cjson-1.7.18/cJSON.c", [])]
            units += [(file, ["-DLUA_USE_MACOSX"]) for file in sorted(lua.glob("*.c"))]
            units += [(file, ["-DZ_HAVE_UNISTD_H"]) for file in sorted((CORPUS / "zlib-1.3.1").glob("*.c"))]
            units += [(CORPUS / "bzip2-1.0.8" / f"{name}.c", []) for name in ("blocksort", "huffman", "compress", "decompress", "bzlib")]
            for source, flags in units:
                if not source.exists():
                    raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
                for level in LEVELS:
                    _, _, instructions = compare(hlcc, source, flags, scratch, level)
                    total += instructions
                    print(f"same  {source.relative_to(ROOT)} {level} ({instructions} instructions)")
    print(f"PASS osu assembly ({total} instructions equal to the system assembler's)")


main()
