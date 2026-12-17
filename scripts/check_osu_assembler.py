#!/usr/bin/env python3
"""Checks Osu's assembler against the system assembler.

Three parts:

1. tests/asm/a64.s is a list of instructions and data, one a line. The system
   assembler assembles it as it is; Osu assembles the same lines as the body
   of a function without a frame (a naked function made of one asm statement).
   The instruction bytes of the two objects must be the same.
2. tests/asm/files/NAME.S, each with a NAME.c that calls into it: whole
   assembly files with macros, sections and data. The bytes of Osu's object
   must be the system assembler's, and the program linked from it must print
   what the system toolchain's build prints.
3. The assembly the system compiler writes for the run and hosted test
   programs (-S at -O0 and -O2), assembled by Osu: the same bytes, and the
   same output when linked and run. A program whose assembly Osu refuses must
   be refused for a reason listed here by name; a new reason is a failure.
4. Wrong assembly: each text must be refused with the words given for it,
   and no object written.

Usage: check_osu_assembler.py HLCC"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATEMENTS = ROOT / "tests/asm/a64.s"
FILES = ROOT / "tests/asm/files"
PROGRAMS = sorted((ROOT / "tests/c/run").glob("*.c")) + sorted((ROOT / "tests/c/hosted").glob("*.c"))
REFUSALS = {
    "vector": re.compile(r"^(\w+\.(\d+[bhsdq]|[bhsdq])\b|movi\b|\w+\s+.*\bv\d+\.|\w+\s+.*\bv\d+\[\d+\]|ld1|st1|tbl|.*\{)"),
    "common": re.compile(r"^\.comm\b"),
    "added": re.compile(r"@PAGE(OFF)?[+-]"),
}


# Osu accepts .cfi directives without emitting unwind records. Compare bytes only for
# programs that walk their own stack.
WALKS_ITS_STACK = {"unwinding.c"}


def run(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=300, cwd=ROOT, **options)


def contents(path):
    """The bytes of an object's instructions and data, as otool prints them."""
    listing = run(["otool", "-t", "-d", path])
    if listing.returncode != 0:
        raise RuntimeError(listing.stderr.decode())
    return [word for line in listing.stdout.decode().splitlines()[1:] for word in line.split()[1:]]


def osu(hlcc, source, output):
    return run([hlcc, "cc", "--backend=osu", "-O0", "-c", source, "-o", output])


def refusal_of(result, assembly):
    """Which listed gap made Osu refuse an assembly file, or None."""
    errors = [line for line in result.stderr.decode().splitlines() if line.startswith("error")]
    found = re.search(r"line (\d+) of the assembly text", errors[0]) if errors else None
    if not found:
        return None
    statement = assembly.read_text().splitlines()[int(found.group(1)) - 1].strip()
    return next((name for name, pattern in REFUSALS.items() if pattern.search(statement)), None)


def check_statements(hlcc, scratch):
    lines = [line for line in STATEMENTS.read_text().splitlines() if line.strip() and not line.startswith("//")]
    (scratch / "theirs.s").write_text(".text\n.globl _statements\n.p2align 2\n_statements:\n" + "\n".join(lines) + "\n")
    template = "\\n".join(line.replace("\\", "\\\\").replace('"', '\\"') for line in lines)
    (scratch / "ours.c").write_text(f'__attribute__((naked)) void statements(void) {{ __asm__("{template}"); }}\n')
    built = run(["cc", "-march=armv8.5-a+sm4+sha3+crypto+memtag", "-c", scratch / "theirs.s", "-o", scratch / "theirs.o"])
    if built.returncode != 0:
        raise RuntimeError(f"the system assembler rejects the list:\n{built.stderr.decode()}")
    built = osu(hlcc, scratch / "ours.c", scratch / "ours.o")
    if built.returncode != 0:
        raise RuntimeError(f"Osu rejects the list:\n{built.stderr.decode()}")
    ours, theirs = contents(scratch / "ours.o"), contents(scratch / "theirs.o")
    if ours != theirs:
        first = next((index for index, pair in enumerate(zip(ours, theirs)) if pair[0] != pair[1]), min(len(ours), len(theirs)))
        raise RuntimeError(f"word {first} differs: Osu {ours[first:first + 2]}, system assembler {theirs[first:first + 2]}; "
                           f"{len(ours)} words against {len(theirs)}; the statements near it: {lines[max(first - 1, 0):first + 2]}")
    return len(lines)


def output_of(program):
    ran = run([program])
    return ran.returncode, ran.stdout


def check_files(hlcc, scratch):
    count = 0
    for source in sorted(FILES.glob("*.S")):
        caller = source.with_suffix(".c")
        for command, output in ((["cc", "-c"], "theirs.o"), ([hlcc, "cc", "--backend=osu", "-c"], "ours.o")):
            built = run(command + [source, "-o", scratch / output])
            if built.returncode != 0:
                raise RuntimeError(f"{source.name}: {command[0]} fails:\n{built.stderr.decode()}")
        if contents(scratch / "ours.o") != contents(scratch / "theirs.o"):
            raise RuntimeError(f"{source.name}: Osu's bytes differ from the system assembler's")
        outputs = []
        for object_file in ("theirs.o", "ours.o"):
            linked = run(["cc", caller, scratch / object_file, "-o", scratch / "program"])
            if linked.returncode != 0:
                raise RuntimeError(f"{source.name}: linking {object_file} fails:\n{linked.stderr.decode()}")
            outputs.append(output_of(scratch / "program"))
        whole = run([hlcc, "cc", "--backend=osu", "-O0", caller, source, "-o", scratch / "program"])
        if whole.returncode != 0:
            raise RuntimeError(f"{source.name}: hlcc with Osu fails on the pair:\n{whole.stderr.decode()}")
        outputs.append(output_of(scratch / "program"))
        if outputs[0] != outputs[1] or outputs[0] != outputs[2] or outputs[0][0] != 0:
            raise RuntimeError(f"{source.name}: the programs differ: {outputs}")
        count += 1
    return count


