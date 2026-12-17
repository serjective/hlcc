#!/usr/bin/env python3
"""Checks the Arm64 Linux target by running what hlcc builds on a Linux machine.

hlcc runs here (macOS) and compiles for --target=aarch64-linux-gnu. The Linux
side is a lima virtual machine that sees this repository at the same path
(read-only) and has gcc: python3 -B scripts/check_linux.py HLCC [VM-NAME].
Its C library headers and startup files are copied once into
build/linux/sysroot, which is what --sysroot is given.

Each program is built by hlcc and by the machine's gcc, and both must exit
and print alike: the headerless run tests (objects linked by gcc), the
two-compiler calling-convention program in both directions, programs that use
the C library's headers and are linked by hlcc itself with ld.lld and with hld
(-fuse-ld=hld, in hlcc's process), and Lua, linked both ways.
Prints SKIP and exits 0 when there is no such machine.

With "--backend osu" as the last arguments the programs are compiled by Osu,
hlcc's own backend: a hosted program Osu refuses is named with its reason (a
refusal of one listed in OSU_COMPILES is a failure), and the last part, a
build at a fixed address with options Osu does not all have, is left out and
said to be.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path
from shlex import quote

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build/linux"
SYSROOT = WORK / "sysroot"

def host(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=900, **options)

def must(result, what):
    if result.returncode != 0:
        raise RuntimeError(f"{what}: exit {result.returncode}\n{result.stdout.decode(errors='replace')[-2000:]}{result.stderr.decode(errors='replace')[-2000:]}")
    return result

class Machine:
    def __init__(self, name):
        self.name = name
    def run(self, script):
        return host(["limactl", "shell", self.name, "sh", "-c", script])

def find_machine(name):
    if shutil.which("limactl") is None:
        return None
    machine = Machine(name)
    manifest = quote(str(ROOT / "yugo.toml"))
    probe = machine.run(f"uname -sm && gcc -dumpmachine && test -r {manifest} && echo visible")
    if probe.returncode != 0 or b"Linux aarch64" not in probe.stdout or b"visible" not in probe.stdout:
        return None
    return machine

def unwinder_header(machine):
    """<unwind.h> is the compiler's own header there, not the C library's: gcc keeps
    it in its private directory. hlcc has none of its own, so it is put with the
    C library's headers."""
    wanted = SYSROOT / "usr/include/unwind.h"
    if wanted.exists():
        return
    found = must(machine.run("cat $(gcc -print-file-name=include)/unwind.h"), "the machine's unwind.h")
    wanted.write_bytes(found.stdout)
    library = SYSROOT / "usr/lib/aarch64-linux-gnu/libgcc_s.so.1"
    library.write_bytes(must(machine.run("cat /usr/lib/aarch64-linux-gnu/libgcc_s.so.1"), "the machine's libgcc_s").stdout)
    (SYSROOT / "usr/lib/aarch64-linux-gnu/libgcc_s.so").symlink_to("libgcc_s.so.1")

def sysroot(machine):
    """The machine's headers, startup files and libraries, as --sysroot wants them."""
    if (SYSROOT / "usr/include/stdio.h").exists() and (SYSROOT / "usr/lib/aarch64-linux-gnu/Scrt1.o").exists():
        unwinder_header(machine)
        return
    SYSROOT.mkdir(parents=True, exist_ok=True)
    version = must(machine.run("gcc -dumpversion"), "gcc version").stdout.decode().strip()
    lib, gcc = "usr/lib/aarch64-linux-gnu", f"usr/lib/gcc/aarch64-linux-gnu/{version}"
    wanted = ["usr/include"] + [f"{gcc}/{name}" for name in ("crtbeginS.o", "crtendS.o", "crtbegin.o", "crtend.o", "libgcc.a")]
    wanted += [f"{lib}/{name}" for name in ("Scrt1.o", "crt1.o", "crti.o", "crtn.o", "libc.so", "libc.so.6", "libc_nonshared.a", "libm.so", "libm.so.6", "libmvec.so.1", "ld-linux-aarch64.so.1")]
    packed = must(machine.run("cd / && tar -cf - " + " ".join(wanted)), "pack the machine's C library")
    must(host(["tar", "-xf", "-", "-C", SYSROOT], input=packed.stdout), "unpack the sysroot")
    (SYSROOT / "lib").symlink_to("usr/lib")
    (SYSROOT / "usr/lib/ld-linux-aarch64.so.1").symlink_to("aarch64-linux-gnu/ld-linux-aarch64.so.1")
    unwinder_header(machine)

