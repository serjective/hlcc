"""Replay a Darwin linker argument list on identical inputs. Run on an idle Mac."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


def rust_inputs(directory, compiler, flags, hld, *, cargo):
    """Capture Clang's actual Darwin arguments while rustc's temporary objects exist."""
    capture = directory / "ld64.capture"
    capture.write_text("""#!/usr/bin/env python3
import json, os, shutil, sys
from pathlib import Path

folder = Path(__file__).parent
args = sys.argv[1:]
inputs = []
out = args.index("-o")
for i, arg in enumerate(args):
    if i in (out, out + 1):
        continue
    if (arg.startswith("@") and not arg.startswith(("@rpath/", "@loader_path/", "@executable_path/"))) or arg == "-filelist":
        sys.exit("Rust benchmark requires direct linker arguments")
    if arg.endswith((".o", ".rlib")) or (i and args[i - 1] == "-exported_symbols_list"):
        saved = folder / (str(i) + "-" + Path(arg).name)
        # Cargo can pass hundreds of rlibs. Avoid duplicating a whole
        # dependency tree when the temporary directory is on this volume.
        try:
            os.link(Path(arg).resolve(), saved)
        except OSError:
            shutil.copyfile(arg, saved)
        arg = str(saved)
    inputs.append(arg)
(folder / "inputs.json").write_text(json.dumps(inputs))
tool = os.environ["BENCH_HLD"]
os.execv(tool, [tool, "--flavor=darwin", *args])
""")
    capture.chmod(0o700)
    env = dict(os.environ, BENCH_HLD=str(hld.resolve()))
    env.setdefault("MACOSX_DEPLOYMENT_TARGET", "14.0")
    driver = ["-C", "linker=clang", "-C", f"link-arg=--ld-path={capture}"]
    if cargo:
        command = [compiler, "rustc", *flags, "--", *driver]
    else:
        command = [compiler, *flags, *driver, "-o", directory / "rust-output"]
    subprocess.run(command, check=True, env=env, stdout=sys.stderr)
    record = directory / "inputs.json"
    if not record.exists():
        raise SystemExit("No Rust link captured. Check the selected binary and any linker overrides in RUSTFLAGS.")
    return json.loads(record.read_text())


def many_objects(directory):
    """Make 256 native objects, 131072 external functions and 393216 relocations."""
    def assemble(i):
        lines = [".text", ".subsections_via_symbols", ".p2align 2"]
        if i == 0:
            lines.extend([".globl _main", "_main:", "mov w0, #67", "ret"])
        for j in range(512):
            idx = i * 512 + j
            target = f"_f{idx - 1}" if idx else "_main"
            lines.extend([f".globl _f{idx}", f"_f{idx}:", "adrp x1, _foo@PAGE",
                          "add x1, x1, _foo@PAGEOFF", f"b {target}"])
        if i == 0:
            lines.extend([".data", ".globl _foo", "_foo: .quad 67"])
        obj = directory / f"{i}.o"
        subprocess.run(["clang", "-arch", "arm64", "-mmacosx-version-min=14.0", "-c",
                        "-x", "assembler", "-", "-o", obj], input="\n".join(lines) + "\n",
                       text=True, check=True)
        return str(obj)

    with ThreadPoolExecutor(max_workers=6) as executor:
        return list(executor.map(assemble, range(256)))


def measure(command, output):
    start = time.perf_counter_ns()
    process = subprocess.Popen(command)
    _, status, usage = os.wait4(process.pid, 0)
    process.returncode = os.waitstatus_to_exitcode(status)
    wall = (time.perf_counter_ns() - start) / 1e6
    if process.returncode:
        raise subprocess.CalledProcessError(process.returncode, command)
    return dict(ms=wall, cpu_ms=1000*(usage.ru_utime + usage.ru_stime),
                rss=usage.ru_maxrss, size=output.stat().st_size)


def round_order(tools, index):
    """Balance positions and preceding linkers with a Williams design."""
    names = list(tools)
    n = len(names)
    steps = [(i + 1) // 2 if i % 2 else -(i // 2) for i in range(n)]
    if n % 2:
        index, reverse = divmod(index, 2)
        if reverse:
            steps.reverse()
    return [names[(index + step) % n] for step in steps]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hld", type=Path)
    parser.add_argument("--baseline", type=Path, help="also measure a previous hld binary")
    parser.add_argument("--mold", type=Path, help="path to ld64.mold (also detected on PATH)")
    parser.add_argument("--wild", type=Path, help="path to Wild built with Mach-O support")
    parser.add_argument("--rounds", type=int, default=15)
    parser.add_argument("--threads", default="1,2,4,8")
    parser.add_argument("--scaling-only", action="store_true",
                        help="only run the selected hld thread counts, checking byte identity")
    parser.add_argument("--many-objects", action="store_true",
                        help="prepend 256 generated objects to the supplied Darwin arguments")
    rust = parser.add_mutually_exclusive_group()
    rust.add_argument("--rustc", metavar="COMPILER",
                      help="compile once, using rustc arguments after --, then time only the link")
    rust.add_argument("--cargo", metavar="CARGO",
                      help="use cargo rustc with arguments after -- and time the selected binary's link")
    parser.add_argument("--verify-exit", type=int,
                        help="also run the first image from each linker and check its exit status")
    parser.add_argument("--check", action="store_true",
                        help="exit with failure if the default hld misses the per-workload time budget")
    parser.add_argument("link", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.link[:1] != ["--"] or "-o" in args.link or args.rounds < 1:
        parser.error("use -- followed by the Darwin link arguments without -o")
    if args.check and not args.hld:
        parser.error("--check requires --hld")
    if (args.rustc or args.cargo) and (not args.hld or args.many_objects):
        parser.error("Rust benchmarks require --hld and cannot be combined with --many-objects")
    if args.cargo and "--" in args.link[1:]:
        parser.error("pass Cargo options only, without a second --")
    tools = {}
    if args.scaling_only:
        if not args.hld or not any(args.threads.split(",")):
            parser.error("--scaling-only requires --hld and thread counts")
        if args.check or args.baseline or args.mold or args.wild:
            parser.error("--scaling-only cannot compare other linkers or check a budget")
    else:
        tools["apple"] = [subprocess.check_output(["xcrun", "-f", "ld"], text=True).strip()]
        tools["lld"] = [shutil.which("ld64.lld") or "ld64.lld"]
        # mold selects its Darwin command line by argv[0]. Preserve the symlink.
        if mold := args.mold or shutil.which("ld64.mold"):
            tools["mold"] = [str(Path(mold).absolute())]
        if args.wild:
            tools["wild"] = [str(args.wild.resolve()), "-flavor", "darwin"]
        if args.baseline:
            tools["baseline"] = [str(args.baseline.resolve()), "--flavor=darwin"]
    if args.hld:
        hld = [str(args.hld.resolve()), "--flavor=darwin"]
        if not args.scaling_only:
            tools["hld"] = hld
        for width in args.threads.split(","):
            if width:
                tools["hld-" + width] = hld + ["--threads=" + width]
    samples = {name: [] for name in tools}
    first = {}
    versions = {}
    for name, cmd in tools.items():
        option = "-v" if name in ("apple", "mold") else "--version"
        command = hld if name.startswith("hld-") else cmd
        versions[name] = subprocess.run([*command, option], text=True, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT).stdout
    expected = None
    digest = None
    with tempfile.TemporaryDirectory() as folder:
        objects = many_objects(Path(folder)) if args.many_objects else []
        link = args.link[1:]
        if args.rustc or args.cargo:
            link = rust_inputs(Path(folder), args.rustc or args.cargo, link, args.hld,
                               cargo=bool(args.cargo))
            if args.cargo:
                versions["cargo"] = subprocess.check_output([args.cargo, "-vV"], text=True)
            rustc = args.rustc or os.environ.get("RUSTC", "rustc")
            versions["rustc"] = subprocess.check_output([rustc, "-vV"], text=True)
        if "wild" in tools and "-dead_strip" in link:
            print("Wild's Mach-O port may ignore -dead_strip. Check output sizes and "
                  "dead stripping support before interpreting the timings.", file=sys.stderr)
        orders = [round_order(tools, i) for i in range(args.rounds)]
        for i, names in enumerate([list(tools), *orders]):
            for name in names:
                directory = "shared" if "-dylib" in link else name
                out = Path(folder) / directory / "program"
                out.parent.mkdir(exist_ok=True)
                result = measure([*tools[name], *objects, *link, "-o", str(out)], out)
                if i == 0:
                    first[name] = result
                    subprocess.run(["codesign", "--verify", "--strict", out], check=True)
                    if name == "hld" or name.startswith("hld-"):
                        with out.open("rb") as file:
                            sha = hashlib.sha256()
                            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                                sha.update(chunk)
                        if digest is not None and digest != sha.hexdigest():
                            raise RuntimeError(f"{name} output differs across thread counts")
                        digest = sha.hexdigest()
                    if args.verify_exit is not None:
                        p = subprocess.run([out], capture_output=True, timeout=120)
                        if p.returncode != args.verify_exit or (expected is not None and p.stdout != expected):
                            raise RuntimeError(f"{name} exit {p.returncode}, stdout {p.stdout[:256]!r}")
                        expected = p.stdout
                else:
                    samples[name].append(result)
    median = statistics.median
    times = {n: median(x["ms"] for x in rows) for n, rows in samples.items()}
    budget = None
    if not args.scaling_only:
        base = min(times["apple"], times["lld"])
        budget = base + max(0.1 * base, 1)
    speedup = times["hld-1"] / times["hld-8"] if {"hld-1", "hld-8"} <= times.keys() else None
    relative = {name: times["hld"] / times[name] for name in ("apple", "lld", "mold", "wild", "baseline")
                if "hld" in times and name in times}
    passed = times["hld"] <= budget if "hld" in times else None
    print(json.dumps(dict(host=platform.platform(), cpus=os.cpu_count(), tools=tools,
                          versions=versions, arguments=link, rustc_args=args.link[1:] if args.rustc else None,
                          cargo_args=args.link[1:] if args.cargo else None, generated=len(objects), first=first,
                          round_order=orders, samples=samples, median_ms=times, budget_ms=budget, hld_sha256=digest,
                          resource_scope="wait4 of direct process, may exclude forked workers",
                          met_budget=passed, speedup_1_to_8=speedup, hld_time_ratio=relative,
                          mad_ms={n: median(abs(x["ms"]-times[n]) for x in rows)
                                  for n, rows in samples.items()}), indent=2))
    if args.check and not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
