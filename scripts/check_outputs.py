#!/usr/bin/env python3
"""Process/artifact assertions used by the Yugo build graph."""
import argparse
from pathlib import Path
import platform
import re
import subprocess
from toolchain import ROOT

def invoke(command, expected=0):
    result = subprocess.run(list(map(str, command)), capture_output=True, timeout=120)
    if result.returncode != expected:
        raise RuntimeError(f"{command}: exit {result.returncode}, expected {expected}\n"
                           + result.stdout.decode(errors="replace") + result.stderr.decode(errors="replace"))
    return result.stdout

def no_llvm(binary):
    if platform.system() == "Darwin":
        linked = invoke(["otool", "-L", binary])
    else:
        linked = invoke(["ldd", binary])
    if b"LLVM" in linked:
        raise RuntimeError("unexpected LLVM dependency: " + str(binary))

def build_options(binary, scratch):
    """The options that makefiles and configure scripts pass."""
    def run(*arguments, expected=0):
        result = subprocess.run([str(binary), "cc", *arguments], capture_output=True, timeout=120, cwd=scratch)
        if result.returncode != expected:
            raise RuntimeError(f"cc {arguments}: exit {result.returncode}\n{result.stderr.decode()}")
        return result
    scratch = Path(scratch)
    (scratch / "kofi.h").write_text("#define KOFI 7\nint ama(int);\n")
    (scratch / "first.h").write_text("#define FROM_FIRST 60\n")
    (scratch / "aflao.c").write_text('#include <stdio.h>\n#include "kofi.h"\n__attribute__((visibility("hidden"))) int secret(void) { return KOFI; }\n'
                                     "int ama(int x) { return x + FROM_FIRST; }\nchar probe = (char)200;\n"
                                     'int main(void) { printf("%d %d\\n", ama(secret()), probe < 0); return 0; }\n')
    run("-include", "first.h", "-MMD", "-MP", "-c", "aflao.c", "-o", "out.o")
    if (scratch / "out.d").read_text() != "out.o: aflao.c \\\n  first.h \\\n  kofi.h\nfirst.h:\nkofi.h:\n":
        raise RuntimeError(f"-MMD -MP wrote {(scratch / 'out.d').read_text()!r}")
    run("-include", "first.h", "-MD", "-MF", "all.d", "-MT", "x y", "-MQ", "a$b c", "-c", "aflao.c")
    everything = (scratch / "all.d").read_text()
    if not everything.startswith("x y a$$b\\ c: aflao.c \\\n  first.h \\\n") or "/usr/include/stdio.h" not in everything or "<hlcc>" in everything:
        raise RuntimeError(f"-MD -MF wrote {everything[:200]!r}")
    listed = run("-include", "first.h", "-MM", "aflao.c")
    if listed.stdout.decode() != "aflao.o: aflao.c \\\n  first.h \\\n  kofi.h\n" or (scratch / "aflao.d").exists():
        raise RuntimeError(f"-MM printed {listed.stdout!r}")
    run("-include", "first.h", "-Wp,-MMD,wp.d", "-c", "aflao.c")
    if not (scratch / "wp.d").read_text().startswith("aflao.o: aflao.c"):
        raise RuntimeError("-Wp,-MMD,file wrote no rule")
    (scratch / "messages.c").write_text("#warning from_preprocessor\nint f(void) { int spare; return 67; }\n")
    if b"from_preprocessor" not in run("-E", "messages.c").stderr:
        raise RuntimeError("missing preprocessor warning")
    messages = run("-Wp,-w", "-Wall", "-Werror", "--check", "messages.c", expected=1).stderr
    if b"from_preprocessor" in messages or b"-Werror=unused-variable" not in messages:
        raise RuntimeError(f"-Wp,-w changed the wrong diagnostics: {messages!r}")
    (scratch / "error.c").write_text("#error stop_here\n")
    if b"stop_here" not in run("-Wp,-w", "-E", "error.c", expected=1).stderr:
        raise RuntimeError("-Wp,-w hid a preprocessor error")
    for wrong, text in ((["-MF", "x.d", "-c", "aflao.c"], b"need one of -M"), (["-include", "absent.h", "-c", "aflao.c"], b"cannot read the -include file: 'absent.h'"),
                        (["-fno-pic", "-c", "aflao.c"], b"always position independent"), (["-c", "aflao.cpp"], b"only C and assembly sources"),
                        (["-x", "c++", "aflao.c"], b"only the languages"), (["-fplugin=x", "-c", "aflao.c"], b"unknown option: '-fplugin=x'"),
                        (["-Wa,-x", "-c", "aflao.c"], b"unknown option: '-Wa,-x'"),
                        (["-include", "first.h", "--target=arm64-apple-macos", "-fuse-ld=lld", "aflao.c"], b"-fuse-ld=lld is only supported for Linux targets")):
        result = subprocess.run([str(binary), "cc", *wrong], capture_output=True, timeout=120, cwd=scratch)
        if result.returncode not in (1, 2) or text not in result.stderr:
            raise RuntimeError(f"cc {wrong}: exit {result.returncode}, stderr {result.stderr!r}")
    run("-include", "first.h", "-fPIC", "-pipe", "-O2", "-fno-strict-aliasing", "-fwrapv", "-fno-common", "-pthread", "-fomit-frame-pointer",
        "-fno-asynchronous-unwind-tables", "-ffunction-sections", "-fdata-sections", "aflao.c", "-o", "aflao")
    if invoke([scratch / "aflao"]) != b"67 1\n":
        raise RuntimeError("the program built with the code options prints something else")
    run("-include", "first.h", "-funsigned-char", "aflao.c", "-o", "aflao")
    if invoke([scratch / "aflao"]) != b"67 0\n":
        raise RuntimeError("-funsigned-char: char is still signed")
    symbols = invoke(["nm", "-m", scratch / "out.o"]).decode()
    if "private external _secret" not in symbols or " external _ama" not in symbols or "private external _ama" in symbols:
        raise RuntimeError(f"visibility attribute: {symbols}")
    run("-include", "first.h", "-fvisibility=hidden", "-c", "aflao.c", "-o", "hidden.o")
    if "private external _ama" not in invoke(["nm", "-m", scratch / "hidden.o"]).decode():
        raise RuntimeError("-fvisibility=hidden: ama is not hidden")
    run("-include", "first.h", "-fstack-protector-all", "-S", "aflao.c", "-o", "guard.s")
    run("-include", "first.h", "-S", "aflao.c", "-o", "plain.s")
    if "___stack_chk_guard" not in (scratch / "guard.s").read_text() or "___stack_chk_guard" in (scratch / "plain.s").read_text():
        raise RuntimeError("-fstack-protector-all: the guard is not where it should be")
    (scratch / "greet.c").write_text('#include <stdio.h>\nvoid greet(void) { printf("akwaaba\\n"); }\n')
    run("-O2", "-S", "greet.c", "-o", "greet.s")
    run("-O2", "-fno-builtin", "-S", "greet.c", "-o", "greet-plain.s")
    if "_puts" not in (scratch / "greet.s").read_text() or "_printf" not in (scratch / "greet-plain.s").read_text():
        raise RuntimeError("-fno-builtin: the call of printf is not kept as written")
    macros = scratch / "macros.c"
    macros.write_text("__STDC_HOSTED__ __PIC__ _REENTRANT __CHAR_UNSIGNED__\n")
    if run("-E", "macros.c").stdout != b"1 2 _REENTRANT __CHAR_UNSIGNED__\n" or run("-E", "-ffreestanding", "-pthread", "-funsigned-char", "-fpic", "macros.c").stdout != b"0 1 1 1\n":
        raise RuntimeError("the macros that follow the options are wrong")
    if run("-fsyntax-only", "-include", "first.h", "aflao.c").stderr or run("--version").stdout[:5] != b"hlcc " or run("-dumpmachine").stdout != b"arm64-apple-darwin\n":
        raise RuntimeError("-fsyntax-only, --version or -dumpmachine")
    (scratch / "libsrc.c").write_text("int ama(int x) { return x + 60; }\n")
    (scratch / "user.c").write_text("int ama(int);\nint main(void) { return ama(7); }\n")
    run("-shared", "-fPIC", "libsrc.c", "-o", "libama.dylib", "-Wl,-install_name,@rpath/libama.dylib")
    run("user.c", "-L.", "-lama", "-Wl,-rpath,@executable_path", "-o", "user")
    if subprocess.run([str(scratch / "user")], capture_output=True, timeout=120).returncode != 67:
        raise RuntimeError("the program linked against the shared library does not return 67")
    run("-c", "libsrc.c", "-o", "libsrc.lo")
    run("user.c", "libsrc.lo", "-o", "user2")
    run("-c", "-pthread", "-shared", "-L.", "user.c", "-o", "user.o")
    (scratch / "alignment.c").write_text("""#include <stdalign.h>
#include <stdalign.h>
#if __STDC_VERSION__ < 202311L
#if !__alignas_is_defined || !__alignof_is_defined || !defined(alignas) || !defined(alignof)
#error missing alignment macros
#endif
#elif defined(alignas) || defined(alignof) || defined(__alignas_is_defined) || defined(__alignof_is_defined)
#error unexpected alignment macros
#endif
#if !__has_builtin(__builtin_parity) || !__has_builtin(__builtin_parityl) || !__has_builtin(__builtin_parityll)
#error missing parity builtins
#endif
struct aligned { alignas(16) int value; };
_Static_assert(alignof(struct aligned) == 16, "alignment");
""")
    for standard in ("c11", "c17", "c23"):
        run("-std=" + standard, "-ffreestanding", "-c", "alignment.c")
    (scratch / "lanes.c").write_text("""#include <arm_neon.h>
#if !__ARM_NEON || !__ARM_NEON__
#error missing NEON macros
#endif
int main(void) {
    int32x4_t lanes = vdupq_n_s32(67);
    return lanes[1] != 67;
}
""")
    for backend in ("llvm", "osu"):
        run("--backend=" + backend, "-mfpu=neon", "-mcpu=cortex-a53", "lanes.c", "-o", "lanes")
        invoke([scratch / "lanes"])
    run("-mfpu=neon", "--check", "lanes.c")
    run("-mcpu=cortex-a53", "--check", "lanes.c")
    (scratch / "crc.s").write_text(".text\n    crc32w w0, w0, w1\n")
    (scratch / "crc.c").write_text('__asm__("crc32w w0, w0, w1");\n')
    for source in ("crc.s", "crc.c"):
        run("-mcpu=cortex-a53", "-c", source)
        run("-mcpu=cortex-a53", "-mcpu=generic", "-c", source, expected=1)
    (scratch / "reg.h").write_text("#ifdef __ASSEMBLER__\n#define RESULT w0\n#define VALUE 60\n#endif\n")
    (scratch / "esi.S").write_text('#include "reg.h"\n// It\'s a comment with an apostrophe.\n#define ENTRY(name) .globl name %% .p2align 2 %% name:\n'
                                   "    .text\nENTRY(_esi)\n    add RESULT, RESULT, #VALUE\n    ret\n")
    (scratch / "kwame.s").write_text(".text\n.globl _kwame\n.p2align 2\n_kwame:\n"
                                     "    adr x1, .Lvalue\n    ldr w0, [x1]\n    cbnz w0, done\n"
                                     "    mov w0, #1\ndone:\n    ret\n.Lvalue:\n    .long 7\n")
    (scratch / "labels.S").write_text("#define NEXT here\n.text\nstart:\n    tbz x0, #1, NEXT\n    b.ne NEXT\nNEXT:\n    ret\n")
    run("-Wa,-march=armv8-a", "-c", "labels.S")
    (scratch / "warn.s").write_text('.warning "assembly warning"\n')
    if b"assembly warning" not in run("-c", "warn.s").stderr:
        raise RuntimeError("the assembler warning was lost")
    run("-Wa,--fatal-warnings", "-c", "warn.s", expected=1)
    (scratch / "bad.s").write_text(".text\n    b.ne missing\n")
    run("-c", "bad.s", expected=1)
    (scratch / "calls.c").write_text('int esi(int); int kwame(void); int yaa(void);\n__asm__(".text\\n.globl _yaa\\n.p2align 2\\n_yaa:\\n mov w0, #100\\n ret");\n'
                                     "int main(void) { return esi(kwame()) + yaa() - 100; }\n")
    for level in ("-O0", "-O2"):
        run(level, "calls.c", "esi.S", "kwame.s", "-o", "calls")
        if subprocess.run([str(scratch / "calls")], capture_output=True, timeout=120).returncode != 67:
            raise RuntimeError(f"assembly inputs at {level}: the program does not return 67")
    if run("-E", "esi.S").stdout != b".text\n.globl _esi %% .p2align 2 %% _esi:\nadd w0, w0, #60\nret\n":
        raise RuntimeError("cc -E on an assembly input")
    run("-c", "esi.S", "-MMD")
    if (scratch / "esi.d").read_text() != "esi.o: esi.S \\\n  reg.h\n":
        raise RuntimeError("the dependencies of an assembly input")
    (scratch / "only.c").write_text("typedef int nothing;\n")
    run("-c", "only.c")
    for hosted in sorted((ROOT / "tests/c/hosted").glob("*.c")):
        invoke(["cc", "-std=gnu17", "-Wall", "-Wextra", "-Werror", "-O2", hosted, "-o", scratch / "hosted-cc"])
        expected = invoke([scratch / "hosted-cc", "one"])
        for level in ("-O0", "-O2"):
            run(level, "-std=gnu17", "-Wall", "-Wextra", "-Werror", "-pthread", str(hosted), "-o", "hosted")
            if invoke([scratch / "hosted", "one"]) != expected or not expected:
                raise RuntimeError(f"{hosted.name} at {level}: the program prints something else than the system compiler's")
    (scratch / "frame.c").write_text("void *frame(void) { return __builtin_frame_address(0); }\nvoid *back(void) { return __builtin_return_address(0); }\n"
                                     "int main(void) { char here; void *f = frame(); return (f != 0 && back() != 0 && (char *)f < &here + 4096 && (char *)f > &here - 4096) ? 67 : 1; }\n")
    for level in ("-O0", "-O2"):
        run(level, "frame.c", "-o", "frame")
        if subprocess.run([str(scratch / "frame")], capture_output=True, timeout=120).returncode != 67:
            raise RuntimeError(f"__builtin_frame_address at {level}")
    for name, text in (("near/depth.h", "#define NEAR 60\n#include_next <depth.h>\n"), ("far/depth.h", "#define FAR 7\n")):
        (scratch / name).parent.mkdir(exist_ok=True)
        (scratch / name).write_text(text)
    (scratch / "next.c").write_text('#include <depth.h>\n#include <limits.h>\n#include <float.h>\n'
                                    "int main(void) { return NEAR + FAR + (CHAR_BIT == 8 && PATH_MAX > 0 && DBL_MANT_DIG == 53 && LLONG_MAX > INT_MAX ? 0 : 1); }\n")
    run("-Inear", "-Ifar", "next.c", "-o", "next")
    if subprocess.run([str(scratch / "next")], capture_output=True, timeout=120).returncode != 67:
        raise RuntimeError("#include_next or the compiler's <limits.h> and <float.h>")
    (scratch / "plain.c").write_text("int tally(int n) { return n + 60; }\n")
    run("--target=aarch64-linux-gnu", "-c", "plain.c", "-o", "plain-linux.o")
    if (scratch / "plain-linux.o").read_bytes()[:4] != b"\x7fELF" or run("--target=aarch64-linux-gnu", "-dumpmachine").stdout != b"aarch64-unknown-linux-gnu\n":
        raise RuntimeError("--target=aarch64-linux-gnu: no ELF object, or the wrong machine name")
    refused = subprocess.run([str(binary), "cc", "--target=aarch64-linux-gnu", "plain.c", "-o", "plain-linux"], capture_output=True, timeout=120, cwd=scratch)
    if refused.returncode != 1 or b"linking for Linux needs the --sysroot" not in refused.stderr:
        raise RuntimeError(f"linking for Linux without a sysroot: exit {refused.returncode} {refused.stderr!r}")
    (scratch / "fall.c").write_text("enum fruit { MANGO, PAPAYA };\nint f(enum fruit x, int n) {\n    switch (x) { case MANGO: return 1; }\n    switch (n) {\n    case 1: n++;\n"
                                    "    case 2: n++; /* falls through */\n    case 3: n++;\n    }\n    return n ?: 4;\n}\n")
    report = run("-c", "-Wall", "-Wextra", "-pedantic", "fall.c").stderr.decode()
    wanted = ("fall.c:3:5: warning[H0400]: enumeration constant 'PAPAYA' has no case in this switch [-Wswitch]\n"
              "fall.c:6:5: warning[H0400]: control falls through to this case from the one before [-Wimplicit-fallthrough]\n"
              "fall.c:9:14: warning[H0400]: a conditional expression without its middle operand is a GNU extension [-Wpedantic]\n")
    if report != wanted:
        raise RuntimeError(f"switch, fallthrough and pedantic warnings:\n{report}")
    if b"[-Werror=pedantic]" not in run("-c", "-pedantic-errors", "fall.c", expected=1).stderr:
        raise RuntimeError("-pedantic-errors does not make the warning an error")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind",choices=("cli","artifacts","frontend"))
    parser.add_argument("paths",nargs="+")
    args=parser.parse_args()
    if args.kind=="cli":
        binary=Path(args.paths[0])
        version=invoke([binary,"--version"])
        assert version == "hlcc 0.1.0-dev — Humanity's Last Compiler Collection\n".encode("utf-8"), version
        assert invoke([binary,"--self-check"]).strip()==b"67"
        invoke([binary,"cc"],2)
        def cc(arguments, text):
            result = subprocess.run([str(binary), "cc", *arguments], capture_output=True, timeout=120)
            if result.returncode != 2 or text not in result.stderr or result.stdout:
                raise RuntimeError(f"cc {arguments}: exit {result.returncode}, stderr {result.stderr!r}")
        cc([], b"H0302: no input file")
        cc(["--dump-ast", "-std=c23", "-Iinclude", "-DKOFI=67", "accra.c"], b"H0300: --dump-ast is not implemented yet")
        cc(["-E", "-S", "accra.c"], b"H0302: option conflicts with an earlier action option: '-S'")
        cc(["-fplugin=aboakyer", "accra.c"], b"H0302: unknown option: '-fplugin=aboakyer'")
        cc(["-O9", "accra.c"], b"H0302: unknown optimization level: '-O9'")
        cc(["-std=c++17", "accra.c"], b"H0302: unknown or unsupported language standard: '-std=c++17'")
        cc(["-c", "-S", "accra.c"], b"H0302: option conflicts with an earlier action option: '-S'")
        cc(["accra.c", "-o"], b"H0302: the last option needs a value")
        cc(["-c", "accra.c", "-lm"], b"H0302: a linker input is given but nothing is linked: '-lm'")
        cc(["-fuse-ld=gold", "accra.c"], b"H0302: the linkers hlcc can use are -fuse-ld=hld and -fuse-ld=lld: '-fuse-ld=gold'")
        import tempfile
        with tempfile.TemporaryDirectory() as scratch:
            good = Path(scratch) / "kumasi.c"
            good.write_text("int ama = 67; // age\n#define TWICE(x) ((x) <<\\\n 1)\n")
            result = subprocess.run([str(binary), "cc", "--dump-tokens", str(good)], capture_output=True, timeout=120)
            wanted = ("1:1 identifier int\n1:5 identifier ama\n1:9 punctuator =\n1:11 number 67\n1:13 punctuator ;\n"
                      "2:1 punctuator #\n2:2 identifier define\n2:9 identifier TWICE\n2:14 punctuator (\n2:15 identifier x\n"
                      "2:16 punctuator )\n2:18 punctuator (\n2:19 punctuator (\n2:20 identifier x\n2:21 punctuator )\n"
                      "2:23 punctuator <<\n3:2 number 1\n3:3 punctuator )\n4:1 eof\n")
            if result.returncode != 0 or result.stdout.decode() != wanted or result.stderr:
                raise RuntimeError(f"dump-tokens: exit {result.returncode}\n{result.stdout.decode()}\n{result.stderr.decode()}")
            bad = Path(scratch) / "tamale.c"
            bad.write_text("char *s = \"open;\nint x; /* never closed")
            result = subprocess.run([str(binary), "cc", "--dump-tokens", str(bad)], capture_output=True, timeout=120)
            errors = result.stderr.decode()
            if (result.returncode != 1 or "tamale.c:1:11: error[H0400]: missing terminating quote" not in errors
                    or "tamale.c:2:8: error[H0400]: unterminated comment" not in errors):
                raise RuntimeError(f"dump-tokens errors: exit {result.returncode}\n{errors}")
            valid = Path(scratch) / "tema.c"
            valid.write_text("struct node { int value; struct node *next; };\n"
                             "int sum(struct node *at) { int total = 0; while (at != 0) { total += at->value; at = at->next; } return total; }\n")
            result = subprocess.run([str(binary), "cc", "--check", str(valid)], capture_output=True, timeout=120)
            if result.returncode != 0 or result.stdout or result.stderr:
                raise RuntimeError(f"check: exit {result.returncode}\n{result.stderr.decode()}")
            unit = Path(scratch) / "kumasi.c"
            unit.write_text("int v[] = { 1, 2, 3 };\nint *p = &v[1];\nint pick(int i) { switch (i) { case 0: return v[0]; default: return *p; } }\n")
            result = subprocess.run([str(binary), "cc", "--emit-mir", str(unit)], capture_output=True, timeout=120)
            listing = result.stdout.decode()
            if (result.returncode != 0 or result.stderr or "global v size 12 align 4 = 010000000200000003000000" not in listing
                    or "relocate +0 -> v + 4" not in listing or "function pick fn(i32) -> i32 {" not in listing):
                raise RuntimeError(f"emit-mir: exit {result.returncode}\n{listing}{result.stderr.decode()}")
            target = Path(scratch) / "kumasi.mir"
            result = subprocess.run([str(binary), "cc", "--emit-mir", "-o", str(target), str(unit)], capture_output=True, timeout=120)
            if result.returncode != 0 or result.stdout or target.read_text() != listing:
                raise RuntimeError(f"emit-mir -o: exit {result.returncode}")
            result = subprocess.run([str(binary), "cc", "--emit-mir", str(unit), str(valid)], capture_output=True, timeout=120)
            if result.returncode != 2 or b"exactly one input" not in result.stderr:
                raise RuntimeError(f"emit-mir with two inputs: exit {result.returncode}")
            for flags, wanted in ((["-S"], b".globl"), (["-E"], b"int"), (["--emit-mir"], b"function"), (["-c", "--target=aarch64-linux-gnu"], b"\x7fELF")):
                result = subprocess.run([str(binary), "cc", *flags, "-o", "-", str(unit)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or wanted not in result.stdout[:4096] or (Path(scratch) / "-").exists():
                    raise RuntimeError(f"{flags} -o -: exit {result.returncode}\n{result.stderr.decode()}")
            result = subprocess.run([str(binary), "cc", "-o", "-", str(unit)], capture_output=True, timeout=120, cwd=scratch)
            if result.returncode != 2 or b"cannot be written to standard output" not in result.stderr or (Path(scratch) / "-").exists():
                raise RuntimeError(f"linking to -o -: exit {result.returncode}\n{result.stderr.decode()}")
            floating = Path(scratch) / "izmir.c"
            floating.write_text("typedef double four __attribute__((vector_size(32)));\nint late(void) { return 0; }\n")
            result = subprocess.run([str(binary), "cc", "--emit-mir", str(floating)], capture_output=True, timeout=120)
            if result.returncode != 1 or result.stdout or b"error[H0300]" not in result.stderr:
                raise RuntimeError(f"emit-mir unsupported: exit {result.returncode}\n{result.stderr.decode()}")
            (Path(scratch) / "present.h").write_text("#define PRESENT 67\n")
            asking = Path(scratch) / "tamale_probe.c"
            asking.write_text("#if 0\n#elif __has_include(\"absent.h\")\nwrong\n#elif __has_include(\"present.h\") && !__has_include(<no/such.h>)\n"
                              "#include \"present.h\"\n#endif\n#if defined(__has_include) && __has_include(\"present.h\")\nint found = PRESENT;\n#endif\n")
            result = subprocess.run([str(binary), "cc", "-E", str(asking)], capture_output=True, timeout=120)
            if result.returncode != 0 or result.stdout.decode().split() != ["int", "found", "=", "67;"] or result.stderr:
                raise RuntimeError(f"__has_include: exit {result.returncode}\n{result.stdout.decode()}{result.stderr.decode()}")
            checking = Path(scratch) / "tamale.c"
            checking.write_text(
                "#include <stdio.h>\n#include <stdlib.h>\n"
                "struct location { const char *file; unsigned line, column; };\n"
                "struct type { unsigned short kind, info; char name[]; };\n"
                "struct pair { struct location at; struct type *left, *right; };\n"
                "void __ubsan_handle_shift_out_of_bounds(struct pair *d, void *l, void *r) { printf(\"shift %ld by %ld at %u:%u %s %s\\n\", (long)l, (long)r, d->at.line, d->at.column, d->left->name, d->right->name); }\n"
                "void __ubsan_handle_divrem_overflow(struct pair *d, void *l, void *r) { printf(\"divide %ld by %ld at %u:%u %s\\n\", (long)l, (long)r, d->at.line, d->at.column, d->left->name); }\n"
                "void __ubsan_handle_out_of_bounds(struct pair *d, void *i) { printf(\"index %ld at %u:%u %s %s\\n\", (long)i, d->at.line, d->at.column, d->left->name, d->right->name); }\n"
                "void __ubsan_handle_builtin_unreachable(struct location *d) { printf(\"unreachable at %u:%u\\n\", d->line, d->column); exit(0); }\n"
                "int table[4];\n"
                "int main(int argc, char **argv) {\n"
                "  int n = argc + 39; long z = argc - 1; short i = (short)(argc + 4);\n"
                "  volatile int s = 1 << n;\n  volatile long q = 7 / z;\n  volatile int t = table[i];\n"
                "  if (argc) __builtin_unreachable();\n  return 0;\n}\n")
            result = subprocess.run([str(binary), "cc", "-c", "-O2", "-fsanitize=shift,integer-divide-by-zero,bounds,unreachable",
                                     "-o", str(Path(scratch) / "tamale.o"), str(checking)], capture_output=True, timeout=120)
            if result.returncode != 0:
                raise RuntimeError(f"checks: exit {result.returncode}\n{result.stderr.decode()}")
            subprocess.run(["cc", "-o", str(Path(scratch) / "tamale"), str(Path(scratch) / "tamale.o")], check=True, capture_output=True, timeout=120)
            ran = subprocess.run([str(Path(scratch) / "tamale")], capture_output=True, timeout=60).stdout.decode()
            wanted = "shift 1 by 40 at 13:22 'int' 'int'\ndivide 7 by 0 at 14:23 'long'\nindex 5 at 15:25 'int [4]' 'short'\nunreachable at 16:13\n"
            if ran != wanted:
                raise RuntimeError(f"checks ran:\n{ran}wanted:\n{wanted}")
            result = subprocess.run([str(binary), "cc", "-fsanitize=shift", "-o", str(Path(scratch) / "tamale"), str(checking)], capture_output=True, timeout=120)
            if result.returncode != 2 or b"__ubsan_handle_" not in result.stderr:
                raise RuntimeError(f"checks when linking: exit {result.returncode}\n{result.stderr.decode()}")
            (Path(scratch) / "tema" / "kernel").mkdir(parents=True, exist_ok=True)
            named = Path(scratch) / "tema" / "kernel" / "nima.c"
            named.write_text("const char *where = __FILE__;\n")
            result = subprocess.run([str(binary), "cc", "-E", f"-fmacro-prefix-map={Path(scratch) / 'tema'}/=", str(named)], capture_output=True, timeout=120)
            if result.returncode != 0 or b'"kernel/nima.c"' not in result.stdout:
                raise RuntimeError(f"-fmacro-prefix-map: exit {result.returncode}\n{result.stdout.decode()}{result.stderr.decode()}")
            result = subprocess.run([str(binary), "cc", "-E", "-fmacro-prefix-map=/no-new-part", str(named)], capture_output=True, timeout=120)
            if result.returncode != 2 or b"takes OLD=NEW" not in result.stderr:
                raise RuntimeError(f"-fmacro-prefix-map without NEW: exit {result.returncode}\n{result.stderr.decode()}")
            noisy = Path(scratch) / "sivas.c"
            noisy.write_text("#include <stdio.h>\nstatic int idle(void) { return 1; }\nint main(void) { int spare; unsigned n = 3; return -1 < n; }\n")
            def warnings(flags, code, wanted, unwanted=()):
                result = subprocess.run([str(binary), "cc", "--check", *flags, str(noisy)], capture_output=True, timeout=120)
                errors = result.stderr.decode()
                if result.returncode != code or result.stdout or any(text not in errors for text in wanted) or any(text in errors for text in unwanted):
                    raise RuntimeError(f"warnings {flags}: exit {result.returncode}\n{errors}")
            warnings([], 0, [], ["warning", "error"])
            warnings(["-Wall"], 0, ["sivas.c:3:22: warning[H0400]: variable 'spare' is never used [-Wunused-variable]", "[-Wunused-function]"], ["sign-compare"])
            warnings(["-Wall", "-Wextra", "-Wno-unused-function"], 0, ["[-Wsign-compare]", "[-Wunused-variable]"], ["unused-function"])
            warnings(["-Wall", "-Werror=unused-variable"], 1, ["error[H0400]: variable 'spare' is never used [-Werror=unused-variable]", "warning[H0400]: function 'idle'"])
            warnings(["-Wextra", "-Werror", "-Wno-error=sign-compare"], 0, ["warning[H0400]: a signed and an unsigned"], ["error"])
            warnings(["-Wall", "-Wextra", "-Werror", "-w"], 0, [], ["warning", "error"])
            warnings(["-Wstack-usage=67"], 0, ["warning[H0302]: hlcc has no warning for this option: '-Wstack-usage=67'"])
            warnings(["-Wstack-usage=67", "-Werror"], 2, ["error[H0302]: hlcc has no warning for this option"])
            warnings(["-Wno-stack-usage", "-O3"], 0, [], ["warning", "error"])
            noisy.write_text("#include <stdio.h>\n#include <stdlib.h>\nint pick(int x) { if (x) return 1; abort(); }\nint lost(int x) { if (x) return 1; }\n"
                             "int main(void) { long big = 5; printf(\"%d %s\\n\", big, \"ok\"); fprintf(stderr, \"%ld\\n\", big); return pick(1) + lost(1); }\n")
            warnings(["-Wall"], 0, ["sivas.c:5:50: warning[H0400]: the format takes an int here, and this argument is of another type [-Wformat]"], ["sivas.c:5:7", "pick"])
            result = subprocess.run([str(binary), "cc", "-Wall", "-Werror=return-type", "-c", "-o", str(Path(scratch) / "sivas.o"), str(noisy)], capture_output=True, timeout=120)
            if result.returncode != 1 or b"error[H0400]: the end of function 'lost' can be reached without a value being returned [-Werror=return-type]" not in result.stderr or b"'pick'" in result.stderr:
                raise RuntimeError(f"return-type: exit {result.returncode}\n{result.stderr.decode()}")
            complaining = Path(scratch) / "accra.c"
            complaining.write_text("void kofi(void) __attribute__((error(\"kofi must not be called\")));\nvoid yaw(void) __attribute__((warning(\"yaw is old\")));\n"
                                   "static inline void ama(int n) { if (n == 67) kofi(); }\nint esi(int n) {\n  if (sizeof(n) != 4) kofi();\n  ama(n);\n  yaw();\n  return n;\n}\n")
            def complaints(flags, code, wanted, unwanted=()):
                result = subprocess.run([str(binary), "cc", "-c", "-g", *flags, "-o", str(Path(scratch) / "accra.o"), str(complaining)], capture_output=True, timeout=120)
                errors = result.stderr.decode()
                if result.returncode != code or any(text not in errors for text in wanted) or any(text in errors for text in unwanted):
                    raise RuntimeError(f"error attribute {flags}: exit {result.returncode}\n{errors}")
            complaints(["-O2"], 1, ["In function 'esi':\n", "accra.c:3:50: error: call to 'kofi' declared with attribute error: kofi must not be called\n",
                                    "accra.c:7:6: warning: call to 'yaw' declared with attribute warning: yaw is old [-Wattribute-warning]\n"], ["accra.c:5"])
            complaining.write_text(complaining.read_text().replace("if (n == 67) kofi();", "if (sizeof(n) == 67) kofi();"))
            complaints(["-O2"], 0, ["warning: call to 'yaw'"], ["kofi"])
            complaints(["-O0", "-Werror"], 1, ["error: call to 'yaw' declared with attribute warning: yaw is old [-Werror=attribute-warning]"], ["kofi"])
            complaints(["-O0", "-Wno-attribute-warning"], 0, [], ["yaw", "kofi"])
            invalid = Path(scratch) / "bursa.c"
            invalid.write_text("int f(int *p) {\n  return p + missing;\n}\nint g(void) { return f(1, 2); }\n")
            result = subprocess.run([str(binary), "cc", "--check", str(invalid)], capture_output=True, timeout=120)
            errors = result.stderr.decode()
            if (result.returncode != 1 or "bursa.c:2:14: error[H0400]: 'missing' is not declared" not in errors
                    or "bursa.c:4:23: error[H0400]: wrong number of arguments in a call" not in errors):
                raise RuntimeError(f"check errors: exit {result.returncode}\n{errors}")
            result = subprocess.run([str(binary), "cc", "--dump-tokens", str(Path(scratch) / "absent.c")], capture_output=True, timeout=120)
            if result.returncode != 1 or b"H0002: cannot read input file" not in result.stderr:
                raise RuntimeError(f"dump-tokens missing file: exit {result.returncode}")
            if platform.system() == "Darwin" and platform.machine() == "arm64":
                first = Path(scratch) / "accra.c"
                first.write_text("int helper(int x);\nint main(void) { return helper(60); }\n")
                second = Path(scratch) / "tema.c"
                second.write_text("int printf(const char *, ...);\nint helper(int x) { printf(\"akwaaba %d\\n\", x + 7); return x + 7; }\n")
                result = subprocess.run([str(binary), "cc", "-c", "-O2", str(first), str(second)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or result.stdout or result.stderr:
                    raise RuntimeError(f"cc -c: exit {result.returncode}\n{result.stderr.decode()}")
                invoke(["cc", Path(scratch) / "accra.o", Path(scratch) / "tema.o", "-o", Path(scratch) / "linked"])
                result = subprocess.run([str(Path(scratch) / "linked")], capture_output=True, timeout=120)
                if result.returncode != 67 or result.stdout != b"akwaaba 67\n":
                    raise RuntimeError(f"cc -c program: exit {result.returncode} {result.stdout!r}")
                result = subprocess.run([str(binary), "cc", "-o", "whole", str(first), str(second)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or result.stdout or result.stderr:
                    raise RuntimeError(f"cc link: exit {result.returncode}\n{result.stderr.decode()}")
                result = subprocess.run([str(Path(scratch) / "whole")], capture_output=True, timeout=120)
                if result.returncode != 67 or result.stdout != b"akwaaba 67\n":
                    raise RuntimeError(f"linked program: exit {result.returncode} {result.stdout!r}")
                if list(Path(scratch).glob("*.hlcc-*")):
                    raise RuntimeError("temporary objects were left behind")
                result = subprocess.run([str(binary), "cc", "-o", "mixed", "accra.o", str(second), "-L.", "-lm"], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or result.stdout or result.stderr:
                    raise RuntimeError(f"cc link with an object: exit {result.returncode}\n{result.stderr.decode()}")
                result = subprocess.run([str(Path(scratch) / "mixed")], capture_output=True, timeout=120)
                if result.returncode != 67 or result.stdout != b"akwaaba 67\n":
                    raise RuntimeError(f"program linked from an object: exit {result.returncode} {result.stdout!r}")
                result = subprocess.run([str(binary), "cc", "-o", "objects", "accra.o", "tema.o"], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or subprocess.run([str(Path(scratch) / "objects")], capture_output=True, timeout=120).returncode != 67:
                    raise RuntimeError(f"cc link of objects alone: exit {result.returncode}\n{result.stderr.decode()}")
                result = subprocess.run([str(binary), "cc", "-S", "-o", "tema.s", str(second)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or b"_helper" not in (Path(scratch) / "tema.s").read_bytes():
                    raise RuntimeError(f"cc -S: exit {result.returncode}")
                traced = Path(scratch) / "bolga.c"
                traced.write_text("struct pair { int kofi; long ama; };\nint tally = 0;\nint add(struct pair *both, int extra) {\n    int sum = both->kofi + extra;\n    return sum;\n}\n"
                                  "typedef unsigned long count_t;\nenum fruit { MANGO, PAPAYA = 67 };\ncount_t many(count_t *start, enum fruit kind) {\n    count_t sum = *start;\n"
                                  "    for (int i = 0; i < 2; i++) { enum fruit sum = kind; if (sum == PAPAYA) return 1; }\n    return sum;\n}\n"
                                  "int main(void) {\n    struct pair both = { 60, 0 };\n    return add(&both, 7);\n}\n")
                for level in ("-O0", "-O2"):
                    result = subprocess.run([str(binary), "cc", "-g", level, "-c", "-o", "bolga.o", str(traced)], capture_output=True, timeout=120, cwd=scratch)
                    if result.returncode != 0 or result.stdout or result.stderr:
                        raise RuntimeError(f"cc -g -c {level}: exit {result.returncode}\n{result.stderr.decode()}")
                    described = invoke(["dwarfdump", "--debug-info", Path(scratch) / "bolga.o"]).decode()
                    lines = invoke(["dwarfdump", "--debug-line", Path(scratch) / "bolga.o"]).decode()
                    for wanted in ('DW_AT_producer\t("hlcc")', "DW_LANG_C99", 'bolga.c")', 'DW_AT_name\t("add")', 'DW_AT_name\t("main")'):
                        if wanted not in described:
                            raise RuntimeError(f"cc -g {level}: {wanted!r} is missing from the debug information")
                    if level == "-O0":
                        for wanted in ('DW_AT_name\t("sum")', 'DW_AT_name\t("extra")', 'DW_AT_name\t("pair")', 'DW_AT_name\t("kofi")', 'DW_AT_name\t("tally")', "DW_TAG_formal_parameter", "DW_TAG_structure_type"):
                            if wanted not in described:
                                raise RuntimeError(f"cc -g: {wanted!r} is missing from the debug information")
                        for wanted in ('DW_TAG_typedef', 'DW_AT_name\t("count_t")', "DW_TAG_enumeration_type", 'DW_AT_name\t("PAPAYA")', "DW_AT_const_value\t(67)", "DW_TAG_lexical_block", 'DW_AT_name\t("i")'):
                            if wanted not in described:
                                raise RuntimeError(f"cc -g: {wanted!r} is missing from the debug information")
                        rows = {int(line.split()[1]) for line in lines.splitlines() if line.startswith("0x") and "end_sequence" not in line}
                        if not {3, 4, 5, 9, 10, 11, 12, 14, 15, 16} <= rows or max(rows) > 17:
                            raise RuntimeError(f"cc -g: the line table names lines {sorted(rows)}")
                    if "error" in invoke(["dwarfdump", "--verify", Path(scratch) / "bolga.o"]).decode().lower().replace("no errors", ""):
                        raise RuntimeError(f"cc -g {level}: dwarfdump --verify found errors")
                result = subprocess.run([str(binary), "cc", "-c", "-o", "plain.o", str(traced)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or "DW_TAG_compile_unit" in invoke(["dwarfdump", "--debug-info", Path(scratch) / "plain.o"]).decode():
                    raise RuntimeError("an object compiled without -g has debug information")
                result = subprocess.run([str(binary), "cc", "-g", "-o", "bolga", str(traced)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 0 or result.stdout or result.stderr or not (Path(scratch) / "bolga.dSYM").is_dir():
                    raise RuntimeError(f"cc -g link: exit {result.returncode}\n{result.stderr.decode()}")
                if subprocess.run([str(Path(scratch) / "bolga")], capture_output=True, timeout=120).returncode != 67:
                    raise RuntimeError("the program built with -g does not return 67")
                if 'DW_AT_name\t("add")' not in invoke(["dwarfdump", "--debug-info", Path(scratch) / "bolga.dSYM"]).decode():
                    raise RuntimeError("the .dSYM of a -g link does not describe the program")
                build_options(binary, scratch)
                result = subprocess.run([str(binary), "cc", "-o", "half", str(first)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 1 or b"H0003: linking failed" not in result.stderr or (Path(scratch) / "half").exists():
                    raise RuntimeError(f"failed link: exit {result.returncode}\n{result.stderr.decode()}")
                result = subprocess.run([str(binary), "cc", "-c", "-o", "bursa.o", str(invalid)], capture_output=True, timeout=120, cwd=scratch)
                if result.returncode != 1 or (Path(scratch) / "bursa.o").exists() or list(Path(scratch).glob("*.hlcc-*")):
                    raise RuntimeError(f"cc -c on invalid input: exit {result.returncode}")
        invoke([binary],2)
    elif args.kind=="artifacts":
        short,obj,ir,asm=args.paths
        raw=Path(obj).read_bytes()
        assert raw[:4] == (b"\xcf\xfa\xed\xfe" if short=="macos" else b"\x7fELF")
        assert re.search(rb"define [^\n]*i32 @main\(\)",Path(ir).read_bytes())
        assert Path(asm).stat().st_size>0
    else:
        compiler=Path(args.paths[0])
        no_llvm(compiler)
        for manifest in ("yugo.toml","lib/hlcc_core/yugo.toml","lib/hlcc_llvm/yugo.toml","lib/cantonments/c/yugo.toml","lib/hld/yugo.toml",
                         "lib/osu/core/yugo.toml","lib/osu/arm64/yugo.toml","lib/osu/opt/yugo.toml","lib/osu/backend/yugo.toml"):
            invoke([compiler,"check","--manifest-path",ROOT/manifest,"--frozen",
                    "--overflow-checks=on","--borrow-check=on"])
    print("PASS",args.kind)

if __name__=="__main__":
    main()