OSU_COMPILES = {"asm_goto_outputs.c", "asm_records.c", "asm_sections.c", "attributes.c", "flexible_init.c", "hello.c", "inline_asm.c", "int128.c",
                "float_vectors.c", "fused.c", "lane_conversions.c", "long_double.c", "neon.c", "neon_floats.c", "packed.c", "returns_twice.c", "scalar_shapes.c", "stdatomic.c", "unwinding.c", "variadic.c", "vectors.c"}

OPTIONS = {"asm_sections.c": ["-fno-pie"]}
LIBRARIES = {"unwinding.c": ["-lgcc_s"]}

def outcome(result):
    return result.returncode, result.stdout

def assembly_files(hlcc, machine, target, out, there):
    """Osu's assembler on whole files: the tests' own assembly files with their C callers, and
    the assembly gcc writes for the run programs. Each is linked and run on the machine next to
    gcc's build. Returns how many of each agreed, and how many of gcc's files Osu refused for
    their vector instructions (any other refusal is a failure)."""
    pairs = 0
    for source in sorted((ROOT / "tests/asm/files").glob("*.S")) + sorted((ROOT / "tests/asm/elf").glob("*.S")):
        caller = source.with_suffix(".c")
        obj = out / f"{source.stem}.asm.o"
        must(host([hlcc, "cc", *target, "-c", source, "-o", obj], cwd=ROOT), f"hlcc {source.name}")
        ours = machine.run(f"gcc -w {caller} {obj} -o {there}/asm-ours && {there}/asm-ours")
        theirs = machine.run(f"cd {ROOT} && gcc -w -march=armv8.1-a+crypto {caller} {source} -o {there}/asm-theirs && {there}/asm-theirs")
        if outcome(ours) != outcome(theirs) or not theirs.stdout:
            raise RuntimeError(f"{source.name}: Osu {outcome(ours)!r} {ours.stderr.decode()[-500:]}, gcc {outcome(theirs)!r}")
        pairs += 1
    written, vectors = 0, 0
    for level in ("-O0", "-O2"):
        for case in sorted((ROOT / "tests/c/run").glob("*.c")):
            assembly = out / f"{case.stem}{level}.gcc.s"
            written_by_gcc = machine.run(f"gcc -w {level} -S {case} -o -")
            must(written_by_gcc, f"gcc -S {case.name}")
            assembly.write_bytes(written_by_gcc.stdout)
            obj = out / f"{case.stem}{level}.gcc.o"
            built = host([hlcc, "cc", *target, "-c", assembly, "-o", obj])
            if built.returncode != 0:
                found = re.search(r"line (\d+) of the assembly text", built.stderr.decode())
                statement = assembly.read_text().splitlines()[int(found.group(1)) - 1] if found else ""
                if not re.search(r"\bv\d+\.|\bmovi\b|\b[bhsdq]\d+,\s*v\d+|\{", statement):
                    raise RuntimeError(f"{case.name} {level}: Osu refuses gcc's assembly: {statement.strip()!r}\n{built.stderr.decode()[-500:]}")
                vectors += 1
                continue
            ours = machine.run(f"gcc {obj} -o {there}/asm-ours -lm && {there}/asm-ours")
            theirs = machine.run(f"gcc {assembly} -o {there}/asm-theirs -lm && {there}/asm-theirs")
            if outcome(ours) != outcome(theirs) or theirs.returncode > 250:
                raise RuntimeError(f"{case.name} {level}: gcc's assembly by Osu {outcome(ours)!r} {ours.stderr.decode()[-500:]}, by gcc {outcome(theirs)!r}")
            written += 1
    return pairs, written, vectors


