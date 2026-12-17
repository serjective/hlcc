#!/usr/bin/env python3
"""Compares hlcc's calls with the system compiler's on generated programs, across object files.

    check_c_calls.py HLCC [--count N] [--seed S]

Each program (N of them, 40 by default, from seed S, 67 by default) has a
header with a few types and the prototypes of a few functions, a file
that defines the functions and a file whose main() calls them. The types
are integers of every size, float, double, long double, pointers, and
structs and unions built of them: small ones that go in registers, larger
ones that go by reference, ones of floats or doubles alone (homogeneous
floating-point aggregates), ones with bit-fields, arrays or nested
records, packed ones and ones aligned to 16 bytes (by an attribute of
their own or of their first member). A function takes up to 14 parameters (more than the registers
hold, so some go on the stack) and returns a scalar, a struct or nothing;
some are variadic and read their arguments with va_arg (but for records
aligned beyond 8 bytes, which hlcc reports it cannot pass through "..." yet). Every function
prints each parameter, member by member, and returns a value that main()
prints the same way.

Both files are compiled by the system compiler and by hlcc (at -O0 and
-O2) and linked in every pairing: main and the functions by the same
compiler, and each by a different one, so that a call made by one
compiler meets a function compiled by the other. Every pairing must print
what the system compiler's own program prints. A program that disagrees is
kept in build/calls/ and named in the failure. Floating constants are
written, and floating values printed, in hexadecimal, so that they are
read and compared exactly.
"""
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEPT = ROOT / "build/calls"
LINUX = sys.platform.startswith("linux")
INTEGERS = [("char", 8, None), ("signed char", 8, True), ("unsigned char", 8, False), ("short", 16, True),
            ("unsigned short", 16, False), ("int", 32, True), ("unsigned int", 32, False), ("long", 64, True),
            ("unsigned long", 64, False), ("long long", 64, True), ("unsigned long long", 64, False), ("_Bool", 1, False)]
FLOATS = ["float", "double", "long double"]


class Type:
    """A scalar (kind int, float or pointer) or a record (kind struct or union)."""

    def __init__(self, kind, name, bits=0, signed=False, members=None):
        self.kind, self.name, self.bits, self.signed = kind, name, bits, signed
        self.members = members or []  # (name, type, array count or 0, bit-field width or 0)
        self.aligned16 = False

    def wide(self):
        """Whether hlcc refuses to pass it through "...": a record aligned beyond 8 bytes
        (aligned(16), or holding a long double on Linux), which hlcc reports as not yet lowered."""
        if self.kind == "float":
            return LINUX and self.name == "long double"
        return self.aligned16 or any(member.wide() for _, member, _, _ in self.members)


