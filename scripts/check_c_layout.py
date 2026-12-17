#!/usr/bin/env python3
"""Compares hlcc with the system compiler on generated programs about structs, unions and their layout.

    check_c_layout.py HLCC [--count N] [--seed S]

Each program (N of them, 60 by default, from seed S, 67 by default)
declares a few structs and unions: members of integer and pointer types,
bit-fields (of any width, signed and not, unnamed and zero-width ones),
arrays, nested structs and unions, structs that are packed or under
#pragma pack(1, 2, 4 or 8), and members, bit-fields among them, with a
packed or aligned attribute of their own. It prints each type's size and
alignment and each member's
offset, then builds objects with designated initializers, compound
literals and member stores, copies them by assignment and memcpy, puns
them through unions, and prints the value of every member (never a
padding byte, whose value is unspecified). The system compiler's output
at -O0 is the reference; hlcc's at -O0 and -O2 must equal it.

The programs have no undefined behaviour: a value stored in a bit-field
fits it or is unsigned (and is then reduced), and union punning reads an
unsigned char array or an integer member no larger than the one written.
A program that disagrees is kept in build/layout/ and named in the failure.
The rules differ between targets (a zero-width or unnamed bit-field raises
a struct's alignment on Linux and not on macOS), so the check is worth
running on both, each against its own system compiler.
"""
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEPT = ROOT / "build/layout"
SCALARS = [("char", 8, True), ("signed char", 8, True), ("unsigned char", 8, False), ("short", 16, True),
           ("unsigned short", 16, False), ("int", 32, True), ("unsigned int", 32, False), ("long", 64, True),
           ("unsigned long", 64, False), ("long long", 64, True), ("unsigned long long", 64, False), ("_Bool", 1, False)]


class Program:
    def __init__(self, rng):
        self.rng = rng
        self.types = []  # (name, members); members: (name, kind, type text, bits, signed, extra)
        self.lines = []

    def scalar(self):
        return self.rng.choice(SCALARS)

    def record(self, number, depth):
        """Declares struct or union t{number}; returns its name."""
        rng = self.rng
        union = rng.random() < 0.25
        packed = not union and rng.random() < 0.2
        pragma = 0
        if not packed and rng.random() < 0.15:
            pragma = rng.choice([1, 2, 4, 8])
        members = []
        body = []
        fields = {"unsigned int": 32, "int": 32, "unsigned long long": 64, "long long": 64, "_Bool": 1, "unsigned char": 8,
                  "unsigned short": 16, "short": 16}
        for index in range(rng.randint(1, 6)):
            name = f"m{index}"
            pick = rng.random()
            if pick < 0.45:
                ty, bits, signed = self.scalar()
                attribute = ""
                if rng.random() < 0.1:
                    attribute = f" __attribute__((aligned({rng.choice([2, 4, 8, 16])})))"
                elif rng.random() < 0.05:
                    attribute = " __attribute__((packed))"
                body.append(f"{ty} {name}{attribute};")
                members.append((name, "scalar", ty, bits, signed, None))
            elif pick < 0.75 and not union:
                ty = rng.choice(list(fields))
                limit = fields[ty]
                if rng.random() < 0.1:
                    body.append(f"{rng.choice(list(fields))} : 0;")
                if rng.random() < 0.1:
                    other = rng.choice(list(fields))
                    body.append(f"{other} : {rng.randint(1, fields[other])};")
                width = rng.randint(1, limit)
                attribute = ""
                if rng.random() < 0.08:
                    attribute = f" __attribute__((aligned({rng.choice([1, 2, 4, 8])})))"
                elif rng.random() < 0.08:
                    attribute = " __attribute__((packed))"
                body.append(f"{ty} {name} : {width}{attribute};")
                members.append((name, "field", ty, width, ty in ("int", "long long", "short"), None))
            elif pick < 0.88:
                ty, bits, signed = self.scalar()
                count = rng.randint(1, 4)
                body.append(f"{ty} {name}[{count}];")
                members.append((name, "array", ty, bits, signed, count))
            elif depth < 2 and number > 0:
                inner = rng.randrange(number)
                body.append(f"t{inner} {name};")
                members.append((name, "nested", f"t{inner}", 0, False, inner))
            else:
                body.append(f"char *{name};")
                members.append((name, "pointer", "char *", 64, False, None))
        word = "union" if union else "struct"
        attribute = " __attribute__((packed))" if packed else ""
        if pragma:
            self.lines.append(f"#pragma pack(push, {pragma})")
        self.lines.append(f"typedef {word}{attribute} t{number}_s {{ " + " ".join(body) + f" }} t{number};")
        if pragma:
            self.lines.append("#pragma pack(pop)")
        self.types.append((f"t{number}", members, union))
        return f"t{number}"

    def value(self, bits, signed):
        rng = self.rng
        if bits == 1:
            return str(rng.randint(0, 1))
        if signed:
            limit = 1 << (bits - 1)
            return str(rng.randint(-limit, limit - 1))
        return f"{rng.randint(0, (1 << bits) - 1)}ull"

    def paths(self, index, prefix):
        """Every member of type t{index} that holds a printable value, as an access path."""
        name, members, union = self.types[index]
        for member, kind, ty, bits, signed, extra in members:
            if kind in ("scalar", "field"):
                yield (f"{prefix}.{member}", bits, signed, kind == "field")
            elif kind == "array":
                for element in range(extra):
                    yield (f"{prefix}.{member}[{element}]", bits, signed, False)
            elif kind == "nested":
                yield from self.paths(extra, f"{prefix}.{member}")
            if union:
                break

    def text(self):
        rng = self.rng
        out = ["#include <stdio.h>", "#include <stddef.h>", "#include <string.h>"]
        count = rng.randint(2, 5)
        for number in range(count):
            self.record(number, 0)
        out += self.lines
        out.append("static void show(const char *what, unsigned long long value) { printf(\"%s %llx\\n\", what, value); }")
        out.append("int main(void) {")
        for name, members, union in self.types:
            out.append(f"show(\"sizeof {name}\", sizeof({name})); show(\"alignof {name}\", _Alignof({name}));")
            for member, kind, *_ in members:
                if kind != "field":
                    out.append(f"show(\"offsetof {name}.{member}\", offsetof({name}, {member}));")
        for index, (name, members, union) in enumerate(self.types):
            out.append(f"{{ {name} a; memset(&a, 0, sizeof a);")
            for path, bits, signed, field in self.paths(index, "a"):
                out.append(f"{path} = {self.value(bits, signed)};")
            out.append(f"{name} b = a; {name} c; memcpy(&c, &a, sizeof a);")
            for path, bits, signed, field in self.paths(index, "b"):
                out.append(f"show(\"{name} {path}\", (unsigned long long){path});")
            for path, bits, signed, field in self.paths(index, "c"):
                out.append(f"show(\"{name} {path}\", (unsigned long long){path});")
            out.append(f"{name} *p = &b; {name} d = *p;")
            for path, bits, signed, field in self.paths(index, "d"):
                if rng.random() < 0.5:
                    out.append(f"{path} += 1;")
                out.append(f"show(\"{name} {path}\", (unsigned long long){path});")
            out.append("}")
            given = [path for path in self.paths(index, "") if rng.random() < 0.5]
            if given and not union:
                parts = ", ".join(f"{path[0]} = {self.value(path[1], path[2])}" for path in given[:4]
                                  if "[" not in path[0].split(".")[-1] and path[0].count(".") == 1)
                if parts:
                    out.append(f"{{ {name} e = {{ {parts} }};")
                    for path, bits, signed, field in self.paths(index, "e"):
                        out.append(f"show(\"init {name} {path}\", (unsigned long long){path});")
                    out.append(f"{name} f = ({name}){{ {parts} }};")
                    for path, bits, signed, field in self.paths(index, "f"):
                        out.append(f"show(\"literal {name} {path}\", (unsigned long long){path});")
                    out.append("}")
            out.append(f"{{ union {{ {name} t; unsigned char bytes[sizeof({name})]; }} u; memset(&u, 0, sizeof u);")
            for path, bits, signed, field in self.paths(index, "u.t"):
                out.append(f"{path} = {self.value(bits, signed)};")
            out.append(f"unsigned long long sum = 0; for (unsigned i = 0; i < sizeof u.bytes; i++) sum = sum * 31 + u.bytes[i];")
            out.append(f"show(\"bytes {name}\", sum); }}")
        out += ["return 0;", "}"]
        return "\n".join(out) + "\n"


