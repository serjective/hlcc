#!/usr/bin/env python3
"""Checks that MIR text can be read back.

For each C file, `hlcc cc --emit-mir` prints the module. The reader
(examples/mir_text) must then

    print exactly the same text again after reading and verifying it, and
    give Osu a module that compiles to the object Osu makes of the C file
    itself, byte for byte,

so the text says everything the code generator reads. A file whose module has
assembly instructions is skipped and counted: the text does not carry their
operands, and the reader refuses them.

The files are tests/c/run/*.c and tests/c/run/external/*.c; with --corpus,
also SQLite, Lua, zlib, bzip2 and cJSON from build/corpus (scripts/corpus.py).
Usage: check_mir_text.py HLCC MIR_TEXT [--corpus]"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "build/corpus"
TARGET = "aarch64-apple-darwin"


def run(command):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=600)


def must(result, what):
    if result.returncode != 0:
        raise RuntimeError(f"{what}: exit {result.returncode}\n{result.stdout.decode()}{result.stderr.decode()}")
    return result


def check(hlcc, reader, source, flags, scratch):
    """True when the file was compared, False when it was skipped for its assembly."""
    printed = must(run([hlcc, "cc", "--backend=osu", "-w", "-O0", *flags, "--emit-mir", source]), f"{source.name}: --emit-mir").stdout
    if b" assembly " in printed or b" assembly_branch " in printed or printed.startswith(b"assembly | "):
        return False
    first, second = scratch / "first.mir", scratch / "second.mir"
    first.write_bytes(printed)
    must(run([reader, TARGET, first, second]), f"{source.name}: the reader rejects hlcc's own text")
    if second.read_bytes() != printed:
        raise RuntimeError(f"{source.name}: the text read back is not the text printed")
    direct, through = scratch / "direct.o", scratch / "through.o"
    must(run([hlcc, "cc", "--backend=osu", "-w", "-O0", *flags, "-c", source, "-o", direct]), f"{source.name}: Osu")
    must(run([reader, TARGET, first, through, "object"]), f"{source.name}: Osu on the module read from text")
    if direct.read_bytes() != through.read_bytes():
        raise RuntimeError(f"{source.name}: the module read from text compiles to a different object")
    return True


def main():
    hlcc, reader = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if sys.argv[3:] not in ([], ["--corpus"]):
        raise SystemExit(__doc__)
    units = [(file, []) for file in sorted((ROOT / "tests/c/run").glob("*.c")) + sorted((ROOT / "tests/c/run/external").glob("*.c"))]
    if sys.argv[3:]:
        units += [(CORPUS / "sqlite-amalgamation-3.47.2/sqlite3.c", []), (CORPUS / "cjson-1.7.18/cJSON.c", [])]
        units += [(file, ["-DLUA_USE_MACOSX"]) for file in sorted((CORPUS / "lua-5.4.7/src").glob("*.c"))]
        units += [(file, ["-DZ_HAVE_UNISTD_H"]) for file in sorted((CORPUS / "zlib-1.3.1").glob("*.c"))]
        units += [(CORPUS / "bzip2-1.0.8" / f"{name}.c", []) for name in ("blocksort", "huffman", "compress", "decompress", "bzlib")]
    compared, skipped = 0, []
    with tempfile.TemporaryDirectory() as directory:
        for source, flags in units:
            if not source.exists():
                raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
            if check(hlcc, reader, source, flags, Path(directory)):
                compared += 1
            else:
                skipped.append(source.name)
    if skipped:
        print("skipped for their assembly instructions: " + " ".join(skipped))
    print(f"PASS mir text ({compared} modules read back exactly and compiled to the same object, {len(skipped)} skipped)")


main()