class Program:
    def __init__(self, rng):
        self.rng = rng
        self.records = []
        self.lines = []

    def scalar(self, floats=True, pointers=True):
        rng = self.rng
        pick = rng.random()
        if floats and pick < 0.3:
            return Type("float", rng.choice(FLOATS))
        if pointers and pick < 0.38:
            return Type("pointer", "const char *")
        name, bits, signed = rng.choice(INTEGERS)
        if signed is None:
            signed = not LINUX
        return Type("int", name, bits, signed)

    def record(self):
        """Declares a struct or union and returns it."""
        rng = self.rng
        number = len(self.records)
        name = f"r{number}"
        shape = rng.random()
        members = []
        if shape < 0.25:
            element = rng.choice(FLOATS)
            for index in range(rng.randint(1, 5)):
                members.append((f"m{index}", Type("float", element), 0, 0))
        elif shape < 0.4:
            for index in range(rng.randint(1, 5)):
                if rng.random() < 0.7:
                    ty, bits = rng.choice([("unsigned int", 32), ("int", 32), ("unsigned long long", 64), ("unsigned char", 8)])
                    width = rng.randint(1, bits)
                    members.append((f"m{index}", Type("int", ty, width, ty in ("int",)), 0, width))
                else:
                    members.append((f"m{index}", self.scalar(pointers=False), 0, 0))
        else:
            for index in range(rng.randint(1, 5)):
                pick = rng.random()
                if pick < 0.15 and self.records:
                    members.append((f"m{index}", rng.choice(self.records), 0, 0))
                elif pick < 0.3:
                    members.append((f"m{index}", self.scalar(pointers=False), rng.randint(1, 4), 0))
                else:
                    members.append((f"m{index}", self.scalar(), 0, 0))
        union = shape >= 0.4 and rng.random() < 0.15
        word = "union" if union else "struct"
        attribute = rng.choice(["", "", "", "", " __attribute__((packed))", " __attribute__((aligned(16)))"])
        member_aligned = not attribute and rng.random() < 0.1
        parts = []
        for member, ty, count, width in members:
            if width:
                parts.append(f"{ty.name} {member} : {width};")
            elif count:
                parts.append(f"{ty.name} {member}[{count}];")
            elif member_aligned and member == "m0":
                parts.append(f"{ty.name} {member} __attribute__((aligned(16)));")
            else:
                parts.append(f"{ty.name} {member};")
        self.lines.append(f"typedef {word}{attribute} {name}_s {{ " + " ".join(parts) + f" }} {name};")
        made = Type(word, name, members=members)
        made.aligned16 = "aligned(16)" in attribute or (member_aligned and not members[0][3] and not members[0][2])
        self.records.append(made)
        return made

    def value(self, ty, bits=None):
        """A constant expression of type ty."""
        rng = self.rng
        if ty.kind == "float":
            number = rng.choice([0.0, 1.5, -2.25, 67.0, 1e10, -3.0e-5, rng.uniform(-1000, 1000)])
            return number.hex() + {"float": "f", "double": "", "long double": "L"}[ty.name]
        if ty.kind == "pointer":
            return rng.choice(["\"kumasi\"", "\"tamale\"", "\"sunyani\""])
        if ty.kind == "int":
            width = bits or ty.bits
            if width == 1:
                return str(rng.randint(0, 1))
            if ty.signed:
                return str(rng.randint(-(1 << (width - 1)), (1 << (width - 1)) - 1)) + ("LL" if width > 32 else "")
            return str(rng.randint(0, (1 << width) - 1)) + ("ULL" if width > 32 else "U")
        parts = []
        for member, mty, count, width in ty.members:
            if count:
                parts.append("{ " + ", ".join(self.value(mty) for _ in range(count)) + " }")
            elif width:
                parts.append(self.value(mty, width))
            else:
                parts.append(self.value(mty))
            if ty.kind == "union":
                break
        return f"({ty.name}){{ " + ", ".join(parts) + " }"

    def show(self, expression, ty, label, out):
        """Statements that print the value of expression, member by member."""
        if ty.kind == "float":
            if ty.name == "long double":
                out.append(f"printf(\"{label} %La\\n\", (long double)({expression}));")
            else:
                out.append(f"printf(\"{label} %a\\n\", (double)({expression}));")
        elif ty.kind == "pointer":
            out.append(f"printf(\"{label} %s\\n\", {expression});")
        elif ty.kind == "int":
            out.append(f"printf(\"{label} %llx\\n\", (unsigned long long)({expression}));")
        else:
            for member, mty, count, width in ty.members:
                if count:
                    for index in range(count):
                        self.show(f"{expression}.{member}[{index}]", mty, f"{label}.{member}[{index}]", out)
                else:
                    self.show(f"{expression}.{member}", mty, f"{label}.{member}", out)
                if ty.kind == "union":
                    break

    def any_type(self, variadic):
        rng = self.rng
        if rng.random() < 0.45:
            record = self.record() if rng.random() < 0.3 or not self.records else rng.choice(self.records)
            if not (variadic and record.wide()):
                return record
        ty = self.scalar()
        if variadic:
            if ty.kind == "float" and ty.name == "float":
                ty = Type("float", "double")
            if ty.kind == "int" and ty.bits < 32:
                ty = Type("int", "int", 32, True)
        return ty

    def text(self):
        rng = self.rng
        header, callee, caller = [], [], []
        functions = []
        for number in range(rng.randint(2, 5)):
            variadic = rng.random() < 0.3
            fixed = [self.any_type(False) for _ in range(rng.randint(0 if not variadic else 1, 10))]
            extra = [self.any_type(True) for _ in range(rng.randint(1, 6))] if variadic else []
            result = None
            if rng.random() < 0.85:
                result = self.any_type(False)
            functions.append((f"f{number}", fixed, extra, result))
        header += ["#include <stdarg.h>", "#include <stdio.h>"] + self.lines
        for name, fixed, extra, result in functions:
            parameters = ", ".join(f"{ty.name} a{index}" for index, ty in enumerate(fixed)) or "void"
            if extra:
                parameters += ", ..."
            returned = result.name if result else "void"
            header.append(f"{returned} {name}({parameters});")
            body = [f"{returned} {name}({parameters}) {{", f"printf(\"{name}\\n\");"]
            for index, ty in enumerate(fixed):
                self.show(f"a{index}", ty, f"a{index}", body)
            if extra:
                body.append("va_list ap;")
                body.append(f"va_start(ap, a{len(fixed) - 1});")
                for index, ty in enumerate(extra):
                    body.append(f"{{ {ty.name} v = va_arg(ap, {ty.name});")
                    self.show("v", ty, f"v{index}", body)
                    body.append("}")
                body.append("va_end(ap);")
            if result:
                body.append(f"return {self.value(result)};")
            body.append("}")
            callee += body
        caller.append("int main(void) {")
        for name, fixed, extra, result in functions:
            arguments = ", ".join(self.value(ty) for ty in fixed + extra)
            if result:
                caller.append(f"{{ {result.name} r = {name}({arguments});")
                self.show("r", result, f"{name} returned", caller)
                caller.append("}")
            else:
                caller.append(f"{name}({arguments});")
        caller += ["return 0;", "}"]
        return "\n".join(header) + "\n", "\n".join(callee) + "\n", "\n".join(caller) + "\n"


