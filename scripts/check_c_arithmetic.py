#!/usr/bin/env python3
"""Compares hlcc with the system compiler on generated programs about integer arithmetic.

    check_c_arithmetic.py HLCC [--count N] [--seed S]

Each program (N of them, 80 by default, from seed S, 67 by default) holds
variables of every integer type, _Bool and bit-fields of a struct, and
prints the values of generated expressions over them: arithmetic, bitwise
operators, shifts, comparisons, casts, the conditional operator, the
comma operator, and compound assignments, which C's usual conversions and
promotions make subtle. The system compiler's output at -O0 is the
reference; hlcc's at -O0 and at -O2 must equal it.

There is no undefined behaviour: both compile with -fwrapv (as the Linux
kernel does), a shift count is taken modulo a width it fits and the value
shifted is unsigned, and a divisor is never 0 or -1. A program that
disagrees is kept in build/arithmetic/ and named in the failure.
Prints PASS and exits 0, or names the first disagreement and exits 1.
"""
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEPT = ROOT / "build/arithmetic"
TYPES = [("_Bool", 1), ("char", 8), ("signed char", 8), ("unsigned char", 8), ("short", 16), ("unsigned short", 16),
         ("int", 32), ("unsigned int", 32), ("long", 64), ("unsigned long", 64), ("long long", 64),
         ("unsigned long long", 64)]
FIELDS = [("f3", "unsigned int", 3), ("f5", "int", 5), ("f12", "unsigned int", 12), ("f31", "int", 31),
          ("fb", "_Bool", 1), ("fl", "unsigned long", 40)]


class Program:
    def __init__(self, rng):
        self.rng = rng
        self.variables = []

    def literal(self, bits):
        rng = self.rng
        choice = rng.random()
        if choice < 0.3:
            return str(rng.choice([0, 1, 2, 3, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128, 255, 256, 1000]))
        if choice < 0.5:
            return f"{rng.choice([-1, -2, -128, -129, -32768, -65536])}"
        if choice < 0.7:
            return f"0x{rng.getrandbits(32):x}u"
        return f"0x{rng.getrandbits(64):x}ull"

    def operand(self, depth):
        rng = self.rng
        if depth <= 0 or rng.random() < 0.3:
            pick = rng.random()
            if pick < 0.55:
                return rng.choice(self.variables)[0]
            if pick < 0.75:
                return "s." + rng.choice(FIELDS)[0]
            return self.literal(64)
        return self.expression(depth - 1)

    def expression(self, depth):
        rng = self.rng
        a, b = self.operand(depth), self.operand(depth)
        kind = rng.randint(0, 13)
        if kind <= 3:
            return f"({a} {rng.choice(['+', '-', '*', '&', '|', '^'])} {b})"
        if kind == 4:
            unsigned = rng.choice(["unsigned int", "unsigned long long"])
            width = 32 if unsigned == "unsigned int" else 64
            return f"(({unsigned})({a}) {rng.choice(['<<', '>>'])} (({b}) & {width - 1}))"
        if kind == 5:
            return f"((long long)({a}) >> (({b}) & 63))"
        if kind == 6:
            operator = rng.choice(["/", "%"])
            return f"(({b}) != 0 && ({b}) != -1 ? ({a}) {operator} ({b}) : 0)"
        if kind == 7:
            return f"({a} {rng.choice(['<', '<=', '>', '>=', '==', '!='])} {b})"
        if kind == 8:
            return f"(({rng.choice(TYPES)[0]})({a}))"
        if kind == 9:
            return f"(({a}) ? ({b}) : ({self.operand(depth)}))"
        if kind == 10:
            return f"({rng.choice(['-', '~', '!'])}({a}))"
        if kind == 11:
            return f"(({a}) {rng.choice(['&&', '||'])} ({b}))"
        if kind == 12:
            return f"(({a}), ({b}))"
        return f"({a} {rng.choice(['+', '-'])} ({rng.choice(TYPES)[0]})({b}))"

    def statement(self):
        rng = self.rng
        target = rng.choice(self.variables + [("s." + f[0], f[1]) for f in FIELDS])[0]
        operator = rng.choice(["=", "+=", "-=", "*=", "&=", "|=", "^=", "<<=", ">>=", "/="])
        value = self.expression(rng.randint(1, 3))
        if operator in ("<<=", ">>="):
            return f"{target} = (unsigned long long)({target}) {operator[:2]} (({value}) & 7);"
        if operator == "/=":
            return f"{{ long long d = ({value}); if (d != 0 && d != -1) {target} /= d; }}"
        return f"{target} {operator} {value};"

    def text(self):
        rng = self.rng
        out = ["#include <stdio.h>",
               "struct bits { " + " ".join(f"{t} {n} : {w};" for n, t, w in FIELDS) + " };"]
        for index, (ty, bits) in enumerate(TYPES * 2):
            name = f"v{index}"
            self.variables.append((name, ty))
            out.append(f"static {ty} {name} = {self.literal(bits)};")
        out.append("static struct bits s = { " + ", ".join(str(rng.randint(0, 3)) for _ in FIELDS) + " };")
        out.append("static void show(int line, unsigned long long value) { printf(\"%d %llx\\n\", line, value); }")
        out.append("int main(void) {")
        for line in range(rng.randint(20, 40)):
            if rng.random() < 0.4:
                out.append(self.statement())
            out.append(f"show({line}, (unsigned long long)({self.expression(rng.randint(1, 4))}));")
        for name, _ in self.variables:
            out.append(f"show(-1, (unsigned long long){name});")
        for name, _, _ in FIELDS:
            out.append(f"show(-2, (unsigned long long)s.{name});")
        out += ["return 0;", "}"]
        return "\n".join(out) + "\n"


def run(command, cwd):
    return subprocess.run(command, cwd=cwd, capture_output=True, timeout=120)


def main():
    arguments = sys.argv[1:]
    if not arguments:
        sys.exit(__doc__)
    hlcc = str(pathlib.Path(arguments.pop(0)).resolve())
    count, seed = 80, 67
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
            source = pathlib.Path(scratch) / f"arithmetic{number}.c"
            source.write_text(Program(rng).text())
            built = run(["cc", *flags, "-O0", str(source), "-o", "reference"], scratch)
            if built.returncode != 0:
                sys.exit(f"FAIL c arithmetic: the system compiler rejects program {number}:\n{built.stderr.decode()[:2000]}")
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
                    sys.exit(f"FAIL c arithmetic: program {number} (seed {seed}) at {level}, kept as {KEPT / source.name}\n{detail}")
    print(f"PASS c arithmetic ({count} programs, seed {seed}, hlcc at -O0 and -O2 against the system compiler)")


if __name__ == "__main__":
    main()