def debug_information(hlcc, machine, target, out):
    """A program built with -g by Osu: the machine's own tools read its lines, and its debugger stops in it by line."""
    source = ROOT / "tests/c/hosted/hello.c"
    program = out / "hello-g"
    must(host([hlcc, "cc", *target, "-g", "-O0", source, "-o", program]), "hlcc -g hello.c")
    lines = machine.run(f"readelf --debug-dump=decodedline {program}")
    if lines.returncode != 0 or b"hello.c" not in lines.stdout or b"Warning" in lines.stderr or b"Error" in lines.stderr:
        raise RuntimeError(f"hello.c -g: readelf does not read the lines\n{lines.stderr.decode()[-500:]}")
    described = machine.run(f"readelf --debug-dump=info {program}")
    if described.returncode != 0 or b"DW_TAG_subprogram" not in described.stdout or b"Warning" in described.stderr:
        raise RuntimeError(f"hello.c -g: readelf does not read the information\n{described.stderr.decode()[-500:]}")
    if machine.run("command -v gdb").returncode != 0:
        print("skipped: stopping in the -g program by line (the machine has no gdb)")
        return
    stopped = machine.run(f"gdb -batch -ex 'break hello.c:12' -ex run -ex bt -ex 'info locals' {program}")
    seen = stopped.stdout.decode(errors="replace")
    if "hello.c:12" not in seen or "main (" not in seen or "copy = " not in seen:
        raise RuntimeError(f"hello.c -g: gdb does not stop at line 12 of main with its variables\n{seen[-800:]}")
    print("agree  a -g program: readelf reads its lines and information, gdb stops at a line of main and shows its variables")


def protections(hlcc, machine, target, out, there):
    """What Osu adds to every function for protection, on a processor that signs return addresses:
    the run programs and the hosted ones with signed returns, landing marks, cleared registers and
    patchable entries behave as gcc's plain builds; a function with a shadow call stack returns
    though its return address on the stack was overwritten; and the objects say what they should."""
    flags = ["-mbranch-protection=standard", "-fzero-call-used-regs=all", "-fpatchable-function-entry=4,2"]
    count = 0
    for level in ("-O0", "-O2"):
        for case in sorted((ROOT / "tests/c/run").glob("*.c")) + sorted(ROOT / "tests/c/hosted" / name for name in OSU_COMPILES):
            obj = out / f"{case.stem}{level}.protected.o"
            must(host([hlcc, "cc", *target, level, "-w", *flags, *OPTIONS.get(case.name, []), "-c", case, "-o", obj]), f"hlcc {case.name} {level} protected")
            pie = "-no-pie" if OPTIONS.get(case.name) else ""
            ours = machine.run(f"gcc {pie} {obj} -o {there}/protected -lm -lpthread && {there}/protected one")
            theirs = machine.run(f"gcc -w {pie} {' '.join(OPTIONS.get(case.name, []))} {case} -o {there}/plain -lm -lpthread && {there}/plain one")
            if outcome(ours) != outcome(theirs):
                raise RuntimeError(f"{case.name} {level} with {' '.join(flags)}: Osu {outcome(ours)!r} {ours.stderr.decode()[-500:]}, gcc {outcome(theirs)!r}")
            count += 1
            text = out / f"{case.stem}{level}.protected.s"
            must(host([hlcc, "cc", *target, level, "-w", *flags, *OPTIONS.get(case.name, []), "-S", case, "-o", text]), f"hlcc -S {case.name} {level} protected")
            spelled = machine.run(f"gcc {pie} -march=armv8.5-a {text} -o {there}/spelled -lm -lpthread && {there}/spelled one")
            if outcome(spelled) != outcome(theirs):
                raise RuntimeError(f"{case.name} {level} with {' '.join(flags)}: from Osu's -S text {outcome(spelled)!r} {spelled.stderr.decode()[-500:]}")
    obj = out / "dispatch-O2.protected.o"
    listing = must(machine.run(f"objdump -d {obj}"), "objdump").stdout
    sections = must(machine.run(f"readelf -S -W {obj}"), "readelf -S").stdout
    frames = must(machine.run(f"readelf --debug-dump=frames {obj}"), "readelf frames").stdout
    if b"paciasp" not in listing or b"autiasp" not in listing or b"bti\tj" not in listing or b"bti\tc" not in listing:
        raise RuntimeError("dispatch.c protected: no signing, or no landing marks, in the code")
    if b"__patchable_function_entries" not in sections:
        raise RuntimeError("dispatch.c protected: no section of patchable entries")
    if b"negate_ra_state" not in frames and b"GNU_window_save" not in frames:
        raise RuntimeError("dispatch.c protected: the frame records do not say the return address is signed")
    shadow = ROOT / "tests/c/shadow/stack.c"
    for level in ("-O0", "-O2"):
        obj = out / f"shadow{level}.o"
        must(host([hlcc, "cc", *target, level, "-fsanitize=shadow-call-stack", "-ffixed-x18", "-c", shadow, "-o", obj]), f"hlcc stack.c {level}")
        ran = machine.run(f"gcc {obj} -o {there}/shadow && {there}/shadow")
        if ran.returncode != 0 or ran.stdout != b"67 1 1\n":
            raise RuntimeError(f"stack.c {level}: {outcome(ran)!r} {ran.stderr.decode()[-300:]}")
        count += 1
    guard, runtime = ROOT / "tests/c/shadow/guard.c", ROOT / "tests/c/shadow/guard_runtime.c"
    wanted = (b"inside 0\none past ten bytes 1\nfurther and before 3\nthe last of four 0\npast and before four 2\n"
              b"afterwards 780 0\na whole copy 0\na copy too long 1\ninside what was taken 12 0\npast and before what was taken 5\nafterwards again 780 0\ninside the module's variables 10 0\npast their ends 4\n")
    for level in ("-O0", "-O2"):
        obj = out / f"guard{level}.o"
        must(host([hlcc, "cc", *target, level, "-w", "-fsanitize=kernel-address", "--param", "asan-stack=1", "--param", "asan-instrument-allocas=1", "--param", "asan-globals=1", "--param", "asan-kernel-mem-intrinsic-prefix=1",
                   "-fasan-shadow-offset=0x100000000000", "-c", guard, "-o", obj]), f"hlcc guard.c {level}")
        ran = machine.run(f"gcc -w {obj} {runtime} -o {there}/guard && {there}/guard")
        if ran.returncode != 0 or ran.stdout != wanted:
            raise RuntimeError(f"guard.c {level}: {outcome(ran)!r} {ran.stderr.decode()[-300:]}")
        count += 1
    print(f"agree  {count} programs with signed return addresses, landing marks, cleared registers, patchable entries; a shadow call stack; guarded variables")


