#!/usr/bin/env python3
"""Compiles corpus C code with hlcc and compares its behaviour with the system compiler's.

Everything is compiled by `hlcc cc` with the platform's own headers, at O0 and
O2, and compared with the same code built by the system compiler:

cJSON 1.7.18   linked with tests/c/corpus/cjson_drive.c (built by the system
               compiler); the program's output must be the same.
zlib 1.3.1     all 15 library files; zlib's own test/example.c and
               test/minigzip.c are linked against them. The example's report,
               and the bytes minigzip produces from the SQLite source, must be
               the same, and decompressing must restore the input. Both compilers
               get -DZ_HAVE_UNISTD_H, which zlib's configure script would set.
SQLite 3.47.2  the amalgamation and its shell, compiled and linked by hlcc
               alone; the output of tests/c/corpus/sqlite_queries.sql must be
               the same.

Lua 5.4.7      the interpreter (every source file but luac.c), compiled and
               linked by hlcc alone; the output of tests/c/corpus/lua_script.lua
               must be the same, and Lua's official test suite (lua-5.4.7-tests,
               run as `lua -e "_U=true" all.lua`) must finish with "final OK".
               With __GNUC__ defined Lua's virtual machine dispatches through
               labels as values.

bzip2 1.0.8    the library and the program, compiled file by file and linked
               by hlcc from the objects. The archive it makes of the SQLite
               source must equal the system compiler build's byte for byte,
               and it must restore the three sample archives bzip2 ships.
zstd 1.5.6     the library and the command-line program (40 files), compiled
               file by file and linked by hlcc. Archives made at levels 1, 3,
               9 and 19 must equal the system compiler build's, and each
               build must restore the other's. zstd's own tests/fuzzer.c,
               built by hlcc with -DZSTD_MULTITHREAD, must pass its unit
               tests and 40 rounds of fuzzing.
tinycc 0.9.27  the compiler as one translation unit (tcc.c with ONE_SOURCE),
               built by hlcc as a cross compiler for x86-64, i386 and 32-bit
               Arm. Each is run on tinycc's own tests (tests/tests2, tcctest.c,
               asmtest.S), its lib/libtcc1.c and hlcc's tests/c/run programs,
               and must write the same object file, or the same messages
               and exit status, as the tinycc the system compiler built.
               Standard headers are stand-ins that include tinycc's tcclib.h.
               (tinycc 0.9.27 has no native arm64 macOS target, so its
               output is compared and not run.)
Makefiles      bzip2's and Lua's own makefiles, unchanged, run in a copy of the
               source with hlcc as CC (`make CC="hlcc cc"` and
               `make macosx CC="hlcc cc -std=gnu99"`). bzip2's passes
               -Wall -Winline -O2 -g, builds a library with ar and runs its
               own tests; Lua's passes -O2 -Wall -Wextra and links readline.
               Both must finish, and the Lua they build must run the script.

With "--backend osu" the programs are compiled by Osu, hlcc's own backend,
at O0 and at O2 (its optimizer, then the same code generator); what
passes other options to the compiler (zstd's fuzzer at O2, the projects' own
makefiles) is left out and said to be.

Needs the corpus (scripts/corpus.py) and macOS on arm64. Usage: check_c_corpus.py HLCC [--backend osu]"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINUX = sys.platform.startswith("linux")
LIBS = ["-lm", "-lpthread", "-ldl"] if LINUX else []
LUA_SYSTEM = "-DLUA_USE_LINUX" if LINUX else "-DLUA_USE_MACOSX"
BACKEND = []
LEVELS = ("0", "2")

def run(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=900, **options)

def must(result, what):
    if result.returncode != 0:
        raise RuntimeError(f"{what}: exit {result.returncode}\n{result.stdout.decode()}{result.stderr.decode()}")
    if result.stderr:
        raise RuntimeError(f"{what}: unexpected diagnostics\n{result.stderr.decode()}")
    return result

def cjson(hlcc, scratch):
    source = ROOT / "build/corpus/cjson-1.7.18"
    driver = ROOT / "tests/c/corpus/cjson_drive.c"
    outputs = set()
    for level in LEVELS:
        must(run([hlcc, "cc", *BACKEND, "-c", f"-O{level}", "-o", scratch / "cjson.o", source / "cJSON.c"]), f"hlcc cJSON O{level}")
        must(run(["cc", f"-O{level}", "-I", source, driver, scratch / "cjson.o", "-o", scratch / "ours", "-lm"]), "link")
        must(run(["cc", f"-O{level}", "-w", "-I", source, driver, source / "cJSON.c", "-o", scratch / "theirs", "-lm"]), "cc")
        ours, theirs = must(run([scratch / "ours"]), "run hlcc build"), must(run([scratch / "theirs"]), "run cc build")
        if ours.stdout != theirs.stdout or not theirs.stdout:
            raise RuntimeError(f"cJSON at O{level}: output differs\n{ours.stdout.decode()}\n---\n{theirs.stdout.decode()}")
        outputs.add(ours.stdout)
        print(f"agree  cJSON 1.7.18 at O{level} ({len(ours.stdout)} bytes of output)")
    if len(outputs) != 1:
        raise RuntimeError("cJSON: outputs differ between optimization levels")

def zlib(hlcc, scratch):
    source = ROOT / "build/corpus/zlib-1.3.1"
    sample = ROOT / "build/corpus/sqlite-amalgamation-3.47.2/sqlite3.c"
    files = sorted(source.glob("*.c"))
    if len(files) != 15:
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    for level in LEVELS:
        libraries = {}
        for who in ("hlcc", "cc"):
            out = scratch / f"zlib-{who}-{level}"
            out.mkdir()
            for file in files:
                target = out / (file.stem + ".o")
                if who == "hlcc":
                    must(run([hlcc, "cc", *BACKEND, "-c", f"-O{level}", "-DZ_HAVE_UNISTD_H", "-I", source, "-o", target, file]), f"hlcc {file.name}")
                else:
                    must(run(["cc", "-c", f"-O{level}", "-w", "-DZ_HAVE_UNISTD_H", "-I", source, "-o", target, file]), f"cc {file.name}")
            for program in ("example", "minigzip"):
                must(run(["cc", f"-O{level}", "-w", "-I", source, source / "test" / f"{program}.c", *sorted(out.glob("*.o")), "-o", out / program]), f"link {program}")
            libraries[who] = out
        reports, packed = {}, {}
        for who, out in libraries.items():
            report = run([out / "example"], cwd=out)
            reports[who] = (report.returncode, report.stdout + report.stderr)
            with open(sample, "rb") as text:
                squeezed = subprocess.run([str(out / "minigzip")], stdin=text, capture_output=True, timeout=900)
            restored = subprocess.run([str(out / "minigzip"), "-d"], input=squeezed.stdout, capture_output=True, timeout=900)
            if squeezed.returncode != 0 or restored.returncode != 0 or restored.stdout != sample.read_bytes():
                raise RuntimeError(f"zlib O{level} ({who}): the round trip did not restore the input")
            packed[who] = squeezed.stdout
        if reports["hlcc"] != reports["cc"] or reports["cc"][0] != 0 or b"large_inflate(): OK" not in reports["cc"][1]:
            raise RuntimeError(f"zlib O{level}: example reports differ\n{reports['hlcc'][1].decode()}\n---\n{reports['cc'][1].decode()}")
        if packed["hlcc"] != packed["cc"]:
            raise RuntimeError(f"zlib O{level}: compressed output differs")
        print(f"agree  zlib 1.3.1 at O{level} (example report; {len(sample.read_bytes())} bytes compressed to {len(packed['cc'])} and restored)")

def sqlite(hlcc, scratch):
    source = ROOT / "build/corpus/sqlite-amalgamation-3.47.2"
    queries = (ROOT / "tests/c/corpus/sqlite_queries.sql").read_bytes()
    must(run(["cc", "-O0", "-w", source / "shell.c", source / "sqlite3.c", "-o", scratch / "sqlite-cc", *LIBS]), "cc SQLite")
    expected = subprocess.run([str(scratch / "sqlite-cc"), ":memory:"], input=queries, capture_output=True, timeout=900)
    if expected.returncode != 0 or expected.stderr or len(expected.stdout.splitlines()) < 20:
        raise RuntimeError(f"SQLite reference: exit {expected.returncode}\n{expected.stderr.decode()}")
    for level in LEVELS:
        must(run([hlcc, "cc", *BACKEND, f"-O{level}", "-o", scratch / f"sqlite-hlcc-{level}", source / "shell.c", source / "sqlite3.c", *LIBS]), f"hlcc SQLite O{level}")
        ours = subprocess.run([str(scratch / f"sqlite-hlcc-{level}"), ":memory:"], input=queries, capture_output=True, timeout=900)
        if ours.returncode != 0 or ours.stdout != expected.stdout or ours.stderr:
            raise RuntimeError(f"SQLite at O{level}: output differs\n{ours.stdout.decode()}{ours.stderr.decode()}\n---\n{expected.stdout.decode()}")
        print(f"agree  SQLite 3.47.2 at O{level} ({len(expected.stdout.splitlines())} lines from {len(queries.splitlines())} lines of SQL)")

def lua(hlcc, scratch):
    source = ROOT / "build/corpus/lua-5.4.7/src"
    files = sorted(file for file in source.glob("*.c") if file.name != "luac.c")
    if len(files) != 33:
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    script = ROOT / "tests/c/corpus/lua_script.lua"
    suite = ROOT / "build/corpus/lua-5.4.7-tests"
    must(run(["cc", "-O2", "-w", LUA_SYSTEM, *files, "-o", scratch / "lua-cc", "-lm", *LIBS]), "cc Lua")
    expected = run([scratch / "lua-cc", script])
    if expected.returncode != 0 or expected.stderr or len(expected.stdout.splitlines()) < 10:
        raise RuntimeError(f"Lua reference: exit {expected.returncode}\n{expected.stderr.decode()}")
    for level in LEVELS:
        must(run([hlcc, "cc", *BACKEND, f"-O{level}", LUA_SYSTEM, "-o", scratch / f"lua-hlcc-{level}", *files, *LIBS]), f"hlcc Lua O{level}")
        ours = run([scratch / f"lua-hlcc-{level}", script])
        if ours.returncode != 0 or ours.stdout != expected.stdout or ours.stderr:
            raise RuntimeError(f"Lua at O{level}: output differs\n{ours.stdout.decode()}{ours.stderr.decode()}\n---\n{expected.stdout.decode()}")
        print(f"agree  Lua 5.4.7 at O{level} ({len(expected.stdout.splitlines())} lines of output from {len(script.read_text().splitlines())} lines of Lua)")
        if not (suite / "all.lua").exists():
            raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
        result = run([scratch / f"lua-hlcc-{level}", "-e", "_U=true", "all.lua"], cwd=suite)
        report = result.stdout.decode(errors="replace")
        if result.returncode != 0 or "final OK !!!" not in report:
            raise RuntimeError(f"Lua test suite at O{level}: exit {result.returncode}\n{report[-2000:]}{result.stderr.decode(errors='replace')[-2000:]}")
        print(f"passed Lua 5.4.7 official test suite at O{level} ({len(list(suite.glob('*.lua')))} test files)")

def build(hlcc, who, level, files, flags, out, program):
    """Compiles each file to an object in `out` and links them into `program`."""
    out.mkdir()
    for file in files:
        target = out / (file.stem + ".o")
        if who == "hlcc":
            must(run([hlcc, "cc", *BACKEND, "-c", f"-O{level}", *flags, "-o", target, file]), f"hlcc {file.name} O{level}")
        else:
            must(run(["cc", "-c", f"-O{level}", "-w", *flags, "-o", target, file]), f"cc {file.name}")
    objects = sorted(out.glob("*.o"))
    if who == "hlcc":
        must(run([hlcc, "cc", *BACKEND, "-o", out / program, *objects, *LIBS]), f"hlcc link {program} O{level}")
    else:
        must(run(["cc", "-o", out / program, *objects, *LIBS]), f"cc link {program}")
    return out / program

def bzip2(hlcc, scratch):
    source = ROOT / "build/corpus/bzip2-1.0.8"
    sample = ROOT / "build/corpus/sqlite-amalgamation-3.47.2/sqlite3.c"
    names = ("blocksort", "huffman", "crctable", "randtable", "compress", "decompress", "bzlib", "bzip2")
    files = [source / f"{name}.c" for name in names]
    if not all(file.exists() for file in files):
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    for level in LEVELS:
        packed = {}
        for who in ("hlcc", "cc"):
            program = build(hlcc, who, level, files, ["-D_FILE_OFFSET_BITS=64"], scratch / f"bzip2-{who}-{level}", "bzip2")
            packed[who] = must(run([program, "-c", sample]), f"{who} bzip2").stdout
            if who == "hlcc":
                restored = subprocess.run([str(program), "-d", "-c"], input=packed[who], capture_output=True, timeout=900)
                if restored.returncode != 0 or restored.stdout != sample.read_bytes():
                    raise RuntimeError(f"bzip2 at O{level}: decompressing does not restore the input")
                for number in ("1", "2", "3"):
                    shipped = must(run([program, "-d", "-c", source / f"sample{number}.bz2"]), f"bzip2 sample{number}").stdout
                    if shipped != (source / f"sample{number}.ref").read_bytes():
                        raise RuntimeError(f"bzip2 at O{level}: sample{number}.bz2 is restored wrongly")
        if packed["hlcc"] != packed["cc"] or len(packed["cc"]) < 1000:
            raise RuntimeError(f"bzip2 at O{level}: compressed bytes differ")
        print(f"agree  bzip2 1.0.8 at O{level} ({len(sample.read_bytes())} bytes packed to {len(packed['cc'])}, 3 shipped samples restored)")

def zstd(hlcc, scratch):
    source = ROOT / "build/corpus/zstd-1.5.6"
    sample = ROOT / "build/corpus/sqlite-amalgamation-3.47.2/sqlite3.c"
    library = [file for part in ("common", "compress", "decompress", "dictBuilder") for file in sorted((source / "lib" / part).glob("*.c"))]
    programs = sorted((source / "programs").glob("*.c"))
    if len(library) != 29 or len(programs) != 11:
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    includes = ["-I", source / "lib", "-I", source / "lib/common", "-I", source / "lib/compress", "-I", source / "lib/dictBuilder",
                "-I", source / "programs"]
    original = sample.read_bytes()
    for level in LEVELS:
        tools = {who: build(hlcc, who, level, library + programs, includes, scratch / f"zstd-{who}-{level}", "zstd") for who in ("hlcc", "cc")}
        sizes = []
        for setting in ("-1", "-3", "-9", "-19"):
            if setting == "-19" and level == "0":
                continue
            packed = {who: must(run([tool, "-c", "-q", setting, sample]), f"{who} zstd {setting}").stdout for who, tool in tools.items()}
            if packed["hlcc"] != packed["cc"] or len(packed["cc"]) < 1000:
                raise RuntimeError(f"zstd {setting} at O{level}: compressed bytes differ")
            for who, tool in tools.items():
                restored = subprocess.run([str(tool), "-d", "-c", "-q"], input=packed["cc" if who == "hlcc" else "hlcc"], capture_output=True, timeout=900)
                if restored.returncode != 0 or restored.stdout != original:
                    raise RuntimeError(f"zstd {setting} at O{level}: the {who} build does not restore the input")
            sizes.append(len(packed["cc"]))
        print(f"agree  zstd 1.5.6 at O{level} ({len(original)} bytes packed to {', '.join(map(str, sizes))})")
    if BACKEND:
        print("left out with this backend: zstd's tests/fuzzer.c (built at O2)")
        return
    wanted = [source / "programs" / name for name in ("util.c", "timefn.c", "datagen.c")] + [source / "tests/fuzzer.c"]
    fuzzer = build(hlcc, "hlcc", "2", library + wanted, ["-DZSTD_MULTITHREAD", *includes], scratch / "zstd-fuzzer", "fuzzer")
    result = run([fuzzer, "-i40", "-s67"])
    report = result.stdout.decode(errors="replace") + result.stderr.decode(errors="replace")
    if result.returncode != 0 or "40 fuzzer tests completed" not in report:
        raise RuntimeError(f"zstd fuzzer: exit {result.returncode}\n{report[-3000:]}")
    print("passed zstd 1.5.6 tests/fuzzer.c at O2 (unit tests and 40 fuzzer tests, multithreaded)")

def tinycc(hlcc, scratch):
    source = ROOT / "build/corpus/tinycc-0.9.27"
    if not (source / "tcc.c").exists():
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    work = scratch / "tinycc"
    (work / "config").mkdir(parents=True)
    (work / "config/config.h").write_text('#define TCC_VERSION "0.9.27"\n#define CONFIG_TCCDIR "/nonexistent/tcc"\n')
    (work / "headers").mkdir()
    for name in ("stdio.h", "stdlib.h", "string.h"):
        (work / "headers" / name).write_text("#include <tcclib.h>\n")
    inputs = sorted((source / "tests/tests2").glob("*.c")) + [source / "tests/tcctest.c", source / "tests/asmtest.S", source / "lib/libtcc1.c"]
    inputs += sorted((ROOT / "tests/c/run").glob("*.c")) + sorted((ROOT / "tests/c/run/external").glob("*.c"))
    def compile_with(tool, file, out):
        result = run([tool, "-nostdinc", "-I", work / "headers", "-I", source, "-I", source / "include", "-c", "-o", out, file])
        return result.returncode, result.stdout, result.stderr, out.read_bytes() if result.returncode == 0 else b""
    for target in ("X86_64", "I386", "ARM"):
        flags = ["-DONE_SOURCE=1", f"-DTCC_TARGET_{target}", "-I", work / "config", "-I", source]
        reference = work / f"tcc-cc-{target}"
        must(run(["cc", "-w", "-O1", *flags, "-o", reference, source / "tcc.c", *LIBS]), f"cc tinycc {target}")
        expected = [compile_with(reference, file, work / "reference.o") for file in inputs]
        accepted = sum(1 for outcome in expected if outcome[0] == 0)
        if accepted < 80:
            raise RuntimeError(f"tinycc {target}: the reference compiled only {accepted} inputs")
        for level in LEVELS:
            ours = work / f"tcc-hlcc-{target}-{level}"
            built = run([hlcc, "cc", *BACKEND, f"-O{level}", *flags, "-o", ours, source / "tcc.c", *LIBS])
            if built.returncode != 0 or b"error" in built.stderr:
                raise RuntimeError(f"hlcc tinycc {target} O{level}: exit {built.returncode}\n{built.stderr.decode()}")
            for file, wanted in zip(inputs, expected):
                if compile_with(ours, file, work / "ours.o") != wanted:
                    raise RuntimeError(f"tinycc {target} at O{level}: {file.name} is compiled differently")
            print(f"agree  tinycc 0.9.27 for {target} at O{level} ({accepted} identical objects, {len(inputs) - accepted} identical rejections)")

def makefiles(hlcc, scratch):
    tree = scratch / "make-bzip2"
    shutil.copytree(ROOT / "build/corpus/bzip2-1.0.8", tree)
    built = run(["make", f"CC={hlcc} cc"], cwd=tree)
    report = built.stdout.decode(errors="replace") + built.stderr.decode(errors="replace")
    if built.returncode != 0 or "error[" in report or "it looks\nlike you're in business" not in report:
        raise RuntimeError(f"bzip2 makefile: exit {built.returncode}\n{report[-3000:]}")
    unknown = {line for line in report.splitlines() if "hlcc has no warning" in line}
    if unknown != {"warning[H0302]: hlcc has no warning for this option: '-Winline'"}:
        raise RuntimeError(f"bzip2 makefile: unexpected option messages {unknown}")
    if not (tree / "libbz2.a").exists() or not (tree / "bzip2recover").exists():
        raise RuntimeError("bzip2 makefile: the library or bzip2recover was not built")
    print("passed bzip2 1.0.8 own Makefile with CC=hlcc (library, programs and its 6 comparisons)")
    tree = scratch / "make-lua"
    shutil.copytree(ROOT / "build/corpus/lua-5.4.7", tree)
    built = run(["make", "linux" if LINUX else "macosx", f"CC={hlcc} cc -std=gnu99"], cwd=tree)
    report = built.stdout.decode(errors="replace") + built.stderr.decode(errors="replace")
    if built.returncode != 0 or "error[" in report or "hlcc has no warning" in report:
        raise RuntimeError(f"Lua makefile: exit {built.returncode}\n{report[-3000:]}")
    script = ROOT / "tests/c/corpus/lua_script.lua"
    ours = must(run([tree / "src/lua", script]), "run the makefile's lua")
    expected = must(run([scratch / "lua-cc", script]), "run the reference lua")
    if ours.stdout != expected.stdout or not ours.stdout:
        raise RuntimeError("Lua makefile: the interpreter it built prints something else")
    must(run([tree / "src/luac", "-o", scratch / "script.luac", script]), "luac built by the makefile")
    print("passed Lua 5.4.7 own makefile with CC=hlcc (lua and luac; the script's output agrees)")
    tree = scratch / "make-zlib"
    shutil.copytree(ROOT / "build/corpus/zlib-1.3.1", tree)
    settings = dict(os.environ, CC=f"{hlcc} cc", LDSHARED=f"{hlcc} cc -shared")
    configured = subprocess.run(["./configure"], cwd=tree, env=settings, capture_output=True, timeout=600)
    if configured.returncode != 0 or b"Building shared library libz.so.1.3.1 with" not in configured.stdout:
        raise RuntimeError(f"zlib configure: exit {configured.returncode}\n{configured.stdout.decode(errors='replace')[-2000:]}")
    built = run(["make", "test"], cwd=tree)
    report = built.stdout.decode(errors="replace") + built.stderr.decode(errors="replace")
    if built.returncode != 0 or "error[" in report or "*** zlib test OK ***" not in report or "*** zlib shared test OK ***" not in report:
        raise RuntimeError(f"zlib makefile: exit {built.returncode}\n{report[-3000:]}")
    if "/usr/bin/cc" in report or "\ncc " in report or "clang" in report:
        raise RuntimeError("zlib makefile: another compiler was used")
    print("passed zlib 1.3.1 own configure and Makefile with CC=hlcc (static and shared library; make test)")
    tree = scratch / "make-zstd"
    shutil.copytree(ROOT / "build/corpus/zstd-1.5.6", tree)
    built = run(["make", "-j4", f"CC={hlcc} cc", "V=1"], cwd=tree)
    report = built.stdout.decode(errors="replace") + built.stderr.decode(errors="replace")
    if built.returncode != 0 or "error[" in report:
        raise RuntimeError(f"zstd makefile: exit {built.returncode}\n{report[-3000:]}")
    unknown = {line.split("'")[1] for line in report.splitlines() if "hlcc has no warning" in line}
    if unknown != {"-Wcast-align", "-Wstrict-aliasing=1", "-Wswitch-enum", "-Wpointer-arith", "-Wformat=2", "-Winit-self", "-Wwrite-strings", "-Wredundant-decls", "-Wc++-compat"}:
        raise RuntimeError(f"zstd makefile: unexpected option messages {unknown}")
    sample = ROOT / "build/corpus/zstd-1.5.6/lib/compress/zstd_compress.c"
    must(run([tree / "zstd", "-q", "-19", "-o", scratch / "sample.zst", sample]), "compress with the makefile's zstd")
    back = must(run([tree / "zstd", "-q", "-d", "-c", scratch / "sample.zst"]), "decompress with the makefile's zstd")
    if back.stdout != sample.read_bytes():
        raise RuntimeError("zstd makefile: the program does not give back what it compressed")
    shared = tree / ("lib/libzstd.so.1.5.6" if LINUX else "lib/libzstd.1.5.6.dylib")
    exported = must(run(["nm", "-D", "--defined-only", shared] if LINUX else ["nm", "-gU", shared]), "list the dynamic library").stdout.decode().splitlines()
    if not 100 < len(exported) < 400 or not (tree / "lib/libzstd.a").exists():
        raise RuntimeError(f"zstd makefile: the dynamic library exports {len(exported)} symbols")
    if not list((tree / "lib/obj").glob("*/static/zstd_compress.d")):
        raise RuntimeError("zstd makefile: no dependency files were written")
    print(f"passed zstd 1.5.6 own Makefile with CC=hlcc (static and dynamic library exporting {len(exported)} symbols, and zstd)")

def quickjs(hlcc, scratch):
    # QuickJS embeds the compiler name in a quoted macro, so the command must be a single
    # word.
    launcher = scratch / "bin/hlcc-cc"
    launcher.parent.mkdir()
    launcher.symlink_to(hlcc)
    tree = scratch / "make-quickjs"
    shutil.copytree(ROOT / "build/corpus/quickjs-2025-09-13", tree)
    built = run(["make", "-j4", f"CC={launcher}", f"HOST_CC={launcher}", "test"], cwd=tree)
    report = built.stdout.decode(errors="replace") + built.stderr.decode(errors="replace")
    if built.returncode != 0 or "error[" in report or "./qjs tests/test_worker.js" not in report or "./qjs tests/test_std.js" not in report:
        raise RuntimeError(f"QuickJS makefile: exit {built.returncode}\n{report[-3000:]}")
    unknown = {line.split("'")[1] for line in report.splitlines() if "hlcc has no warning" in line and line.count("'") == 2}
    if unknown != (set() if LINUX else {"-Wwrite-strings", "-Wchar-subscripts"}):
        raise RuntimeError(f"QuickJS makefile: unexpected option messages {unknown}")
    script = 'console.log(1 + 2, [1, 2, 3].map(x => x * x).join(","), JSON.stringify({ kofi: 67 }), 2n ** 100n, "Akwaaba".replace(/a/g, "o"))'
    printed = must(run([tree / "qjs", "-e", script]), "run the makefile's qjs").stdout
    if printed != b'3 1,4,9 {"kofi":67} 1267650600228229401496703205376n Akwoobo\n':
        raise RuntimeError(f"QuickJS: qjs printed {printed!r}")
    print("passed QuickJS 2025-09-13 own Makefile with CC=hlcc-cc (qjsc, qjs, and make test: 8 test scripts)")

def main():
    global BACKEND, LEVELS
    hlcc = Path(sys.argv[1]).resolve()
    if sys.argv[2:] == ["--backend", "osu"]:
        BACKEND, LEVELS = ["--backend=osu"], ("0", "2")
    elif sys.argv[2:]:
        raise SystemExit(__doc__)
    if not (ROOT / "build/corpus/cjson-1.7.18/cJSON.c").exists():
        raise RuntimeError("corpus missing: run python3 -B scripts/corpus.py")
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        cjson(hlcc, scratch)
        zlib(hlcc, scratch)
        sqlite(hlcc, scratch)
        lua(hlcc, scratch)
        bzip2(hlcc, scratch)
        zstd(hlcc, scratch)
        tinycc(hlcc, scratch)
        if BACKEND:
            print("left out with this backend: bzip2's, Lua's and QuickJS's own makefiles (they pass -O2 and -g)")
        else:
            makefiles(hlcc, scratch)
            quickjs(hlcc, scratch)
    print("PASS c corpus" + (" with Osu at O0 and O2" if BACKEND else ""))

main()