def run(command, cwd):
    """Runs a command; one that takes more than two minutes fails as if it had exited with -1."""
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, -1, b"", b"timed out after 120 seconds")


def main():
    arguments = sys.argv[1:]
    if not arguments:
        sys.exit(__doc__)
    hlcc = str(pathlib.Path(arguments.pop(0)).resolve())
    count, seed = 40, 67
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
    pairings = 0
    with tempfile.TemporaryDirectory() as scratch:
        directory = pathlib.Path(scratch)
        for number in range(count):
            header, callee, caller = Program(rng).text()
            (directory / "calls.h").write_text(header)
            (directory / "callee.c").write_text("#include \"calls.h\"\n" + callee)
            (directory / "caller.c").write_text("#include \"calls.h\"\n" + caller)

            def compiled(compiler, level, source):
                command = ["cc", *flags, "-O0"] if compiler == "cc" else [hlcc, "cc", *flags, level]
                output = f"{source}-{compiler}{level}.o"
                built = run([*command, "-c", f"{source}.c", "-o", output], scratch)
                if built.returncode != 0:
                    keep(number, seed, f"{compiler} {level} cannot compile {source}.c:\n{built.stderr.decode()[:2000]}")
                return output

            def keep(number, seed, detail):
                KEPT.mkdir(parents=True, exist_ok=True)
                for name in ("calls.h", "callee.c", "caller.c"):
                    shutil.copy(directory / name, KEPT / name)
                sys.exit(f"FAIL c calls: program {number} (seed {seed}), kept in {KEPT}\n{detail}")

            reference = None
            for level in ("", "-O0", "-O2"):
                mine = ("cc", "") if level == "" else ("hlcc", level)
                if level == "":
                    combinations = [(("cc", ""), ("cc", ""))]
                else:
                    combinations = [(mine, mine), (mine, ("cc", "")), (("cc", ""), mine)]
                for (main_compiler, main_level), (function_compiler, function_level) in combinations:
                    caller_object = compiled(main_compiler, main_level, "caller")
                    callee_object = compiled(function_compiler, function_level, "callee")
                    linked = run(["cc", caller_object, callee_object, "-o", "program"], scratch)
                    if linked.returncode != 0:
                        keep(number, seed, f"linking failed:\n{linked.stderr.decode()[:2000]}")
                    ran = run(["./program"], scratch)
                    pairings += 1
                    if reference is None:
                        if ran.returncode != 0:
                            keep(number, seed, "the system compiler's program fails")
                        reference = ran.stdout
                        continue
                    if ran.returncode != 0 or ran.stdout != reference:
                        wanted, have = reference.decode().splitlines(), ran.stdout.decode().splitlines()
                        first = next((i for i in range(min(len(wanted), len(have))) if wanted[i] != have[i]), min(len(wanted), len(have)))
                        keep(number, seed, f"main by {main_compiler} {main_level or '-O0'}, functions by {function_compiler} "
                             f"{function_level or '-O0'}: status {ran.returncode}, first difference at output line {first}: "
                             f"expected {wanted[first:first + 1]}, got {have[first:first + 1]}")
    print(f"PASS c calls ({count} programs, seed {seed}, {pairings - count} pairings with hlcc at -O0 and -O2 "
          "against the system compiler)")


if __name__ == "__main__":
    main()
