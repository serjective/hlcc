#!/usr/bin/env python3
"""Run the C23 fixtures through both backends and compare with the host C compiler."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

CASES = pathlib.Path(__file__).resolve().parents[1] / "tests/c/c23"
HLCC = [str(pathlib.Path(sys.argv[1]).resolve()), "cc"]
SELF_CHECKS = {"headers.c", "initialization.c", "return_types.c"}


def run(args, directory, *, reject=None):
    proc = subprocess.run(args, cwd=directory, capture_output=True, timeout=45)
    if reject is None:
        if proc.returncode == 0:
            return proc.stdout
    elif proc.returncode == 1 and reject.encode() in proc.stderr:
        return
    raise SystemExit(f"{args} exited {proc.returncode}\n{proc.stderr.decode(errors='replace')}")


def check_abi(directory, backend, level, source):
    for host_main in (True, False):
        host = ["cc", "-std=c23", level]
        other = [*HLCC, "-std=c23", level, "--backend=" + backend]
        caller = host if host_main else other
        caller.append("-DDRIVER")
        run([*host, "-c", str(source), "-o", "host.o"], directory)
        run([*other, "-c", str(source), "-o", "ours.o"], directory)
        run(["cc", "ours.o", "host.o", "-o", "abi"], directory)
        run(["./abi"], directory)
        run([*other, "--target=aarch64-linux-gnu", "-ffreestanding", "-c",
             str(source), "-o", "linux.o"], directory)
        header = (directory / "linux.o").read_bytes()[:20]
        if header[:6] != b"\x7fELF\x02\x01" or header[16:] != b"\x01\0\xb7\0":
            raise SystemExit(f"expected an AArch64 ELF object for {source} {other}")


def check_shifts(directory, backend, level):
    # Check the actual reports. Invalid shifts have no defined C result.
    source = str(CASES / "sanitize/shifts.c")
    run([*HLCC, "-std=c23", "--backend=" + backend, level, "-fsanitize=shift",
         "-c", source, "-o", "shifts.o"], directory)
    run(["cc", "shifts.o", "-o", "shifts"], directory)
    output = run(["./shifts"], directory)
    expected = b"""\
'_BitInt(9)' 1 by 'int' 8
'unsigned _BitInt(9)' 67 by 'int' 9
'unsigned _BitInt(9)' 67 by 'long' 65536
'unsigned _BitInt(9)' 3 by '_BitInt(7)' -1
'unsigned _BitInt(9)' 5 by 'unsigned __int128' 1:3
'_BitInt(9)' 1 by 'int' 8
'int' 1 by 'int' 31
'unsigned _BitInt(65)' 1:0 by 'int' 65
'_BitInt(100)' 17179869184:0 by 'int' 1
'unsigned _BitInt(65)' 0:67 by 'unsigned _BitInt(100)' 1:3
"""
    if output != expected:
        raise SystemExit(f"wrong shift reports for {backend} {level}\n{output!r}")


def check_integer_limits(directory):
    for width in range(2, 129):
        maximum = (1 << (width - 1)) - 1
        literal = f"{maximum}LL" if width <= 64 else f"{maximum}wb"
        source = f"""typedef _BitInt({width}) I;