def run(command, cwd):
    return subprocess.run(command, cwd=cwd, capture_output=True, timeout=120)


def main():
    arguments = sys.argv[1:]
    if not arguments:
        sys.exit(__doc__)
    hlcc = str(pathlib.Path(arguments.pop(0)).resolve())
    count, seed = 60, 67
    while arguments:
        option = arguments.pop(0)
        if option == "--count" and arguments:
            count = int(arguments.pop(0))
        elif option == "--seed" and arguments:
            seed = int(arguments.pop(0))
        else:
            sys.exit(__doc__)
    rng = random.Random(seed)
    flags = ["-std=gnu17", "-w", "-fwrapv"]
    with tempfile.TemporaryDirectory() as scratch:
        for number in range(count):
            source = pathlib.Path(scratch) / f"layout{number}.c"
            source.write_text(Program(rng).text())
            built = run(["cc", *flags, "-O0", str(source), "-o", "reference"], scratch)
            if built.returncode != 0:
                sys.exit(f"FAIL c layout: the system compiler rejects program {number}:\n{built.stderr.decode()[:2000]}")
            expected = run(["./reference"], scratch).stdout
            for level in ("-O0", "-O2"):
                built = run([hlcc, "cc", *flags, level, str(source), "-o", "mine"], scratch)
                got = run(["./mine"], scratch).stdout if built.returncode == 0 else b""
                if built.returncode != 0 or got != expected:
                    KEPT.mkdir(parents=True, exist_ok=True)
                    shutil.copy(source, KEPT / source.name)
                    if built.returncode != 0:
                        detail = built.stderr.decode()[:2000]
                    else:
                        wanted, have = expected.decode().splitlines(), got.decode().splitlines()
                        first = next((i for i in range(min(len(wanted), len(have))) if wanted[i] != have[i]), min(len(wanted), len(have)))
                        detail = f"first difference at output line {first}: expected {wanted[first:first + 1]}, got {have[first:first + 1]}"
                    sys.exit(f"FAIL c layout: program {number} (seed {seed}) at {level}, kept as {KEPT / source.name}\n{detail}")
    print(f"PASS c layout ({count} programs, seed {seed}, hlcc at -O0 and -O2 against the system compiler)")


if __name__ == "__main__":
    main()
