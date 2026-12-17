#!/usr/bin/env python3
"""Compares hlcc with the system compiler on generated programs about scopes and cleanups.

    check_c_scopes.py HLCC [--count N] [--seed S]

Each program (N of them, 120 by default, from seed S, 67 by default) mixes
variables with the cleanup attribute, a for whose first part declares one,
the Linux kernel's scoped_guard() pattern (a for whose step jumps to a label
inside an "if (0)" of its body), statement expressions with cleanups of
their own (and jumps out of them), while loops, the kernel's
do { } while (0), switch, and break, continue, return and goto out of
scopes; every cleanup and every step prints a number. The system compiler's
output at -O0 is the reference; hlcc's at -O0 and at -O2 must equal it.

The programs are valid C with GNU extensions: jumps only leave scopes (the
one label is at the end of each function, after its only cleanup
declarations at the top), and every loop is bounded by a counter. A program
that disagrees is kept in build/scopes/ and named in the failure.
Prints PASS and exits 0, or names the first disagreement and exits 1.
"""
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEPT = ROOT / "build/scopes"


class Program:
    """One generated translation unit: a few functions and a main that calls them."""

    def __init__(self, rng):
        self.rng = rng
        self.number = 0

    def fresh(self):
        self.number += 1
        return self.number

    def block(self, depth, loops, switches):
        """Statements of one block; `loops` and `switches` say what break and continue may leave."""
        lines = []
        for _ in range(self.rng.randint(1, 4)):
            lines += self.statement(depth, loops, switches)
        return lines

    def statement(self, depth, loops, switches):
        rng = self.rng
        n = self.fresh()
        # Not at a function's top level: a goto out before it would jump into its scope.
        choices = ["trace", "expression", "exit"] + (["cleanup"] if depth > 0 else [])
        if depth < 4:
            choices += ["block", "for", "guard", "while", "switch", "do"] * 2
        kind = rng.choice(choices)
        if kind == "trace":
            return [f"trace({n});"]
        if kind == "cleanup":
            return [f"int c{n} __attribute__((cleanup(drop))) = {n}; trace({n});"]
        if kind == "expression":
            leave = ""
            if rng.random() < 0.4:
                exits = ["return acc", "goto out"] + (["break", "continue"] if loops else (["break"] if switches else []))
                leave = f"if (step() % {rng.randint(2, 7)} == 0) {rng.choice(exits)}; "
            return [f"acc += ({{ int s{n} __attribute__((cleanup(drop))) = {n}; trace({n}); {leave}s{n} % 7; }});"]
        if kind == "exit":
            exits = ["return", "goto"]
            if loops:
                exits += ["break", "continue"]
            elif switches:
                exits += ["break"]
            how = rng.choice(exits)
            period = rng.randint(2, 7)
            if how == "return":
                return [f"if (step() % {period} == 0) return acc + {n};"]
            if how == "goto":
                return [f"if (step() % {period} == 0) goto out;"]
            return [f"if (step() % {period} == 0) {how};"]
        if kind == "block":
            return ["{"] + self.block(depth + 1, loops, switches) + ["}"]
        if kind == "for":
            bound = rng.randint(1, 3)
            return [f"for (int i{n} __attribute__((cleanup(drop))) = {n}, k{n} = 0; k{n} < {bound}; k{n}++) {{",
                    f"trace({n} * 100 + k{n});"] + self.block(depth + 1, True, False) + ["}"]
        if kind == "guard":
            return [f"for (int g{n} __attribute__((cleanup(drop))) = {n}; g{n}; ({{ goto done{n}; }}))",
                    f"if (0) {{ done{n}: break; }} else {{"] + self.block(depth + 1, True, False) + ["}"]
        if kind == "do":
            return ["do {", f"trace({n});"] + self.block(depth + 1, True, False) + ["} while (0);"]
        if kind == "while":
            bound = rng.randint(1, 3)
            return ["{", f"int w{n} = 0;", f"while (w{n} < {bound}) {{", f"w{n}++; trace({n} * 100 + w{n});"] \
                + self.block(depth + 1, True, False) + ["}", "}"]
        return [f"switch (step() % 3) {{", "case 0: {"] + self.block(depth + 1, loops, True) + ["}", "break;",
                "case 1: {"] + self.block(depth + 1, loops, True) + ["}", "/* fall through */",
                "default: {"] + self.block(depth + 1, loops, True) + ["}", "}"]

    def text(self, functions):
        out = ["#include <stdio.h>",
               "static int counter;",
               "static int step(void) { return ++counter; }",
               "static void trace(int n) { printf(\"%d \", n); }",
               "static void drop(int *p) { printf(\"~%d \", *p); }"]
        for index in range(functions):
            out.append(f"static int f{index}(int sel) {{")
            out.append("int acc = sel;")
            out.append(f"int head __attribute__((cleanup(drop))) = {1000 + index};")
            out += self.block(0, False, False)
            out += ["out:", "trace(-1);", "return acc;", "}"]
        out.append("int main(void) {")
        for index in range(functions):
            out.append(f"for (int sel = 0; sel < 3; sel++) printf(\"= %d\\n\", f{index}(sel));")
        out += ["return 0;", "}"]
        return "\n".join(out) + "\n"


def run(command, cwd):
    return subprocess.run(command, cwd=cwd, capture_output=True, timeout=120)


def main():
    arguments = sys.argv[1:]
    if not arguments:
        sys.exit(__doc__)
    hlcc = str(pathlib.Path(arguments.pop(0)).resolve())
    count, seed = 120, 67
    while arguments:
        option = arguments.pop(0)
        if option == "--count" and arguments:
            count = int(arguments.pop(0))
        elif option == "--seed" and arguments:
            seed = int(arguments.pop(0))
        else:
            sys.exit(__doc__)
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as scratch:
        for number in range(count):
            source = pathlib.Path(scratch) / f"scopes{number}.c"
            source.write_text(Program(rng).text(3))
            built = run(["cc", "-std=gnu17", "-w", "-O0", str(source), "-o", "reference"], scratch)
            if built.returncode != 0:
                sys.exit(f"FAIL c scopes: the system compiler rejects program {number}:\n{built.stderr.decode()[:2000]}")
            expected = run(["./reference"], scratch).stdout
            for level in ("-O0", "-O2"):
                built = run([hlcc, "cc", "-std=gnu17", "-w", level, str(source), "-o", "mine"], scratch)
                got = run(["./mine"], scratch).stdout if built.returncode == 0 else b""
                if built.returncode != 0 or got != expected:
                    KEPT.mkdir(parents=True, exist_ok=True)
                    shutil.copy(source, KEPT / source.name)
                    detail = built.stderr.decode()[:2000] if built.returncode != 0 else \
                        f"expected:\n{expected.decode()[:1500]}\ngot:\n{got.decode()[:1500]}"
                    sys.exit(f"FAIL c scopes: program {number} (seed {seed}) at {level}, kept as {KEPT / source.name}\n{detail}")
    print(f"PASS c scopes ({count} programs, seed {seed}, hlcc at -O0 and -O2 against the system compiler)")


if __name__ == "__main__":
    main()
