#!/usr/bin/env python3
"""Checks hld, the linker, as a program: python3 -B scripts/check_link.py HLD HLCC [VM-NAME].

hlcc compiles the programs under tests/link for --target=aarch64-linux-gnu at -O0
and -O2, and hld links them. Checked here, on any host:
the structure of each executable (headers, segments, sections), that linking twice
gives the same bytes, and what hld says and returns for wrong command lines and
inputs. When ld.lld is installed and a Linux machine is available (the lima virtual
machine of scripts/check_linux.py, which sees this repository at the same path),
each program is also linked by ld.lld and both executables are run there: they must
print and exit alike. Without the machine that part prints SKIP.
"""
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from shlex import quote

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build/link"
SOURCES = ROOT / "tests/link"

def host(command, timeout=300, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, timeout=timeout, **options)

def must(result, what):
    if result.returncode != 0:
        raise RuntimeError(f"{what}: exit {result.returncode}\n{result.stdout.decode(errors='replace')[-2000:]}{result.stderr.decode(errors='replace')[-2000:]}")
    return result

def expect(condition, what):
    if not condition:
        raise RuntimeError(what)

def find_machine(name):
    if shutil.which("limactl") is None:
        return None
    manifest = quote(str(ROOT / "yugo.toml"))
    probe = host(["limactl", "shell", name, "sh", "-c", f"uname -sm && test -r {manifest} && echo visible"])
    if probe.returncode != 0 or b"Linux aarch64" not in probe.stdout or b"visible" not in probe.stdout:
        return None
    return name