def main():
    hlcc = Path(sys.argv[1]).resolve()
    arguments = sys.argv[2:]
    backend = []
    if arguments[-2:] == ["--backend", "osu"]:
        backend, arguments = ["--backend=osu"], arguments[:-2]
    machine = find_machine(arguments[0] if arguments else "default")
    if machine is None:
        print("SKIP linux: no lima machine with gcc that sees this repository; the Linux target is not verified here")
        return
    sysroot(machine)
    out = WORK / "out"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    there = "/tmp/hlcc-linux"
    must(machine.run(f"rm -rf {there} && mkdir -p {there}"), "scratch directory on the machine")
    target = [*backend, "--target=aarch64-linux-gnu", f"--sysroot={SYSROOT}"]
    count = 0
    refused = []
    for level in ("-O0", "-O2"):
        for case in sorted((ROOT / "tests/c/run").glob("*.c")) + sorted((ROOT / "tests/c/run/external").glob("*.c")):
            obj = out / f"{case.stem}{level}.o"
            must(host([hlcc, "cc", *target, level, "-c", case, "-o", obj]), f"hlcc {case.name} {level}")
            ours = machine.run(f"gcc {obj} -o {there}/ours -lm -lpthread && {there}/ours")
            theirs = machine.run(f"gcc -w {level} {case} -o {there}/theirs -lm -lpthread && {there}/theirs")
            if outcome(ours) != outcome(theirs) or theirs.returncode > 250:
                raise RuntimeError(f"{case.name} {level}: hlcc {outcome(ours)!r} {ours.stderr.decode()[-500:]}, gcc {outcome(theirs)!r}")
            if backend:
                text = out / f"{case.stem}{level}.s"
                must(host([hlcc, "cc", *target, level, "-S", case, "-o", text]), f"hlcc -S {case.name} {level}")
                spelled = machine.run(f"gcc {text} -o {there}/spelled -lm -lpthread && {there}/spelled")
                if outcome(spelled) != outcome(theirs):
                    raise RuntimeError(f"{case.name} {level}: from Osu's -S text {outcome(spelled)!r} {spelled.stderr.decode()[-500:]}, gcc {outcome(theirs)!r}")
            count += 1
        halves = sorted((ROOT / "tests/c/run/abi").glob("*.c"))
        reference = machine.run(f"gcc -w {level} {' '.join(map(str, halves))} -o {there}/abi && {there}/abi")
        for ours_half in halves:
            obj = out / f"abi-{ours_half.stem}{level}.o"
            must(host([hlcc, "cc", *target, level, "-c", ours_half, "-o", obj]), f"hlcc {ours_half.name}")
            others = " ".join(str(half) for half in halves if half != ours_half)
            mixed = machine.run(f"gcc -w {level} {obj} {others} -o {there}/mixed && {there}/mixed")
            if outcome(mixed) != outcome(reference) or not reference.stdout:
                raise RuntimeError(f"abi {ours_half.name} {level}: mixed {outcome(mixed)!r} {mixed.stderr.decode()[-500:]}, gcc {outcome(reference)!r}")
            count += 1
        for case in sorted((ROOT / "tests/c/hosted").glob("*.c")):
            options = OPTIONS.get(case.name, [])
            theirs = machine.run(f"gcc -w {level} {' '.join(options + ['-no-pie'] * bool(options))} {case} -o {there}/hosted -lpthread -lm && {there}/hosted one")
            for linker in ([], ["-fuse-ld=hld"]):
                program = out / f"{case.stem}{level}{''.join(linker)}"
                built = host([hlcc, "cc", *target, level, *options, *linker, "-pthread", case, "-lm", *LIBRARIES.get(case.name, []), "-o", program])
                reason = next((line for line in built.stderr.decode(errors="replace").splitlines() if "error" in line), "")
                if backend and built.returncode != 0 and "H0300" in reason and case.name not in OSU_COMPILES:
                    if not linker and level == "-O0":
                        refused.append(f"{case.name} ({reason.split(': ', 1)[-1]})")
                    continue
                must(built, f"hlcc {case.name} {level} {linker}")
                ours = machine.run(f"{program} one")
                if outcome(ours) != outcome(theirs) or not theirs.stdout:
                    raise RuntimeError(f"{case.name} {level} {linker}: hlcc {outcome(ours)!r} {ours.stderr.decode()[-500:]}, gcc {outcome(theirs)!r}")
                count += 1
    if backend:
        debug_information(hlcc, machine, target, out)
        protections(hlcc, machine, target, out, there)
        assembled = assembly_files(hlcc, machine, target, out, there)
        for entry in refused:
            print("not compiled by Osu: " + entry)
        print("left out with this backend: the fixed-address build of attributes.c (it is built at -O2)")
        print(f"agree  {count} programs on Linux at O0 and O2 with Osu (run tests, mixed-compiler ABI, hosted programs linked by hlcc)")
        print(f"agree  {assembled[0]} assembly files and {assembled[1]} files of gcc's own assembly, assembled by Osu "
              f"(not assembled, for vector instructions: {assembled[2]})")
        print("PASS linux with Osu")
        return
    plain = ROOT / "tests/c/hosted/attributes.c"
    program = out / "fixed"
    must(host([hlcc, "cc", *target, "-O2", "-fno-pic", "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections", "-mgeneral-regs-only", "-mstrict-align",
               plain, "-o", program]), "hlcc -fno-pic -ffunction-sections")
    described = must(host(["file", program]), "file").stdout
    sections = must(machine.run(f"readelf -S -W {out}/fixed.o 2>/dev/null || true"), "readelf").stdout
    must(host([hlcc, "cc", *target, "-O2", "-fno-pic", "-ffunction-sections", "-fdata-sections", "-c", plain, "-o", out / "fixed.o"]), "hlcc -c sections")
    sections = must(machine.run(f"readelf -S -W {out}/fixed.o"), "readelf").stdout
    ran = machine.run(f"{program}")
    expected = machine.run(f"gcc -w -O2 {plain} -o {there}/plain && {there}/plain")
    if b"pie executable" in described or b"ELF 64-bit LSB executable" not in described or outcome(ran) != outcome(expected) or not expected.stdout:
        raise RuntimeError(f"-fno-pic: {described!r} {outcome(ran)!r} {ran.stderr.decode()[-300:]} gcc {outcome(expected)!r}")
    if b".text.outlined" not in sections or b".data.placed" in sections or b".bss.order" not in sections:
        raise RuntimeError(f"-ffunction-sections -fdata-sections: {sections.decode()[-1500:]}")
    count += 1
    program = out / "fixed-hld"
    must(host([hlcc, "cc", *target, "-O2", "-fno-pic", "-ffunction-sections", "-fdata-sections", "-mgeneral-regs-only", "-mstrict-align",
               "-fuse-ld=hld", plain, "-o", program]), "hlcc -fno-pic -fuse-ld=hld")
    described = must(host(["file", program]), "file").stdout
    ran = machine.run(f"{program}")
    if b"pie executable" in described or b"ELF 64-bit LSB executable" not in described or outcome(ran) != outcome(expected):
        raise RuntimeError(f"-fno-pic -fuse-ld=hld: {described!r} {outcome(ran)!r} {ran.stderr.decode()[-300:]} gcc {outcome(expected)!r}")
    count += 1
    shared = ROOT / "tests/link/shared"
    for linker in ([], ["-fuse-ld=hld"]):
        library = out / f"so{''.join(linker) or '-lld'}"
        library.mkdir(exist_ok=True)
        must(host([hlcc, "cc", *target, "-O2", "-fPIC", "-shared", *linker, shared / "adwini.c", "-Wl,-soname,libadwini.so.1",
                   "-o", library / "libadwini.so.1"]), f"hlcc -shared {linker}")
    for library in ("so-lld", "so-fuse-ld=hld"):
        for linker in ([], ["-fuse-ld=hld"]):
            program = out / f"kente-{library}{''.join(linker)}"
            must(host([hlcc, "cc", *target, "-O2", *linker, shared / "kente.c", f"-L{out / library}", "-l:libadwini.so.1", "-o", program]),
                 f"hlcc kente.c against {library} {linker}")
            ran = machine.run(f"LD_LIBRARY_PATH={out / library} {program}")
            if outcome(ran) != (67, b"67 75 adwini akoben 2 2 67\n"):
                raise RuntimeError(f"kente.c against {library} {linker}: {outcome(ran)!r} {ran.stderr.decode()[-300:]}")
            count += 1
    print(f"agree  {count} programs on Linux at O0 and O2 (run tests, mixed-compiler ABI, hosted programs linked by hlcc with ld.lld and with hld, a shared library)")
    source = ROOT / "build/corpus/lua-5.4.7/src"
    if source.exists():
        files = [path for path in sorted(source.glob("*.c")) if path.name != "luac.c"]
        script = ROOT / "tests/c/corpus/lua_script.lua"
        flags = ["-std=gnu99", "-DLUA_USE_POSIX"]
        for level in ("-O0", "-O2"):
            theirs = machine.run(f"gcc -w {level} {' '.join(flags)} {' '.join(map(str, files))} -lm -o {there}/lua && {there}/lua {script}")
            for linker in ([], ["-fuse-ld=hld"]):
                program = out / f"lua{level}{''.join(linker)}"
                must(host([hlcc, "cc", *target, level, *linker, *flags, *files, "-lm", "-o", program]), f"hlcc Lua {level} {linker}")
                ours = machine.run(f"{program} {script}")
                if outcome(ours) != outcome(theirs) or not theirs.stdout:
                    raise RuntimeError(f"Lua {level} {linker}: hlcc {ours.returncode} {ours.stderr.decode()[-800:]}, gcc {theirs.returncode}")
        print("agree  Lua 5.4.7 for Linux at O0 and O2 (built by hlcc, linked by ld.lld and by hld; the script's output matches the gcc build)")
    print("PASS linux")

main()