typedef unsigned _BitInt({width}) U;
constexpr I hi = (I){literal};
constexpr I lo = (I)(-{literal} - 1);
constexpr I one = (I)1;
constexpr I neg = (I)-1;
static_assert(lo + one == -hi);
static_assert(hi - one >= 0);
static_assert(lo * one == lo);
static_assert(hi * neg == -hi);
static_assert(lo / one == lo && lo % one == 0);
static_assert(one << {width - 2} > 0);
static_assert(((U)0 - (U)1) + (U)1 == 0);
static_assert(0 && (hi + one) ? 0 : 1);
"""
        invalid = [
            "hi + one", "lo - one", "lo * neg", "lo / neg", "lo % neg", "-lo",
            f"one << {width - 1}", "neg << 1", f"one >> {width}",
        ]
        for index, expr in enumerate(invalid):
            source += f"constexpr I invalid{index} = {expr};\n"
        (directory / "limits.c").write_text(source)
        proc = subprocess.run([*HLCC, "-std=c23", "--check", "limits.c"],
                              cwd=directory, capture_output=True, text=True, timeout=45)
        if (proc.returncode != 1 or proc.stderr.count("error[") != len(invalid)
                or any(f"'invalid{i}' is not a constant" not in proc.stderr for i in range(len(invalid)))):
            raise SystemExit(f"wrong constant-expression diagnostics for _BitInt({width})\n{proc.stderr}")


def check_attributes(directory):
    """Check actual diagnostics, their notes, and the option that controls each."""
    path = directory / "messages.c"
    samples = [
        ('[[nodiscard("inspect " "result")]] int f(void); int f(void); void g(void){ f(); }',
         "unused-result", "inspect result", 1),
        ('struct [[nodiscard("check status")]] R { int n; }; struct R (*p)(void); void f(void){ (*p)(); }',
         "unused-result", "check status", 1),
        ('enum [[nodiscard("use enum")]] E { a }; enum E get(void); void f(void){ get(); }',
         "unused-result", "use enum", 1),
        ('[[nodiscard("loop")]] int g(void); void f(void){ for(g();g();g()) { g(),g(); } }',
         "unused-result", "loop", 4),
        ('enum E { a [[deprecated("use b")]], b }; int f(void){return a;}',
         "deprecated-declarations", "use b", 1),
        ('typedef int Old [[deprecated("use int")]]; Old n;',
         "deprecated-declarations", "use int", 1),
        ('struct [[deprecated("use T")]] S {int n;}; struct S s;',
         "deprecated-declarations", "use T", 1),
        ('struct S { union { int n [[deprecated("use m")]]; int m; }; }; int f(struct S *p){return p->n;}',
         "deprecated-declarations", "use m", 1),
        ('struct S { [[deprecated("replace n")]] int n; }; struct S s = {.n = 1}; int k = __builtin_offsetof(struct S, n);',
         "deprecated-declarations", "replace n", 2),
        (r'[[deprecated("use {} " "instead\n")]] int old; int f(void){return old;}',
         "deprecated-declarations", r"use {} instead\x0a", 1),
        ('[[_Noreturn]] void f(void){return;}', "invalid-noreturn", None, 1),
        ('[[noreturn]] void f(void); void f(void){}', "invalid-noreturn", None, 1),
    ]
    for source, warning, detail, count in samples:
        path.write_text(source + "\n")
        args = [*HLCC, "-std=c23", "--check", "-Werror", path.name]
        result = subprocess.run(args, cwd=directory, capture_output=True, text=True, timeout=45)
        if (result.returncode != 1 or result.stderr.count("error[") != count
                or result.stderr.count(f"[-Werror={warning}]") != count
                or (detail and result.stderr.count(f"note: {detail}\n") != count)):
            raise SystemExit(f"wrong diagnostics for {source}\n{result.stderr}")
        quiet = subprocess.run([*args, "-Wno-" + warning], cwd=directory,
                               capture_output=True, text=True, timeout=45)
        if quiet.returncode or quiet.stderr:
            raise SystemExit(f"diagnostics survived -Wno-{warning} for {source}\n{quiet.stderr}")
    path.write_text("""\