def check_structure(path):
    """The executable is a consistent static AArch64 ELF file."""
    data = path.read_bytes()
    expect(data[:7] == b"\x7fELF\x02\x01\x01", f"{path.name}: not a 64-bit little-endian ELF file")
    kind, machine = struct.unpack_from("<HH", data, 16)
    entry, phoff, shoff = struct.unpack_from("<QQQ", data, 24)
    phentsize, phnum, shentsize, shnum, shstrndx = struct.unpack_from("<HHHHH", data, 54)
    expect(kind in (2, 3) and machine == 183, f"{path.name}: not an AArch64 executable")
    expect(phentsize == 56 and shentsize == 64 and phoff == 64, f"{path.name}: unexpected header sizes")
    expect(shoff + shnum * 64 <= len(data) and shstrndx == shnum - 1, f"{path.name}: section headers outside the file")
    loads = []
    for i in range(phnum):
        p_type, flags, offset, vaddr, paddr, filesz, memsz, align = struct.unpack_from("<IIQQQQQQ", data, phoff + i * 56)
        if p_type != 1:
            continue
        expect(offset % align == vaddr % align, f"{path.name}: segment {i} offset and address disagree within a page")
        expect(filesz <= memsz and offset + filesz <= len(data), f"{path.name}: segment {i} lies outside the file")
        expect(not (flags & 2 and flags & 1), f"{path.name}: segment {i} is writable and executable")
        expect(all(vaddr >= a + m for a, m, *_ in loads), f"{path.name}: segment {i} overlaps or precedes an earlier one")
        expect(all(vaddr // align != (a + m - 1) // align for a, m, *_ in loads if m), f"{path.name}: segment {i} shares a page with an earlier one")
        loads.append((vaddr, memsz, offset, filesz, flags))
    expect(loads and loads[0][2] == 0 and loads[0][3] >= 64 + phnum * 56, f"{path.name}: the headers are not loaded")
    expect(any(a <= entry < a + m and f & 1 for a, m, o, s, f in loads), f"{path.name}: entry is not in an executable segment")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * 64) for i in range(shnum)]
    tables = [t for t in sections if t[1] == 2]
    if tables:
        expect(len(tables) == 1, f"{path.name}: more than one symbol table")
        _, _, _, _, offset, size, link, first_global, _, entsize = tables[0]
        expect(entsize == 24 and size % 24 == 0 and link < shnum and sections[link][1] == 3, f"{path.name}: symbol table header is inconsistent")
        strings = data[sections[link][4]:sections[link][4] + sections[link][5]]
        seen = {}
        for n in range(size // 24):
            name, info, other, shndx, value, length = struct.unpack_from("<IBBHQQ", data, offset + n * 24)
            expect(name < len(strings), f"{path.name}: symbol {n} name is outside the string table")
            expect((info >> 4 == 0) == (n < first_global), f"{path.name}: symbol {n} is on the wrong side of the first global")
            text = strings[name:strings.index(b"\0", name)].decode()
            if 0 < shndx < 0xff00:
                expect(shndx < shnum, f"{path.name}: symbol {text} names a section that does not exist")
                _, _, flags, addr, _, extent, *_ = sections[shndx]
                if info & 0x0f != 6:
                    expect(addr <= value <= addr + extent, f"{path.name}: symbol {text} lies outside its section")
            if info >> 4:
                expect(text not in seen, f"{path.name}: global symbol {text} is listed twice")
                seen[text] = value
        if "_start" in seen:
            expect(seen["_start"] == entry, f"{path.name}: _start is not the entry address")
    names = {}
    for i in range(shnum):
        name, s_type, flags, addr, offset, size = struct.unpack_from("<IIQQQQ", data, shoff + i * 64)
        if i == 0 or not flags & 2:
            continue
        inside = [l for l in loads if l[0] <= addr and addr + size <= l[0] + l[1]]
        expect(len(inside) == 1, f"{path.name}: section {i} is not inside one segment")
        if s_type != 8:
            expect(offset - inside[0][2] == addr - inside[0][0], f"{path.name}: section {i} file offset does not match its address")
            expect(bool(flags & 1) == bool(inside[0][4] & 2) and bool(flags & 4) == bool(inside[0][4] & 1),
                   f"{path.name}: section {i} access differs from its segment")
    return data

def write_archive(path, members):
    """A GNU-format archive of the given (name, file) pairs, without a symbol index."""
    with open(path, "wb") as out:
        out.write(b"!<arch>\n")
        for name, source in members:
            data = Path(source).read_bytes()
            out.write(f"{name + '/':<16}{0:<12}{0:<6}{0:<6}{'644':<8}{len(data):<10}`\n".encode())
            out.write(data + (b"\n" if len(data) % 2 else b""))

def check_hosted(hld, machine):
    """Programs that use the C library, linked statically: the Linux machine's gcc
    compiles them and supplies its startup files and static libraries; hld links
    them here and they must run there like the machine's own `gcc -static` link."""
    work = WORK / "hosted"
    work.mkdir(parents=True, exist_ok=True)
    sources = sorted((SOURCES / "hosted").glob("*.c"))
    remote = "/tmp/hld-check-hosted"
    script = [f"rm -rf {remote} && mkdir -p {remote} && cd {remote}",
              "L=$(dirname $(gcc -print-file-name=crt1.o)) && G=$(dirname $(gcc -print-libgcc-file-name))",
              "cp $L/crt1.o $L/crti.o $L/crtn.o $L/libc.a $G/crtbeginT.o $G/crtend.o $G/libgcc.a $G/libgcc_eh.a ."]
    for source in sources:
        for level in ("-O0", "-O2"):
            script.append(f"gcc {level} -fcommon -c {source} -o {source.stem}{level}.o && gcc -static {source.stem}{level}.o -o {source.stem}{level}-ref")
    script.append("tar cf - *.o *.a")
    packed = must(host(["limactl", "shell", machine, "sh", "-c", " && ".join(script)]), "compiling on the Linux machine")
    must(host(["tar", "xf", "-", "-C", work], input=packed.stdout), "unpacking the Linux objects")
    count = 0
    for source in sources:
        for level in ("-O0", "-O2"):
            program = work / f"{source.stem}{level}-hld"
            must(host([hld, "-static", "-o", program, work / "crt1.o", work / "crti.o", work / "crtbeginT.o",
                       work / f"{source.stem}{level}.o", work / "libgcc.a", work / "libgcc_eh.a", work / "libc.a",
                       work / "crtend.o", work / "crtn.o"]), f"hld {source.name} {level}")
            check_structure(program)
            inputs = [work / "crt1.o", work / "crti.o", work / "crtbeginT.o", work / f"{source.stem}{level}.o",
                      work / "libgcc.a", work / "libgcc_eh.a", work / "libc.a", work / "crtend.o", work / "crtn.o"]
            images = []
            for threads in (1, 2, 8):
                threaded = work / f"{source.stem}{level}-hld-{threads}"
                must(host([hld, f"--threads={threads}", "--build-id", "-z", "relro", "-o", threaded, *inputs]), f"hld --threads={threads}")
                images.append(threaded.read_bytes())
            expect(images[0] == images[1] == images[2], f"{source.name} {level}: output differs with the number of threads")
            results = []
            for command in (f"{remote}/{source.stem}{level}-ref", str(program)):
                done = host(["limactl", "shell", machine, "sh", "-c", command])
                results.append((done.returncode, done.stdout, done.stderr))
            expect(results[0] == results[1], f"{source.name} {level}: hld and gcc -static programs differ: {results}")
            expect(results[0][0] == 67, f"{source.name} {level}: expected exit 67, got {results[0]}")
            count += 1
    return count

def build_on_machine(machine, remote):
    """Build hld with the Linux guest's installed compiler, if available."""
    build = (f'compiler=$(command -v yugoc) || exit 67; rm -rf {remote} && mkdir -p {remote}/lib {remote}/tools {remote}/bin && cd {remote} && '
             f"cp -r {ROOT}/lib/hld lib/ && cp -r {ROOT}/tools/hld tools/ && rm -rf lib/hld/build tools/hld/build && cd tools/hld && "
             f'YUGO_CACHE={remote}/cache "$compiler" build --release --overflow-checks=on --borrow-check=on >{remote}/build.log 2>&1 && '
             f"ln -sf {remote}/tools/hld/build/release/hld_tool {remote}/bin/ld")
    built = host(["limactl", "shell", machine, "sh", "-c", build], timeout=600)
    if built.returncode == 67:
        return False
    must(built, "building hld on the Linux machine")
    return True

def check_driven(machine):
    """hld is built on the Linux machine from this source and gcc and g++ run it as
    their linker (`-B`), with the options they choose themselves, which include
    the Cortex-A53 erratum 843419 workaround."""
    remote = "/tmp/hld-check-driven"
    if not build_on_machine(machine, remote):
        return None
    count = 0
    collect = "-ffunction-sections -fdata-sections -Wl,--gc-sections"
    programs = [(source, link, name) for source in sorted((SOURCES / "hosted").glob("*.c*"))
                for link, name in (("-static", "static"), ("", "dynamic"), ("-static-pie", "static-pie"),
                                   (f"-static {collect}", "static-gc"), (collect, "dynamic-gc"),
                                   ("-Wl,-z,pack-relative-relocs", "relr"))]
    programs += [(SOURCES / "dynamic/ntoma.c", "-rdynamic", "rdynamic"),
                 (SOURCES / "dynamic/kwahu.c", "-fno-PIE -no-pie", "fixed")]
    for source, link, name in programs:
        driver = "g++" if source.suffix == ".cpp" else "gcc"
        for level in ("-O0", "-O2"):
            stem = f"{remote}/{source.stem}{level}-{name}"
            script = (f"{driver} {level} -fcommon {link} {source} -o {stem}-ref -lm && "
                      f"{driver} {level} -fcommon {link} -B {remote}/bin {source} -o {stem}-hld -lm && "
                      f"{stem}-ref > {stem}-ref.out; echo $? >> {stem}-ref.out; {stem}-hld > {stem}-hld.out; echo $? >> {stem}-hld.out; "
                      f"cmp {stem}-ref.out {stem}-hld.out && tail -1 {stem}-hld.out")
            done = must(host(["limactl", "shell", machine, "sh", "-c", script]), f"{driver} {level} {link} {source.name} with hld")
            expect(done.stdout.strip() == b"67", f"{source.name} {level} {link}: expected exit 67, got {done.stdout!r}")
            if not name.startswith("static"):
                image = must(host(["limactl", "shell", machine, "cat", f"{stem}-hld"]), "fetching a dynamic output").stdout
                check_dynamic(image, f"{source.name} {level} {link}")
                said = host(["limactl", "shell", machine, "sh", "-c", f"readelf -W -a --dyn-syms {stem}-hld 2>&1 >/dev/null"]).stdout
                expect(not said.strip(), f"{source.name} {level}: readelf complains: {said[:500]!r}")
            count += 1
    for source in sorted((SOURCES / "hosted").glob("*.c*")):
        driver = "g++" if source.suffix == ".cpp" else "gcc"
        for level in ("-O0", "-O2"):
            stem = f"{remote}/{source.stem}{level}"
            script = (f"{driver} {level} -fcommon -ffunction-sections -Wl,--icf=all -B {remote}/bin {source} -o {stem}-icf-hld -lm && "
                      f"{stem}-icf-hld > {stem}-icf-hld.out; echo $? >> {stem}-icf-hld.out; "
                      f"cmp {stem}-dynamic-ref.out {stem}-icf-hld.out && tail -1 {stem}-icf-hld.out")
            done = must(host(["limactl", "shell", machine, "sh", "-c", script]), f"{driver} {level} --icf=all {source.name} with hld")
            expect(done.stdout.strip() == b"67", f"{source.name} {level} --icf=all: expected exit 67, got {done.stdout!r}")
            count += 1
    for source in sorted((SOURCES / "hosted").glob("*.c*")):
        for level in ("-O0", "-O2"):
            for kind in ("static-gc", "dynamic-gc"):
                stem = f"{remote}/{source.stem}{level}-{kind}"
                names = []
                for linker in ("ref", "hld"):
                    listed = must(host(["limactl", "shell", machine, "nm", "-f", "sysv", "--defined-only", f"{stem}-{linker}"]),
                                  "listing symbols").stdout
                    kept = set()
                    for line in listed.splitlines():
                        fields = [field.strip() for field in line.split(b"|")]
                        if len(fields) >= 4 and fields[3] in (b"FUNC", b"<OS specific>: 10") and not fields[0].startswith(b"e843419@"):
                            kept.add(fields[0])
                    names.append(kept)
                expect(names[0] == names[1], f"{source.name} {level} {kind}: functions kept differ from GNU ld's: "
                       f"only GNU ld {sorted(names[0] - names[1])[:8]}, only hld {sorted(names[1] - names[0])[:8]}")
    far = SOURCES / "far"
    for link, name in (("-static", "static"), ("", "dynamic")):
        stem = f"{remote}/far-{name}"
        script = (f"gcc -O2 {link} -B {remote}/bin {far}/near.c {far}/filler.s {far}/far.c -o {stem}-hld && "
                  f"{{ {stem}-hld; echo $?; }}; rm -f {stem}-hld")
        done = must(host(["limactl", "shell", machine, "sh", "-c", script]), f"far branches ({name}) with hld")
        expect(done.stdout == b"kumasi 67\n67\n", f"far branches ({name}): {done.stdout!r}")
        count += 1
    shared = SOURCES / "shared"
    script = (f"cd {remote} && rm -rf so && mkdir -p so/hld so/ref && "
              f"gcc -O2 -fPIC -shared {shared}/adwini.c -Wl,-soname,libadwini.so.1 -B {remote}/bin -o so/hld/libadwini.so.1 && "
              f"gcc -O2 -fPIC -shared {shared}/adwini.c -Wl,-soname,libadwini.so.1 -o so/ref/libadwini.so.1 && "
              f"for lib in ref hld; do for prog in ref hld; do b=''; [ $prog = hld ] && b='-B {remote}/bin'; "
              f"gcc -O2 {shared}/kente.c -Lso/$lib -l:libadwini.so.1 $b -o so/kente-$lib-$prog || exit 1; "
              f"LD_LIBRARY_PATH=so/$lib ./so/kente-$lib-$prog > so/out-$lib-$prog; echo $? >> so/out-$lib-$prog; done; done && "
              f"cat so/out-*")
    ran = must(host(["limactl", "shell", machine, "sh", "-c", script]), "shared library links")
    expect(ran.stdout == b"67 75 kente akoben 2 2 67\n67\n" * 4, f"shared library programs differ: {ran.stdout!r}")
    library = must(host(["limactl", "shell", machine, "cat", f"{remote}/so/hld/libadwini.so.1"]), "fetching the shared library").stdout
    check_dynamic(library, "libadwini.so.1")
    said = host(["limactl", "shell", machine, "sh", "-c", f"readelf -W -a --dyn-syms {remote}/so/hld/libadwini.so.1 2>&1 >/dev/null"]).stdout
    expect(not said.strip(), f"libadwini.so.1: readelf complains: {said[:500]!r}")
    count += 1
    zlib = ROOT / "build/corpus/zlib-1.3.1"
    if zlib.exists():
        script = (f"rm -rf {remote}/zlib {remote}/zlib-ref && cp -r {zlib} {remote}/zlib && cp -r {zlib} {remote}/zlib-ref && "
                  f"cd {remote}/zlib && CC='gcc -B {remote}/bin' ./configure >/dev/null && make -j4 >/dev/null && make test && "
                  f"cd {remote}/zlib-ref && ./configure >/dev/null && make -j4 libz.so.1.3.1 >/dev/null && "
                  f"for d in {remote}/zlib {remote}/zlib-ref; do readelf --dyn-syms -W $d/libz.so.1.3.1 | "
                  f"awk '$7 != \"UND\" && $7 != \"ABS\" && $4 != \"SECTION\" && NR > 3 {{print $8, $5}}' | sort > $d/exports; done && "
                  f"cmp {remote}/zlib/exports {remote}/zlib-ref/exports && wc -l < {remote}/zlib/exports")
        built = must(host(["limactl", "shell", machine, "sh", "-c", script], timeout=900), "zlib with hld")
        said = built.stdout.decode(errors="replace")
        expect(said.count("test OK") == 3, f"zlib's tests did not all pass: {said[-800:]!r}")
        expect(int(said.split()[-1]) > 80, f"zlib's shared library offers too few symbols: {said[-200:]!r}")
        count += 1
    warned = host(["limactl", "shell", machine, "sh", "-c",
                   f"gcc -static -B {remote}/bin {SOURCES}/warned/abusua.c -o {remote}/abusua 2>&1; {remote}/abusua; echo exit $?"])
    said = warned.stdout.decode(errors="replace")
    expect("hld: warning: " in said and "getpwnam" in said and "statically linked applications" in said,
           f"the C library's warning about getpwnam was not given: {said!r}")
    expect("abusua 1\nexit 67" in said, f"the warned program did not run: {said!r}")
    ran = host(["limactl", "shell", machine, "bash", f"{SOURCES}/options/options.sh", f"{remote}/bin", f"{remote}/options"])
    said = ran.stdout.decode(errors="replace")
    expect("options: 25 ok, 0 failed" in said, f"option checks: {said[-1500:]!r}")
    count += 1
    ran = host(["limactl", "shell", machine, "bash", f"{SOURCES}/tls/tls.sh", f"{remote}/bin", f"{remote}/tls"])
    said = ran.stdout.decode(errors="replace")
    expect("tls: 24 ok, 0 failed" in said, f"thread-local checks: {said[-1500:]!r}")
    count += 1
    plain = host(["limactl", "shell", machine, "sh", "-c",
                  f"gcc -static -B {remote}/bin -Wl,--no-fix-cortex-a53-843419 -fcommon {SOURCES}/hosted/odwira.c -o {remote}/odwira-nofix && "
                  f"{remote}/odwira-nofix > /dev/null; echo exit $?"])
    expect(b"exit 67" in plain.stdout, f"link without the erratum workaround failed: {plain.stdout!r} {plain.stderr!r}")
    return count

def check_cross(machine):
    """The same hld (an AArch64 program) links for x86-64: programs compiled by the
    x86_64-linux-gnu cross gcc and g++, run under qemu's user-mode emulation, must
    behave as their GNU ld links do; and the option and thread-local checks pass
    for x86-64 too (tests/link/cross/x86_64.sh). None if the machine lacks the
    cross tools or qemu. check_driven has built hld there."""
    remote = "/tmp/hld-check-driven"
    probe = host(["limactl", "shell", machine, "bash", f"{SOURCES}/cross/x86_64.sh", "--probe"])
    if probe.returncode == 3:
        return None
    must(probe, "the x86-64 cross tools")
    count = 0
    collect = "-ffunction-sections -fdata-sections -Wl,--gc-sections"
    run = "qemu-x86_64 -L /usr/x86_64-linux-gnu"
    for source in sorted((SOURCES / "hosted").glob("*.c*")):
        driver = "x86_64-linux-gnu-g++" if source.suffix == ".cpp" else "x86_64-linux-gnu-gcc"
        for link, name in (("-static", "static"), ("", "dynamic"), ("-static-pie", "static-pie"), (f"-static {collect}", "static-gc"), (collect, "dynamic-gc"),
                           ("-Wl,-z,pack-relative-relocs", "relr"), ("-fno-PIE -no-pie", "fixed"), ("-Wl,-z,lazy", "lazy"),
                           ("-ffunction-sections -Wl,--icf=all", "icf")):
            for level in ("-O0", "-O2"):
                stem = f"{remote}/x86-{source.stem}{level}-{name}"
                script = (f"{driver} {level} -fcommon {link.replace('-Wl,--icf=all', '')} {source} -o {stem}-ref -lm && "
                          f"{driver} {level} -fcommon {link} -B {remote}/bin {source} -o {stem}-hld -lm && "
                          f"{run} {stem}-ref > {stem}-ref.out; echo $? >> {stem}-ref.out; {run} {stem}-hld > {stem}-hld.out; echo $? >> {stem}-hld.out; "
                          f"cmp {stem}-ref.out {stem}-hld.out && tail -1 {stem}-hld.out && file -b {stem}-hld")
                done = must(host(["limactl", "shell", machine, "sh", "-c", script]), f"x86-64 {driver} {level} {link} {source.name} with hld")
                said = done.stdout.decode(errors="replace")
                expect(said.startswith("67\n") and "x86-64" in said, f"x86-64 {source.name} {level} {link}: expected exit 67 of an x86-64 program, got {said!r}")
                if not name.startswith("static"):
                    image = must(host(["limactl", "shell", machine, "cat", f"{stem}-hld"]), "fetching a dynamic output").stdout
                    check_dynamic(image, f"x86-64 {source.name} {level} {link}")
                    complaint = host(["limactl", "shell", machine, "sh", "-c", f"readelf -W -a --dyn-syms {stem}-hld 2>&1 >/dev/null"]).stdout
                    expect(not complaint.strip(), f"x86-64 {source.name} {level}: readelf complains: {complaint[:500]!r}")
                count += 1
    for script, summary in (("options/options.sh", "options: 25 ok, 0 failed"), ("tls/tls.sh", "tls: 24 ok, 0 failed"),
                            ("cross/x86_64_own.sh", "x86-64: 4 ok, 0 failed")):
        ran = host(["limactl", "shell", machine, "bash", f"{SOURCES}/cross/x86_64.sh", f"{SOURCES}/{script}", f"{remote}/bin", f"{remote}/x86-{Path(script).stem}"],
                   timeout=900)
        said = ran.stdout.decode(errors="replace")
        expect(summary in said, f"x86-64 {script}: {said[-1500:]!r}")
        count += 1
    return count

def check_dynamic(data, what):
    """A dynamically linked executable's dynamic structures agree with each other:
    program headers in the order the kernel and dynamic linker need, a .dynamic
    whose addresses lie in loaded segments, relocations that land in writable
    memory and name real symbols, symbol versions that are defined, and a GNU hash
    table through which every exported symbol is found."""
    kind = struct.unpack_from("<H", data, 16)[0]
    phoff, shoff = struct.unpack_from("<QQ", data, 32)
    phnum, shnum = struct.unpack_from("<H", data, 56)[0], struct.unpack_from("<H", data, 60)[0]
    headers = [struct.unpack_from("<IIQQQQQQ", data, phoff + i * 56) for i in range(phnum)]
    types = [h[0] for h in headers]
    library = 3 not in types
    expect(library or (types[0] == 6 and types[1] == 3), f"{what}: PHDR and INTERP do not come first")
    expect(not library or 6 not in types, f"{what}: a shared library has a PHDR segment")
    loads = [h for h in headers if h[0] == 1]
    def offset_of(address, size=1, writable=False, in_file=True):
        for h in loads:
            if h[3] <= address and address + size <= h[3] + (h[5] if in_file else h[6]) and (not writable or h[1] & 2):
                return h[2] + address - h[3]
        raise RuntimeError(f"{what}: address {address:#x} is not in a{' writable' if writable else ''} loaded segment")
    dynamic = [h for h in headers if h[0] == 2]
    expect(len(dynamic) == 1, f"{what}: no single DYNAMIC segment")
    tags = {}
    needed = []
    at = dynamic[0][2]
    while True:
        tag, value = struct.unpack_from("<QQ", data, at)
        at += 16
        if tag == 0:
            break
        if tag == 1:
            needed.append(value)
        else:
            tags[tag] = value
    strings = data[offset_of(tags[5], tags[10]):offset_of(tags[5], tags[10]) + tags[10]]
    expect(needed and all(n < len(strings) for n in needed), f"{what}: needed library names are not in .dynstr")
    expect(library or kind != 3 or tags.get(0x6ffffffb, 0) & 0x08000000, f"{what}: a position-independent executable does not say so")
    expect(not library or (14 in tags and tags[14] < len(strings)), f"{what}: a shared library has no SONAME")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * 64) for i in range(shnum)]
    dynsym = [x for x in sections if x[1] == 11]
    expect(len(dynsym) == 1 and dynsym[0][3] == tags[6], f"{what}: .dynsym and DT_SYMTAB disagree")
    count = dynsym[0][5] // 24
    symbols = [struct.unpack_from("<IBBHQQ", data, offset_of(tags[6]) + i * 24) for i in range(count)]
    def name(i):
        start = symbols[i][0]
        return strings[start:strings.index(b"\0", start)]
    machine = struct.unpack_from("<H", data, 18)[0]
    known, relative = (257, 1024, 1025, 1026, 1027, 1028, 1029, 1030, 1031, 1032), (1027, 1032)
    if machine == 62:
        known, relative = (1, 5, 6, 7, 8, 16, 17, 18, 36, 37), (8, 37)
    for table, size in ((tags.get(7), tags.get(8, 0)), (tags.get(23), tags.get(2, 0))):
        if table is None:
            continue
        for k in range(size // 24):
            place, info, addend = struct.unpack_from("<QQQ", data, offset_of(table) + k * 24)
            offset_of(place, 8, writable=True, in_file=False)
            expect((info & 0xffffffff) in known, f"{what}: unexpected dynamic relocation {info & 0xffffffff}")
            expect(info >> 32 < count, f"{what}: relocation names symbol {info >> 32} of {count}")
            if info & 0xffffffff in relative:
                offset_of(addend, 0, in_file=False)
    if 36 in tags:
        expect(tags.get(37) == 8 and tags.get(35, 0) % 8 == 0, f"{what}: malformed DT_RELRSZ or DT_RELRENT")
        table = offset_of(tags[36], tags[35])
        following = 0
        places = []
        for k in range(tags[35] // 8):
            word = struct.unpack_from("<Q", data, table + k * 8)[0]
            if word & 1 == 0:
                places.append(word)
                following = word + 8
            else:
                places.extend(following + (bit - 1) * 8 for bit in range(1, 64) if word >> bit & 1)
                following += 63 * 8
        expect(places == sorted(set(places)), f"{what}: packed relocations out of order or repeated")
        for place in places:
            offset_of(place, 8, writable=True, in_file=False)
    known = {0, 1}
    needed_versions = []
    if 0x6ffffffe in tags:
        at = offset_of(tags[0x6ffffffe])
        for _ in range(tags[0x6fffffff]):
            version, entries, file, aux, following = struct.unpack_from("<HHIII", data, at)
            expect(version == 1 and file < len(strings), f"{what}: malformed version need")
            inner = at + aux
            for _ in range(entries):
                hash_value, flags, other, vname, step = struct.unpack_from("<IHHII", data, inner)
                known.add(other)
                needed_versions.append(strings[vname:strings.index(b"\0", vname)])
                inner += step
            at += following
    expect(36 not in tags or b"GLIBC_ABI_DT_RELR" in needed_versions, f"{what}: DT_RELR without a GLIBC_ABI_DT_RELR version need")
    versions = struct.unpack_from(f"<{count}H", data, offset_of(tags[0x6ffffff0]))
    expect(all(v & 0x7fff in known for v in versions), f"{what}: a symbol has a version that is not defined")
    at = offset_of(tags[0x6ffffef5])
    buckets, first, words, shift = struct.unpack_from("<IIII", data, at)
    bloom = struct.unpack_from(f"<{words}Q", data, at + 16)
    bucket = struct.unpack_from(f"<{buckets}I", data, at + 16 + words * 8)
    chains = at + 16 + words * 8 + buckets * 4
    for i in range(first, count):
        h = 5381
        for c in name(i):
            h = (h * 33 + c) & 0xffffffff
        word = bloom[(h // 64) % words]
        expect(word >> (h % 64) & 1 and word >> ((h >> shift) % 64) & 1, f"{what}: {name(i)!r} is missing from the Bloom filter")
        j = bucket[h % buckets]
        expect(j >= first, f"{what}: the bucket of {name(i)!r} is empty")
        while True:
            chained = struct.unpack_from("<I", data, chains + (j - first) * 4)[0]
            if j == i:
                expect(chained | 1 == h | 1, f"{what}: the chain hash of {name(i)!r} is wrong")
                break
            expect(not chained & 1, f"{what}: {name(i)!r} is not in its bucket's chain")
            j += 1
    return len(needed)

def refuses(hld, arguments, status, text, what):
    result = host([hld, *arguments])
    said = result.stderr.decode(errors="replace")
    expect(result.returncode == status and text in said and not result.stdout,
           f"{what}: expected exit {status} and {text!r}, got exit {result.returncode}: {said!r}")

def check_name_limit(hld):
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        obj = Path(directory) / "kumkapi.o"
        out = Path(directory) / "ankara.o"
        limit = 1 << 32
        reference = None
        for size, length in ((192, 0), (limit, 1), (limit, 0), (limit + 1, 0)):
            with obj.open("wb") as f:
                f.write(struct.pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 183, 1,
                                    0, 0, 64, 0, 64, 0, 0, 64, 2, 1))
                f.write(bytes(64))
                f.write(struct.pack("<IIQQQQIIQQ", 0, 3, 0, 0, size - length, length, 0, 0, 1, 0))
                f.truncate(size)
            args = ["-r", obj, "-o", out]
            if size > limit:
                refuses(hld, args, 1, "error[H0502]", "input larger than 4 GiB")
                expect(not out.exists(), "oversized input produced an object")
                continue
            must(host([hld, *args]), f"section name table at {size - length}")
            data = out.read_bytes()
            if reference is None:
                reference = data
            expect(data == reference, "empty names changed with the offset of the name table")
            out.unlink()

def check_debug_fields(actual, rows, count, word, half, prefix, what):
    # Replay the fields in input order, including the overlap case.
    # Compare every byte of .debug_info, including all untouched gaps.
    entry, _, shoff = struct.unpack_from("<QQQ", actual, 24)
    stride, number, strings = struct.unpack_from("<HHH", actual, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", actual, shoff + i * stride)
                for i in range(number)]
    offset, length = sections[strings][4:6]
    names_out = actual[offset:offset + length]
    debug = [sh for sh in sections if names_out.startswith(b".debug_info\0", sh[0])]
    expect(len(debug) == 1, f"{what} missing or duplicate .debug_info")
    offset, length = debug[0][4:6]
    string = actual.index(b"Adenta\0")
    owner = [sh for sh in sections if sh[1] == 1 and sh[4] <= string < sh[4] + sh[5]]
    expect(len(owner) == 1, f"{what} missing or ambiguous merged string")
    merged = owner[0][3] + string - owner[0][4]
    expected = bytearray(prefix + b"\x67" * (112 * count))
    for at, kind, symbol, addend in struct.iter_unpack("<QIIq", rows):
        expect(symbol in (1, 2, 9) and kind in (word, half), f"{what} invalid fixture")
        if symbol == 2:
            address = merged - (7 if addend >= 7 else 0)
        else:
            address = entry + (4 if symbol == 1 else 0)
        struct.pack_into("<Q" if kind == word else "<I", expected, len(prefix) + at, address + addend)
    expect(actual[offset:offset + length] == expected, f"{what} debug fields or padding")

def check_parallel_copy(hld):
    """A single large object with mixed-width fields, gaps and a short last batch."""
    obj, out = WORK / "fields.o", WORK / "fields"
    boundary = 16384
    count = 2 * boundary + 1
    for machine, word, half in ((62, 1, 10), (183, 257, 258)):
        data = bytearray(64)
        headers = [bytes(64)]
        names = bytearray(b"\0")

        def section(name, kind, contents, flags=0, link=0, info=0, entry=0):
            index = len(names)
            names.extend(name + b"\0")
            headers.append(struct.pack("<IIQQQQIIQQ", index, kind, flags, 0, len(data), len(contents),
                                       link, info, 1, entry))
            data.extend(contents)

        section(b".text", 1, bytes(8), flags=6)
        prefix = b"Kumasi\0"
        section(b".debug_info", 1, prefix)
        section(b".debug_info", 1, b"\x67" * (112 * count))
        table = len(data)
        def relocation(i):
            symbol, addend = (1 if i % 4 < 2 else 9), (-i if i % 3 else i)
            if i % 8 >= 4:
                symbol, addend = 2, (-1, 6, 7, 10, 14, 16)[i % 6]
            return struct.pack("<QIIq", i * 112 + 3, half if i % 2 else word, symbol, addend)

        relocs = b"".join(relocation(i) for i in range(count))
        section(b".rela.debug_info", 4, relocs, link=5, info=3, entry=24)
        local = struct.pack("<IBBHQQ", 0, 0x02, 0, 1, 4, 4)
        start = struct.pack("<IBBHQQ", 1, 0x12, 0, 1, 0, 4)
        strings = struct.pack("<IBBHQQ", 0, 3, 0, 7, 0, 0)
        section(b".symtab", 2, bytes(24) + local + strings + local * 6 + start, link=6, info=9, entry=24)
        section(b".strtab", 3, b"\0_start\0")
        section(b".rodata.str1.1", 1, b"Adenta\0Adenta\0", flags=0x32, entry=1)
        for i in range(1024):
            section(b".rodata", 1, struct.pack("<I", i), flags=2)
        section(b".rodata.str1.1", 1, b"Adenta\0Osu\0", flags=0x32, entry=1)
        section(b".shstrtab", 3, names)
        struct.pack_into("<16sHHIQQQIHHHHHH", data, 0, b"\x7fELF\x02\x01\x01", 1, machine, 1, 0, 0,
                         len(data), 0, 64, 0, 0, 64, len(headers), len(headers) - 1)
        data.extend(b"".join(headers))
        for case in ("ordered", "overlap", "errors"):
            if case == "overlap":
                # The previous four-byte field overlaps the first write of the next batch.
                struct.pack_into("<Q", data, table + boundary * 24, (boundary - 1) * 112 + 5)
            if case == "errors":
                data[table:table + len(relocs)] = relocs
                struct.pack_into("<q", data, table + 24 + 16, 1 << 40)
                struct.pack_into("<I", data, table + boundary * 24 + 12, 67)
            obj.write_bytes(data)
            for threads in (1, 2, 4):
                out.unlink(missing_ok=True)
                what = f"machine {machine}, {case}, {threads} threads"
                result = host([hld, f"--threads={threads}", "--build-id", "--emit-relocs", "-o", out, obj])
                if case == "errors":
                    expect(result.returncode == 1 and not out.exists() and
                           b"does not fit" in result.stderr and b"outside the symbol table" in result.stderr, what)
                    actual = result.stderr
                else:
                    must(result, what)
                    actual = out.read_bytes()
                    expect(actual.count(b"Adenta\0") == 1 and b"Osu\0" in actual, f"{what} merged strings")
                    if threads == 1:
                        rows = memoryview(data)[table:table + len(relocs)]
                        check_debug_fields(actual, rows, count, word, half, prefix, what)
                if threads == 1:
                    reference = actual
                else:
                    expect(actual == reference, f"{what} differs from one thread")

def main():
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    hld, hlcc = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    machine = find_machine(sys.argv[3] if len(sys.argv) == 4 else "default")
    lld = shutil.which("ld.lld")
    WORK.mkdir(parents=True, exist_ok=True)
    check_name_limit(hld)
    check_parallel_copy(hld)
    target = ["cc", "--target=aarch64-linux-gnu", "-ffreestanding", "-c"]
    start = WORK / "start.o"
    must(host([hlcc, *target, SOURCES / "static/start.s", "-o", start]), "hlcc start.s")
    ran = 0
    for level in ("-O0", "-O2"):
        main_object, table_object = WORK / f"akwaaba{level}.o", WORK / f"kente{level}.o"
        must(host([hlcc, *target, level, "-fno-pic", SOURCES / "static/akwaaba.c", "-o", main_object]), f"hlcc akwaaba.c {level}")
        must(host([hlcc, *target, level, "-fPIC", SOURCES / "static/kente.c", "-o", table_object]), f"hlcc kente.c {level}")
        objects = [start, main_object, table_object]
        linked = WORK / f"akwaaba{level}-hld"
        must(host([hld, "-static", "-o", linked, *objects]), f"hld {level}")
        first = check_structure(linked)
        again = WORK / f"akwaaba{level}-hld-again"
        must(host([hld, "-o", again, "-e", "_start", *objects]), f"hld {level} again")
        expect(again.read_bytes() == first, f"{level}: linking twice gave different files")
        archive = WORK / f"libkente{level}.a"
        write_archive(archive, [("unused.o", main_object), ("kente.o", table_object), ("start.o", start)])
        from_archive = WORK / f"akwaaba{level}-hld-archive"
        must(host([hld, "-o", from_archive, main_object, archive]), f"hld {level} with an archive")
        check_structure(from_archive)
        programs = [linked, from_archive]
        if lld and machine:
            reference = WORK / f"akwaaba{level}-lld"
            must(host([lld, "-o", reference, *objects]), f"ld.lld {level}")
            outputs = []
            for program in (reference, *programs):
                done = host(["limactl", "shell", machine, "sh", "-c", str(program)])
                outputs.append((done.returncode, done.stdout))
            expect(all(o == outputs[0] for o in outputs), f"{level}: hld and ld.lld programs differ: {outputs}")
            expect(outputs[0] == (67, b"akwaaba 134 127\n"), f"{level}: unexpected result {outputs[0]}")
            ran += len(programs)
    hosted = check_hosted(hld, machine) if machine else 0
    driven = check_driven(machine) if machine else None
    crossed = check_cross(machine) if driven is not None else None
    objects = [start, WORK / "akwaaba-O0.o", WORK / "kente-O0.o"]
    out = WORK / "refused"
    refuses(hld, ["--frobnicate", *objects], 2, "error[H0302]: unknown option: '--frobnicate'", "unknown option")
    refuses(hld, ["-o"], 2, "error[H0302]: option needs a value: '-o'", "missing value")
    refuses(hld, [], 2, "usage: hld", "no inputs")
    refuses(hld, ["-o", out, start, objects[1]], 1, "error[H0504]: " + str(objects[1]) + ": symbol is not defined: 'kente_total'", "undefined symbol")
    refuses(hld, ["-o", out, *objects, objects[2]], 1, "error[H0503]: " + str(objects[2]) + ": symbol is defined more than once: 'kente_total'", "duplicate symbol")
    refuses(hld, ["-o", out, "-e", "kumasi", *objects], 0,
            "warning: entry symbol 'kumasi' is not defined; the output starts at the beginning of its code", "missing entry")
    expect(out.exists(), "a link with only a warning wrote no output file")
    out.unlink()
    refuses(hld, ["-o", out, "-e", "kumasi", "--fatal-warnings", *objects], 1, "error[H0507]: warnings are errors (--fatal-warnings)",
            "missing entry with --fatal-warnings")
    refuses(hld, ["-o", out, *objects, "--require-defined", "bolga"], 1,
            "error[H0504]: --require-defined: symbol is not defined: 'bolga'", "--require-defined of a name nothing defines")
    refuses(hld, ["-o", out, SOURCES / "static/kente.c"], 1, "error[H0501]: " + str(SOURCES / "static/kente.c") + ": linker script command", "source file as input")
    refuses(hld, ["-o", out, *objects, "-lkente"], 1, "error[H0500]: kente: library is not in any -L directory", "missing library")
    with_library = WORK / "akwaaba-library"
    must(host([hld, "-o", with_library, "--build-id", "-z", "relro", WORK / "akwaaba-O0.o", "-L", WORK, "-lkente-O0"]), "hld with -l")
    check_structure(with_library)
    plain = WORK / "akwaaba-plain"
    must(host([hld, "-o", plain, WORK / "akwaaba-O0.o", "-L", WORK, "-lkente-O0"]), "hld with -l, plain")
    osu = WORK / "osu"
    osu.mkdir(exist_ok=True)
    shutil.copyfile(WORK / "akwaaba-O0.o", osu / "akwaaba-beside.o")
    (osu / "inputs.ld").write_text(f'INPUT(akwaaba-beside.o)\nGROUP("{WORK / "libkente-O0.a"}")\n')
    (osu / "rooted.ld").write_text("INPUT(akwaaba-beside.o =/libkente-O0.a)\n")
    for label, arguments in (("beside the script and quoted", [osu / "inputs.ld"]),
                             ("in a script given with -T", ["-T", osu / "inputs.ld"]),
                             ("in the sysroot by =", ["--sysroot", WORK, osu / "rooted.ld"]),
                             ("-L= in the sysroot", ["--sysroot", WORK, osu / "akwaaba-beside.o", "-L=/", "-lkente-O0"])):
        found = WORK / "akwaaba-found"
        must(host([hld, "-o", found, *arguments]), f"hld with inputs {label}")
        expect(found.read_bytes() == plain.read_bytes(), f"inputs {label}: the output differs from the plain link's")
    refuses(hld, ["-o", out, osu / "rooted.ld"], 1, "error[H0500]: =/libkente-O0.a: file named by a linker script is not found",
            "=NAME without --sysroot")
    refuses(hld, ["-o", out, WORK / "absent.o"], 1, "error[H0500]: " + str(WORK / "absent.o") + ": file cannot be read", "missing file")
    expect(not out.exists(), "a refused link wrote an output file")
    if ran:
        print(f"PASS: structure, determinism, refusals; {ran} programs run on Linux like their ld.lld links; "
              f"{hosted} statically linked C library programs run like their gcc -static links; "
              + (f"{driven} programs and shared libraries (zlib's build among them) linked by hld built on Linux and driven by gcc and g++" if driven is not None
                 else "SKIP gcc-driven links (no yugoc on the machine’s PATH)")
              + (f"; {crossed} x86-64 links by the same hld, run under qemu like their GNU ld links" if crossed is not None
                 else "; SKIP x86-64 links (needs the gcc-driven links, the x86_64-linux-gnu cross tools and qemu-x86_64 on the machine)"))
    else:
        print("PASS: structure, determinism, refusals; SKIP running (needs ld.lld and the Linux machine)")

if __name__ == "__main__":
    main()
