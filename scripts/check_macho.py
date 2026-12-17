#!/usr/bin/env python3
"""Check the Darwin linker on a native arm64 Mac. Usage: check_macho.py HLD HLCC"""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, status=0, error=b"", env=None):
    p = subprocess.run(args, capture_output=True, timeout=120, env=env)
    if p.returncode != status or error not in p.stderr:
        raise RuntimeError(f"{args}: exit {p.returncode}\n{p.stdout!r}\n{p.stderr!r}")
    return p.stdout


def check(path, expected):
    run("codesign", "--verify", "--strict", path)
    run("xcrun", "dyld_info", "-validate_only", path)
    if run(path, status=67) != expected:
        raise RuntimeError(f"{path} does not print {expected!r}")


def check_large_output(d, cc, darwin):
    asm, obj, exe = d / "large.s", d / "large.o", d / "large"
    asm.write_text(""".text
.globl _main
_main:
  adrp x8, _last@PAGE
  ldrb w0, [x8, _last@PAGEOFF]
  ret
.data
  .space 16777216, 23
_last: .byte 67
""")
    run(*cc, "-c", asm, "-o", obj)
    paths = [arg for i in range(40) for arg in ("-rpath", f"/{i}/" + "a/" * 220)]
    link = [*darwin, *paths, obj, "-lSystem"]
    run(*link, "--threads=1", "-o", exe)
    check(exe, b"")
    serial = exe.read_bytes()
    if len(serial) < 1 << 24 or struct.unpack_from("<I", serial, 20)[0] < 16384:
        raise RuntimeError("large output fixture too small")
    run(*link, "--threads=8", "-o", exe)
    check(exe, b"")
    if exe.read_bytes() != serial:
        raise RuntimeError("thread-dependent large image")

    dst = d / "occupied"
    dst.mkdir()
    (dst / "keep").write_bytes(b"keep")
    run(*link, "--threads=8", "-o", dst, status=1, error=b"cannot publish Mach-O output")
    if (dst / "keep").read_bytes() != b"keep" or list(d.glob("occupied.hld-*")):
        raise RuntimeError("failed publication left unexpected output")


def check_large_exports(d, cc, darwin):
    # Interleave four groups of names across objects so sorting each
    # group's symbols alone cannot produce the final trie order.
    stem = "_akosombo_station_platform_departure"
    names = [f"{stem}_{i:05d}" for i in range(32771)]
    objects = []
    for i in range(4):
        asm, obj = d / f"exports{i}.s", d / f"exports{i}.o"
        group = names[i::4]
        if i == 0:
            group.extend([stem, "_unlisted"])
        private = ".private_extern _accra_local\n_accra_local: .long 42\n" if i == 0 else ""
        asm.write_text(".data\n" + private + "".join(f".globl {s}\n{s}: .long 67\n" for s in group))
        run(*cc, "-c", asm, "-o", obj)
        objects.append(obj)
    archive = d / "libstations.a"
    run("ar", "rcs", archive, *objects[1:])
    big, small = d / "stations", d / "prefix"
    big.write_bytes("\r\n".join(reversed(names)).encode())
    small.write_text(f"# Keep the prefix and repeat one name\n{stem}\n{names[0]}")
    out = d / "libstations.dylib"
    link = [*darwin, "-dylib", "-dead_strip", "-exported_symbols_list", big,
            "-exported_symbols_list", small, objects[0], archive, "-lSystem", "-o", out]
    images = set()
    for threads in (1, 3, 8):
        run(*link, f"--threads={threads}")
        run("codesign", "--verify", "--strict", out)
        run("xcrun", "dyld_info", "-validate_only", out)
        images.add(out.read_bytes())
    if len(images) != 1:
        raise RuntimeError("thread-dependent export trie")
    rows = run("xcrun", "dyld_info", "-exports", out).splitlines()
    symbols = [row.split()[1].decode() for row in rows if row.lstrip().startswith(b"0x")]
    if sorted(symbols) != [stem, *names]:
        raise RuntimeError("incorrect large dylib exports")
    small.write_text("_accra_local\n" + "\n".join(names[:1024]) + "\n_missing\n")
    for threads in (1, 8):
        run(*link, f"--threads={threads}", status=1, error=b"cannot export private symbol: _accra_local")
    with big.open("ab") as f:
        f.write(b"\n_bad?\0")
    run(*link, status=1, error=b"wildcard")
    with big.open("ab") as f:
        f.truncate((64 << 20) + 1)
    run(*link, status=1, error=b"cannot read exported symbols list")
    if out.read_bytes() not in images:
        raise RuntimeError("bad export list changed the previous dylib")