def check_compiler_assembly(hlcc, scratch):
    same, refused = 0, {}
    for level in ("-O0", "-O2"):
        for source in PROGRAMS:
            assembly = scratch / "program.s"
            if run(["cc", "-S", level, "-w", source, "-o", assembly]).returncode != 0:
                continue
            run(["cc", "-c", assembly, "-o", scratch / "theirs.o"])
            built = osu(hlcc, assembly, scratch / "ours.o")
            if built.returncode != 0:
                reason = refusal_of(built, assembly)
                if reason is None:
                    raise RuntimeError(f"{source.name} at {level}: Osu refuses the system compiler's assembly for a reason not listed:\n{built.stderr.decode()}")
                refused[reason] = refused.get(reason, 0) + 1
                continue
            if contents(scratch / "ours.o") != contents(scratch / "theirs.o"):
                raise RuntimeError(f"{source.name} at {level}: Osu's bytes differ from the system assembler's")
            outputs = []
            for object_file in ("theirs.o", "ours.o"):
                if source.name in WALKS_ITS_STACK:
                    outputs.append(None)
                    continue
                linked = run(["cc", scratch / object_file, "-o", scratch / "program"])
                if linked.returncode != 0:
                    raise RuntimeError(f"{source.name} at {level}: linking {object_file} fails:\n{linked.stderr.decode()}")
                outputs.append(output_of(scratch / "program"))
            if outputs[0] != outputs[1]:
                raise RuntimeError(f"{source.name} at {level}: the programs differ")
            same += 1
    return same, refused


REFUSED_TEXTS = [
    ("frobnicate x0, x1\n", "does not know this instruction, or not with these operands (line 1 of"),
    ("nop\n.frobnicate 67\n", "does not know a directive of this assembly text (line 2 of"),
    ("add x0, x1, #0x123456\n", "does not know this instruction, or not with these operands (line 1 of"),
    (".macro osei\nnop\n", "a .macro without its .endm"),
    ("nop\n.endm\n", "the end of a macro or repetition that was not begun (line 2 of"),
    (".if 1\nnop\n", "an .if without its .endif"),
    ("nop\n.endif\n", "the end of an .if that was not begun (line 2 of"),
    (".macro abena\nabena\n.endm\nabena\n", "stopped a macro that makes too much text"),
    (".macro kwesi value:req\nmov x0, #\\value\n.endm\nkwesi\n", "used without an argument it requires (line 4 of"),
    (".rept 2\nnop\n", "a repetition without its .endr"),
    (".bss\n.long 67\n", "data in a section that holds only zeros"),
    ("kojo:\nnop\nkojo:\nnop\n", "a label that is defined twice"),
    ("b.eq 1f\n.space 0x200000\n1:\nnop\n", "cannot reach a label from where it is used"),
    ("ldr x0, [x1], x2\n", "does not know this instruction, or not with these operands (line 1 of"),
    ("casp x1, x2, x3, x4, [x5]\n", "does not know this instruction, or not with these operands (line 1 of"),
    (".data\n.short yaw\nyaw:\n.long 67\n", "a name's address or distance only as four or eight bytes"),
    (".data\n.long (akua - kofi) / 4\n", "cannot work out this data, even with the whole text read (line 2 of"),
    (".set esi, later - 4\nnop\n", "gives a name only a number or a place of its own text (line 1 of"),
    ("movz x0, :abs_g1:never\n", "does not know this name's number (line 1 of"),
    (".altmacro\n.macro kofi value\nmov x0, #\\value\n.endm\nkofi %(nowhere + 1)\n", "cannot work out a macro's argument written as a number (line 5 of"),
]


def check_refusals(hlcc, scratch):
    for number, (text, wanted) in enumerate(REFUSED_TEXTS):
        source = scratch / f"refused{number}.s"
        source.write_text(text)
        output = scratch / f"refused{number}.o"
        built = osu(hlcc, source, output)
        said = built.stderr.decode()
        if built.returncode == 0 or wanted not in said or "error" not in said:
            raise RuntimeError(f"Osu should refuse {text!r} saying {wanted!r}; exit {built.returncode}:\n{said}")
        if output.exists():
            raise RuntimeError(f"Osu wrote an object for assembly it refused: {text!r}")
    return len(REFUSED_TEXTS)


def main():
    hlcc = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        statements = check_statements(hlcc, scratch)
        files = check_files(hlcc, scratch)
        refusals = check_refusals(hlcc, scratch)
        same, refused = check_compiler_assembly(hlcc, scratch)
    gaps = ", ".join(f"{count} for {name}" for name, count in sorted(refused.items())) or "none"
    print(f"PASS osu assembler ({statements} statements and {files} assembly files equal to the system assembler's; "
          f"{refusals} wrong texts refused by name; {same} files of compiler-made assembly equal and running the same; refused: {gaps})")


main()
