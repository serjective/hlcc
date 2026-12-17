#!/usr/bin/env python3
"""Differential check of hlcc's C preprocessor against the system compiler.

Both preprocess the same file; both outputs are then lexed by hlcc and the
token sequences (kind and spelling) are compared. Line structure and white
space are not compared. Usage: check_preprocess.py HLCC [--corpus]"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(command, expected=0):
    result = subprocess.run(list(map(str, command)), capture_output=True, timeout=600)
    if result.returncode != expected:
        raise RuntimeError(f"{command}: exit {result.returncode}\n" + result.stderr.decode(errors="replace")[:2000])
    return result.stdout

def tokens(hlcc, text, scratch, name):
    path = scratch / name
    path.write_bytes(text)
    lines = run([hlcc, "cc", "--dump-tokens", "-std=c17", path]).decode(errors="replace").splitlines()
    return [tuple(line.split(" ", 2)[1:]) for line in lines]

def stubs(source, directory):
    """Empty files for every <header> the source names, so that neither
    preprocessor needs a real system header."""
    names = set()
    for path in [source, *source.parent.glob("*.h")]:
        names |= set(re.findall(rb'^[ \t]*#[ \t]*include[ \t]*<([^>\n]+)>', path.read_bytes(), re.M))
    for name in names:
        target = directory / name.decode()
        if (source.parent / name.decode()).exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("")

SAME_ANSWERS = {
    "sqlite3.c": ["-D__has_attribute(x)=1", "-D__has_extension(x)=1", "-D__has_feature(x)=0"],
}

def compare(hlcc, source, scratch):
    stub_dir = scratch / ("stubs-" + source.stem)
    stub_dir.mkdir()
    stubs(source, stub_dir)
    ours = run([hlcc, "cc", "-E", "-undef", "-nostdinc", "-std=c17", *SAME_ANSWERS.get(source.name, []), "-I", source.parent, "-I", stub_dir, source])
    theirs = run(["cc", "-E", "-P", "-undef", "-nostdinc", "-std=c17", "-Wno-everything", "-I", source.parent, "-I", stub_dir, source])
    a = tokens(hlcc, ours, scratch, source.stem + ".hlcc.i")
    b = tokens(hlcc, theirs, scratch, source.stem + ".cc.i")
    if a != b:
        at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        raise RuntimeError(f"{source}: token {at} differs ({len(a)} vs {len(b)} tokens)\n"
                           f"  hlcc: {a[max(at - 4, 0):at + 4]}\n  cc:   {b[max(at - 4, 0):at + 4]}")
    return len(a)

def main():
    hlcc = Path(sys.argv[1]).resolve()
    cases = sorted((ROOT / "tests/c/pp").glob("*.c"))
    if "--corpus" in sys.argv:
        corpus = ROOT / "build/corpus"
        cases += [corpus / "cjson-1.7.18/cJSON.c", corpus / "sqlite-amalgamation-3.47.2/sqlite3.c"]
        cases += sorted((corpus / "zlib-1.3.1").glob("*.c"))
        missing = [str(case) for case in cases if not case.exists()]
        if missing:
            raise RuntimeError("corpus files are missing (run scripts/corpus.py): " + ", ".join(missing))
    with tempfile.TemporaryDirectory() as directory:
        for case in cases:
            count = compare(hlcc, case, Path(directory))
            print(f"same {count:8} tokens  {case.relative_to(ROOT)}")
    print(f"PASS preprocess ({len(cases)} files)")

main()