def check_rust(d, selected):
    rustc = shutil.which("rustc")
    if not rustc:
        print("SKIP Rust Mach-O tests (rustc unavailable)")
        return
    env = dict(os.environ, MACOSX_DEPLOYMENT_TARGET="14.0")
    compile_rust = [rustc, "--edition=2021", "-C", "linker=clang", "-C", f"link-arg={selected}"]
    source = ROOT / "tests/link/hosted/akosombo.rs"
    exe = d / "rust"
    for opt, threads in ((0, 1), (2, 8)):
        run(*compile_rust, source, "-C", f"opt-level={opt}", "-C", "panic=unwind",
            "-C", "strip=debuginfo" if opt else "strip=none",
            "-C", f"link-arg=-Wl,--threads={threads}", "-o", exe, env=env)
        run("codesign", "--verify", "--strict", exe)
        run("xcrun", "dyld_info", "-validate_only", exe)
        if run(exe) != b"Akosombo [61, 62, 63, 64, 65, 66, 67]\n":
            raise RuntimeError("Rust TLS, cleanup or panic unwinding failed")
    run(*compile_rust, "--test", source, "-o", exe, env=env)
    if b"1 passed" not in run(exe):
        raise RuntimeError("Rust test harness did not run the worker test")

    c, obj = d / "internal.c", d / "internal.o"
    c.write_text("int internal(int x) { return x + 60; }\n")
    run("clang", "-c", c, "-o", obj, env=env)
    lib, rs = d / "libkofi.dylib", d / "kofi.rs"
    rs.write_text('extern "C" { fn internal(x: i32) -> i32; }\n'
                  '#[no_mangle] pub extern "C" fn kofi(x: i32) -> i32 { unsafe { internal(x) } }\n')
    run(*compile_rust, "--crate-type=cdylib", rs, "-C", f"link-arg={obj}",
        "-C", f"link-arg=-Wl,-install_name,{lib}", "-o", lib, env=env)
    run("codesign", "--verify", "--strict", lib)
    if run("nm", "-gjU", lib).splitlines() != [b"_kofi"]:
        raise RuntimeError("unexpected Rust cdylib exports")
    c.write_text("extern int kofi(int); int main(void) { return kofi(7); }\n")
    run("clang", c, lib, "-o", exe, env=env)
    check(exe, b"")
    print("PASS Rust Mach-O (rlibs, panic unwinding, TLS, libtest, cdylib exports)")