#if __has_c_attribute(_Noreturn) != 202311L || __has_c_attribute(__deprecated__) != 202311L
#error attribute spellings
#endif
[[deprecated]] int old;
[[deprecated]] int legacy(void) { return old; }
[[nodiscard]] int read_value(void);
[[noreturn]] void stop(void);
[[noreturn]] void halt(int k) { switch(k) { case 0: stop(); default: for (;;) {} } }
int f(void) { int old = 67; (void)read_value(); return old; }
""")
    for src in (path, CASES / "attribute_types.c", CASES / "headers.c", CASES / "checked.c"):
        run([*HLCC, "-std=c23", "-Wall", "-Wextra", "-Werror", "--check", str(src)], directory)
    return len(samples)


def check(directory):
    (directory / "k.bin").write_bytes(bytes([0, 255, 67]))
    (directory / "empty.bin").write_bytes(b"")
    check_integer_limits(directory)
    attributes = check_attributes(directory)
    cases = sorted(CASES.glob("*.c"))
    for path in cases:
        src = path.name
        shutil.copyfile(path, directory / src)
        expected = b""
        if src not in SELF_CHECKS:
            run(["cc", "-std=c23", "-O0", src, "-o", "reference"], directory)
            expected = run(["./reference"], directory)
        for backend in ("llvm", "osu"):
            for level in ("-O0", "-O2"):
                args = [*HLCC, "-std=c23", "--backend=" + backend, level, src, "-o", "program"]
                run(args, directory)
                output = run(["./program"], directory)
                if output != expected:
                    raise SystemExit(f"{src} {backend} {level} differs from the reference\n{output!r}\n{expected!r}")
    abi_cases = sorted((CASES / "abi").glob("*.c"))
    for backend in ("llvm", "osu"):
        for level in ("-O0", "-O2"):
            for source in abi_cases:
                check_abi(directory, backend, level, source)
            check_shifts(directory, backend, level)
    run([*HLCC, "-std=gnu23", "-MD", "-MF", "embed.d", "-c", "embed.c"], directory)
    run([*HLCC, "-std=c23", "-ffreestanding", "--check", "headers.c"], directory)
    rule = (directory / "embed.d").read_text()
    if "k.bin" not in rule or "empty.bin" not in rule or "absent.bin" in rule:
        raise SystemExit(f"incorrect resource dependencies {rule}")
    (directory / "large.bin").write_bytes(bytes(1048577))
    (directory / "limited.c").write_text(
        '#define large missing\n#if !__has_include(<large.bin>) || !__has_embed(<large.bin>)\n'
        '#error wrong resource\n#endif\nunsigned char data[] = {\n#embed <large.bin> limit(1)\n};\n'
        'static_assert(sizeof data == 1);\n'
    )
    run([*HLCC, "-std=c23", "-I.", "--check", "limited.c"], directory)
    bad = [
        ('#include <float.h>\nconstexpr double d = FLT_SNAN;', "changes value on conversion"),
        ('#include <float.h>\nconstexpr float f = -DBL_SNAN;', "changes value on conversion"),
        ('#include <float.h>\nconstexpr double d[] = { LDBL_SNAN };', "changes value on conversion"),
        ('constexpr float f = 0x1.000001p0;', "changes value on conversion"),
        ('constexpr int i = (int)__builtin_nan("");', "'i' is not a constant"),
        ('constexpr long long n = (long long)0x1p63;', "'n' is not a constant"),
        ('constexpr unsigned long long n = (unsigned long long)-1.0;', "'n' is not a constant"),
        ('constexpr unsigned long long n = (unsigned long long)0x1p64;', "'n' is not a constant"),
        ('float f = __builtin_nansf(67);', "NaN payload must be a string"),
        ('float f = __builtin_nansf("0x400000");', "NaN payload does not fit"),
        ('static_assert(0,"broken " "assumption");', "note: broken assumption"),
        ("void f(void); [[noreturn]] void f(void);", "first declaration"),
        ("struct S { [[nodiscard]] int x; };", "only maybe_unused and deprecated"),
        ("int (*p)(void) [[deprecated]];", "invalid attribute on this declarator suffix"),
        ("void f(int i){ switch(i){case 0: while(i) { [[fallthrough]]; } default: break;} }", "cannot leave"),
        ('#embed "large.bin"', "exceeds 1 MiB"),
        ("union U { int x, y; }; constexpr union U u = {.y=67}; static_assert(u.x==67);", "constant expression"),
        ("constexpr long n = 9223372036854775807L + 1;", "not a constant"),
        ("constexpr _BitInt(9) n = (_BitInt(9))255 + (_BitInt(9))1;", "not a constant"),
        ("enum E { A = 18446744073709551615ULL, B };", "maximum value"),
        ("enum E { A = -1, B = 18446744073709551615ULL };", "represent all enumeration"),
        ("int n = nullptr;", "cannot be converted"),
        ("constexpr int x = 1; int f(void) { return ++x; }", "const"),
        ("constexpr unsigned char n = 256;", "changes value"),
        ("_BitInt(129) value;", "_BitInt width"),
        ("unsigned _BitInt(129) value;", "_BitInt width"),
        ("auto a = 0x80000000000000000000000000000000wb;", "_BitInt width"),
        ("auto a = 0x100000000000000000000000000000000uwb;", "invalid integer constant"),
        ("auto a = 18446744073709551616ULL;", "invalid integer constant"),
        ("constexpr _BitInt(65) n = (_BitInt(65))0x1p64;", "not a constant"),
        ("constexpr unsigned _BitInt(67) n = (unsigned __int128)1 << 67;", "changes value"),
        ("struct A { unsigned _BitInt(67) n:68; };", "bit-field needs an integer type"),
        ("constexpr struct A { _BitInt(128) n:67; } a = { (__int128)1 << 66 };", "does not fit the bit-field"),
        ("struct A { unsigned _BitInt(9) a:10; };", "bit-field needs an integer type"),
        ("enum A : unsigned char { K = 255, NEXT };", "does not fit"),
        ("enum B : int; enum B : unsigned { K };", "conflicting underlying types"),
        ("struct C { int x; }; struct C { unsigned x; };", "conflicting definitions"),
        ("#embed \"absent.bin\"", "absent.bin"),
        ("#embed \"k.bin\" limit(-1)", "nonnegative"),
        ("#define F(...) __VA_OPT__(##x)", "either end"),
        ("[[nodiscard]] int f(void); void g(void){ f(); }", "unused-result"),
        ("[[deprecated]] int k; int f(void){ return k; }", "deprecated-declarations"),
    ]
    wide = ("typedef __int128 I; typedef unsigned __int128 U;\n"
            "constexpr I hi = (I)(((U)1 << 127) - 1); constexpr I lo = -hi - 1;\n")
    for expr in ("hi + 1", "lo - 1", "-lo", "lo / -1", "lo % -1", "lo * -1", "hi * 3",
                 "hi / 0", "(I)1 << 127", "(I)-1 << 1", "(I)1 >> 128", "(I)1 << ((U)1 << 100)",
                 "(I)0x1p127", "(I)-0x1.0000000000001p127"):
        bad.append((wide + f"constexpr I invalid = {expr};", "'invalid' is not a constant"))
    for expr in ("(U)1 << 128", "(U)1 >> -1", "(U)0x1p128", "(U)-1.0"):
        bad.append((wide + f"constexpr U invalid = {expr};", "'invalid' is not a constant"))
    for decl in ("U n = lo", "I n = ~(U)0", "unsigned long n = (U)1 << 64",
                 "long n = hi", "double n = hi", "float n = ((U)1 << 100) | 1"):
        bad.append((wide + f"constexpr {decl};", "changes value on conversion"))
    bad.append((wide + "void f(void) { int a[((U)1 << 100) + 67]; }", "array is too large"))
    bad.append((wide + "constexpr struct F { U x:8; } f = { ((U)1 << 100) + 67 };",
                "does not fit the bit-field"))
    bad.append((wide + "void f(U x) { switch (x) { case (U)1 << 100: case (U)2 << 99: break; } }",
                "two cases of this switch have the same value"))
    bad.append((wide + "void f(I x) { switch (x) { case lo ... 0: case -1: break; } }",
                "two cases of this switch have the same value"))
    bad.append((wide + "void f(I x) { switch (x) { case hi ... lo: break; } }",
                "case range must not be empty"))
    header = "#include <stdckdint.h>\nenum E { A };\n"
    excluded = ("char", "bool", "unsigned _BitInt(7)", "enum E", "float")
    for ty in excluded:
        bad.append((header + f"bool f({ty} x) {{ int r; return ckd_add(&r, x, 1); }}", "stdckdint operands"))
        bad.append((header + f"bool f({ty} x) {{ int r; return ckd_sub(&r, 1, x); }}", "stdckdint operands"))
    for ty in (*excluded, "const int", "_Atomic(int)", "void"):
        bad.append((header + f"bool f({ty} *p) {{ return ckd_mul(p, 1, 2); }}", "stdckdint result"))
    bad.append((header + "bool f(int r) { return ckd_add(r, 1, 2); }", "stdckdint result"))
    for source, expected in bad:
        (directory / "invalid.c").write_text(source + "\n")
        run([*HLCC, "-std=c23", "-Werror", "--check", "invalid.c"], directory, reject=expected)
    run([*HLCC, "-std=c17", "--check", "embed.c"], directory, reject="unsupported directive")
    print(f"PASS {len(cases)} C23 programs on LLVM and Osu at O0/O2, "
          f"{len(cases) - len(SELF_CHECKS)} host comparisons, {8 * len(abi_cases)} mixed-object runs, "
          f"{8 * len(abi_cases)} Linux ABI objects, 4 shift sanitizer runs, "
          f"{attributes} attribute warning and suppression checks, freestanding headers, dependencies, "
          f"127 signed widths and {len(bad) + 1} other rejections")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="hlcc-c23-") as name:
        check(pathlib.Path(name))