def main():
    hld, hlcc = map(lambda x: Path(x).resolve(), sys.argv[1:])
    sdk = run("xcrun", "--show-sdk-path").strip().decode()
    version = run("xcrun", "--show-sdk-version").strip().decode()
    cc = ["clang", "-mmacosx-version-min=14.0"]
    darwin = [hld, "--flavor=darwin", "-arch", "arm64", "-platform_version", "macos", "14.0", version,
              "-syslibroot", sdk]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        alias = d / "ld64.hld"
        alias.symlink_to(hld)
        selected = f"--ld-path={alias}"
        source = d / "entry.c"
        source.write_text('#include <stdio.h>\nint main(void){puts("Labone");return 67;}\n')
        exe = d / "tool"
        obj = d / "entry.o"
        run(*cc, "-c", source, "-o", obj)
        for backend in ("osu", "llvm"):
            for level in ("-O0", "-O2"):
                run(hlcc, "cc", f"--backend={backend}", "-fuse-ld=hld", level, "-g", source, "-o", exe)
                check(exe, b"Labone\n")
                if b'"main"' not in run("xcrun", "dwarfdump", "--name", "main", str(exe) + ".dSYM"):
                    raise RuntimeError(f"missing debug info for {backend} {level}")
        for fmt in ("-fixup_chains", "-no_fixup_chains"):
            run(*darwin, fmt, obj, "-lSystem", "-o", exe)
            check(exe, b"Labone\n")
            cmd = b"LC_DYLD_CHAINED_FIXUPS" if fmt == "-fixup_chains" else b"LC_DYLD_INFO_ONLY"
            if cmd not in run("otool", "-l", exe):
                raise RuntimeError(f"missing {cmd!r}")
        source.write_text("static volatile char zero[1048576]; static volatile char *volatile p = zero;\n"
                          "int main(void){for(int i=0;i<1048576;i++) if(p[i])return 1; return 67;}\n")
        run(*cc, "-c", source, "-o", obj)
        for fmt in ("-fixup_chains", "-no_fixup_chains"):
            run(*darwin, fmt, obj, "-lSystem", "-o", exe)
            check(exe, b"")
            if exe.stat().st_size >= 1048576:
                raise RuntimeError("zero-fill data included in file")
        source.write_text("extern double CFAbsoluteTimeGetCurrent(void);\n"
                          "int main(void){return CFAbsoluteTimeGetCurrent()>0?67:1;}\n")
        run(hlcc, "cc", "-fuse-ld=hld", source, "-framework", "CoreFoundation", "-o", exe)
        check(exe, b"")
        for level in ("-O0", "-O2"):
            run("clang++", "-mmacosx-version-min=14.0", selected, level,
                ROOT / "tests/link/hosted/adinkra.cpp", "-o", exe)
            check(exe, b"go back and get it; past sixty: 61; 1 67\n")
        asm, diff = d / "distance.s", d / "distance.o"
        asm.write_text(""".subsections_via_symbols
.text
.globl _main
_main:
  adrp x8, _distance@PAGE
  ldr w0, [x8, _distance@PAGEOFF]
  adrp x8, _extra@PAGE
  ldr w1, [x8, _extra@PAGEOFF]
  add w0, w0, w1
  ret
.data
.p2align 2
.globl _begin, _gap, _distance, _extra
_begin:    .long 1
_gap:      .space 16
_distance: .long _end - _begin
_extra:    .long 55
""")
        run(*cc, "-c", asm, "-o", diff)
        end = d / "end.o"
        asm.write_text(""".subsections_via_symbols
.data
.p2align 2
.globl _end, _loop, _first, _last
_end:   .long 2
        .quad _loop
_loop:  .quad _first
        .rept 2050
        .quad _end
        .endr
        .quad _last
_first: .quad _loop
_last:  .quad _loop
.globl _forced, _retained
_forced:   .long 42
_retained: .long 67
_local:    .long 13
.no_dead_strip _retained
.no_dead_strip _local
""")
        run(*cc, "-c", asm, "-o", end)
        for width in (1, 8):
            run(*darwin, f"--threads={width}", "-dead_strip", "-u", "_forced", diff, end, "-lSystem", "-o", exe)
            check(exe, b"")
            names = run("nm", "-jU", exe).splitlines()
            live = {b"_begin", b"_end", b"_loop", b"_first", b"_last", b"_forced", b"_retained", b"_local"}
            if b"_gap" in names or not live.issubset(names):
                raise RuntimeError(f"wrong live endpoints: {names}")
        run(*darwin, "-dead_strip", "-export_dynamic", diff, end, "-lSystem", "-o", exe)
        if b"_gap" not in run("nm", "-gjU", exe).splitlines():
            raise RuntimeError("dead stripping removed an exported definition")
        weak, strong = d / "weak.o", d / "strong.o"
        source.write_text('__attribute__((weak,noinline)) int adjoa(void){'
                          '__asm__ volatile(".space 65536"); return 1;}\n'
                          'int kofi(void){return adjoa()+1;} int (*keep)(void)=kofi;\n')
        run(*cc, "-O2", "-c", source, "-o", weak)
        source.write_text("extern int (*keep)(void); int adjoa(void){return 66;} "
                          "int main(void){return keep();}\n")
        run(*cc, "-O2", "-c", source, "-o", strong)
        for first, second in ((weak, strong), (strong, weak)):
            for width in (1, 8):
                run(*darwin, f"--threads={width}", first, second, "-lSystem", "-o", exe)
                check(exe, b"")
                if bytes(65536) in exe.read_bytes():
                    raise RuntimeError("redundant weak function survived")
        source.write_text('extern int ama(void), missing(void); int unused(void){return missing();}\n'
                          'int main(void){return ama();}\n')
        run(*cc, "-c", source, "-o", obj)
        archives = []
        for name, code in [("kofi", "int kofi(void){return 67;}"),
                           ("ama", "extern int kofi(void); int ama(void){return kofi();}")]:
            source.write_text(code)
            member = d / ("a long archive name " + name + ".o")
            run(*cc, "-c", source, "-o", member)
            ar = d / f"lib{name}.a"
            run("ar", "rcs", ar, member, obj)
            archives.append(ar)
        inputs = [obj, *archives, "-lSystem", "-o", exe]
        run(*darwin, *inputs, status=1, error=b"_missing")
        run(*darwin, "-all_load", *inputs, status=1, error=b"H0503")
        run(*darwin, "-dead_strip", *inputs)
        check(exe, b"")
        if b"_unused" in run("nm", exe):
            raise RuntimeError("dead function survived")
        alternate = d / "alternate.a"
        member = d / "alternate.o"
        source.write_text("int kofi(void){return 42;}\n")
        run(*cc, "-c", source, "-o", member)
        run("ar", "rcs", alternate, member)
        for width in (1, 8):
            driver = [*darwin, f"--threads={width}", "-dead_strip"]
            for first, second, expected in ((archives[0], alternate, 67), (alternate, archives[0], 42)):
                run(*driver, obj, first, archives[1], second, "-lSystem", "-o", exe)
                run(exe, status=expected)
            run(*driver, d / "first.o", d / "second.o", "-o", exe, status=1, error=b"first.o:")
        run(*darwin, "-dead_strip", *([archives[1]] * 512), obj, alternate, "-lSystem", "-o", exe)
        run(exe, status=42)
        exports = d / "exports"
        exports.write_bytes(b"# Pull one archive root and hide its dependency\r\n  _ama \r\n")
        dylib = d / "libama.dylib"
        export_link = [*darwin, "-dead_strip", "-dylib", "-exported_symbols_list", exports,
                       *archives, "-lSystem", "-o", dylib]
        run(*export_link)
        if run("nm", "-gjU", dylib).splitlines() != [b"_ama"]:
            raise RuntimeError("export list did not restrict the dylib's public definitions")
        exports.write_text("_unknown\n")
        run(*export_link, status=1, error=b"listed export not found")
        exports.write_text("_a*\n")
        run(*export_link, status=1, error=b"wildcard")
        ar = archives[0]
        blob = ar.read_bytes()
        start = blob.index(obj.read_bytes())
        ar.write_bytes(blob[:start] + b"FAIL" + blob[start + 4:])
        run(*darwin, "-dead_strip", *inputs)
        check(exe, b"")
        run(*darwin, "-all_load", *inputs, status=1, error=b"H0500")
        sentinel = exe.read_bytes()
        bad = d / "broken.o"
        for size in (0, 4, 31, 50, len(obj.read_bytes())-1):
            bad.write_bytes(obj.read_bytes()[:size])
            run(*darwin, bad, "-o", exe, status=1, error=b"H0500")
        # Duplicate a valid branch location. Parallel patch jobs must never
        # write overlapping instructions, even for corrupt input.
        corrupt = bytearray(obj.read_bytes())
        assert struct.unpack_from("<I", corrupt, 32)[0] == 0x19
        rel, count = struct.unpack_from("<II", corrupt, 32 + 72 + 56)
        assert count >= 2
        corrupt[rel + 8:rel + 16] = corrupt[rel:rel + 8]
        bad.write_bytes(corrupt)
        run(*darwin, "--threads=4", bad, "-o", exe, status=1, error=b"overlapping")
        run(*darwin, "-badflag", obj, status=2, error=b"H0302")
        run(*darwin, "--threads=0", obj, status=2, error=b"H0302")
        run(*darwin, "-arch", "x86_64", obj, status=2, error=b"H0302")
        if exe.read_bytes() != sentinel:
            raise RuntimeError("failed link replaced previous executable")

        library = d / "libadinkra.dylib"
        lib_cpp, main_cpp = d / "library.cc", d / "main.cc"
        lib_cpp.write_text('#include <stdexcept>\nextern "C" void fail(){throw std::runtime_error("Labone");}\n')
        main_cpp.write_text('#include <stdexcept>\n#include <cstdio>\nextern "C" void fail();\n'
                            'int code; struct S{~S(){code=67;}}; int main(){try{S s;fail();}'
                            'catch(const std::runtime_error& e){puts(e.what());}return code;}\n')
        shared = ROOT / "tests/link/shared"
        for backend in ("osu", "llvm"):
            driver = [hlcc, "cc", f"--backend={backend}", "-fuse-ld=hld"]
            run(*driver, "-shared", shared / "adwini.c", "-install_name", "@rpath/" + library.name,
                "-o", library)
            run(*driver, shared / "kente.c", "-L", d, "-ladinkra", "-Wl,-rpath,@loader_path", "-o", exe)
            check(exe, b"67 75 adwini akoben 2 2 67\n")
        for lib_driver in ([], [selected]):
            for exe_driver in ([], [selected]):
                for cxx in (False, True):
                    tool = ["clang++" if cxx else "clang", "-mmacosx-version-min=14.0", "-O2"]
                    run(*tool, *lib_driver, "-dynamiclib", lib_cpp if cxx else shared / "adwini.c",
                        "-install_name", "@rpath/" + library.name, "-o", library)
                    run(*tool, *exe_driver, main_cpp if cxx else shared / "kente.c", library,
                        "-Wl,-rpath,@loader_path", "-o", exe)
                    check(exe, b"Labone\n" if cxx else b"67 75 adwini akoben 2 2 67\n")

        many = []
        for n in range(24):
            source.write_text(f"int f{n}(void){{return {n};}}\n"
                              f"int (*table{n}[513])(void) = {{[0 ... 512] = f{n}}};\n")
            member = d / f"{n}.o"
            run(*cc, "-c", source, "-o", member)
            many.append(member)
        source.write_text("".join(f"int f{n}(void);extern int (*table{n}[513])(void);" for n in range(24)) +
                          "int main(void){" +
                          "".join(f"if(table{n}[0]()!={n} || table{n}[512]()!={n})return 1;" for n in range(24)) +
                          "return " + "+".join(f"f{n}()" for n in range(24)) + "-209;}\n")
        run(*cc, "-c", source, "-o", obj)
        rsp = d / "args"
        rsp.write_text(" ".join(map(str, [obj, *many, "-lSystem", "-o", exe])))
        outputs = set()
        for width in (1, 2, 4, 8):
            run(*darwin, f"--threads={width}", "@" + str(rsp))
            check(exe, b"")
            outputs.add(exe.read_bytes())
        if len(outputs) != 1:
            raise RuntimeError("thread-dependent image")
        check_large_output(d, cc, darwin)
        check_large_exports(d, cc, darwin)
        if b"libLLVM" in run("otool", "-L", hld):
            raise RuntimeError("standalone hld unexpectedly links LLVM")
        check_rust(d, selected)
    print("PASS Mach-O (drivers, signing, debug, archives, dead stripping, failures, dylibs, C++ EH, TLS, threads)")


if __name__ == "__main__":
    main()
