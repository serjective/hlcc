#!/usr/bin/env python3
"""Rotating paired process timings with medians and bootstrap intervals.

    python3 -B scripts/bench.py --rounds 7 --out FILE.json --label NAME=CMD [--label NAME=CMD ...]

The first label is the baseline. Each command is split with shell quoting rules and run
directly, without a shell. Every run records wall time, user+system CPU time and peak
resident memory of the child process. The order rotates by one position each round.
A non-zero exit, or standard output that differs between runs of one label, is an error.

    python3 -B scripts/bench.py --self-test
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import random
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolchain

SEED = 67
RESAMPLES = 2000
MINIMUM_ROUNDS = 7
RSS_UNIT = 1 if sys.platform == "darwin" else 1024


class BenchError(Exception):
    pass


def run_once(argv, cwd, timeout):
    """Run one child to completion; return its exit code, timings, peak RSS and output."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        start = time.perf_counter()
        try:
            child = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        except OSError as error:
            raise BenchError(f"cannot start {argv[0]!r}: {error}")
        timer = threading.Timer(timeout, child.kill)
        timer.start()
        try:
            _, status, usage = os.wait4(child.pid, 0)
        finally:
            wall = time.perf_counter() - start
            timed_out = not timer.is_alive()
            timer.cancel()
        child.returncode = os.waitstatus_to_exitcode(status)
        out.seek(0)
        err.seek(0)
        stdout, stderr = out.read(), err.read()
    return {"exit": child.returncode, "timed_out": timed_out and child.returncode != 0,
            "wall_s": wall, "user_s": usage.ru_utime, "sys_s": usage.ru_stime,
            "cpu_s": usage.ru_utime + usage.ru_stime, "max_rss_bytes": usage.ru_maxrss * RSS_UNIT,
            "stdout": stdout, "stderr": stderr}


def rotation(labels, round_index):
    shift = round_index % len(labels)
    return labels[shift:] + labels[:shift]


def measure(cases, rounds, warmup=1, cwd=None, allow_unstable_output=False, timeout=600.0, progress=None):
    """cases: list of (label, argv). Returns (samples by label, order by round, stdout hashes)."""
    labels = [label for label, _ in cases]
    commands = dict(cases)
    samples = {label: [] for label in labels}
    first_output = {}
    order = []
    for round_index in range(-warmup, rounds):
        sequence = rotation(labels, round_index)
        if round_index >= 0:
            order.append(sequence)
        for position, label in enumerate(sequence):
            run = run_once(commands[label], cwd, timeout)
            phase = f"warmup {round_index + warmup + 1}" if round_index < 0 else f"round {round_index + 1}"
            if run["exit"] != 0:
                tail = run["stderr"].decode("utf-8", "replace").strip()[-2000:]
                reason = f"timed out after {timeout:g} s" if run["timed_out"] else (
                    f"killed by signal {-run['exit']}" if run["exit"] < 0 else f"exit status {run['exit']}")
                raise BenchError(f"{label}: {reason} in {phase}: {shlex.join(commands[label])}"
                                 + (f"\n--- stderr ---\n{tail}" if tail else ""))
            stdout_sha = hashlib.sha256(run["stdout"]).hexdigest()
            if first_output.setdefault(label, stdout_sha) != stdout_sha and not allow_unstable_output:
                raise BenchError(f"{label}: standard output in {phase} differs from its first run "
                                 f"({stdout_sha[:16]} against {first_output[label][:16]}); compared commands "
                                 "must be deterministic, or pass --allow-unstable-output")
            if round_index >= 0:
                samples[label].append({"round": round_index, "position": position,
                                       "wall_s": run["wall_s"], "user_s": run["user_s"],
                                       "sys_s": run["sys_s"], "cpu_s": run["cpu_s"],
                                       "max_rss_bytes": run["max_rss_bytes"],
                                       "stdout_sha256": stdout_sha, "stdout_bytes": len(run["stdout"]),
                                       "stderr_bytes": len(run["stderr"])})
        if progress:
            progress(round_index, rounds)
    return samples, order, first_output


def bootstrap_median(values, seed=SEED, resamples=RESAMPLES):
    """95% percentile-bootstrap interval of the median; the same input gives the same interval."""
    rng = random.Random(seed)
    count = len(values)
    medians = sorted(statistics.median(rng.choices(values, k=count)) for _ in range(resamples))
    return [medians[int(0.025 * resamples)], medians[int(0.975 * resamples) - 1]]


def summarize(samples, baseline):
    summary = {}
    base_wall = [s["wall_s"] for s in samples[baseline]]
    for label, runs in samples.items():
        wall = [s["wall_s"] for s in runs]
        ratios = [mine / base for mine, base in zip(wall, base_wall)]
        summary[label] = {
            "samples": len(runs),
            "wall_median_s": statistics.median(wall),
            "wall_interval_s": bootstrap_median(wall),
            "wall_min_s": min(wall), "wall_max_s": max(wall),
            "cpu_median_s": statistics.median(s["cpu_s"] for s in runs),
            "max_rss_median_bytes": statistics.median(s["max_rss_bytes"] for s in runs),
            "wall_ratio_to_baseline": statistics.median(ratios),
            "wall_ratio_interval": bootstrap_median(ratios),
        }
    return summary


def capture(argv):
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def cpu_brand():
    if sys.platform == "darwin":
        return capture(["sysctl", "-n", "machdep.cpu.brand_string"])
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith(("model name", "hardware")):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or None


def memory_bytes():
    if sys.platform == "darwin":
        text = capture(["sysctl", "-n", "hw.memsize"])
        return int(text) if text and text.isdigit() else None
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError):
        return None


def identity():
    config = toolchain.settings()
    mode = config.get("options", {}).get("toolchain-mode", "live")
    return {
        "platform": platform.system(),
        "machine": platform.machine(),
        "cpu_brand": cpu_brand(),
        "cores": os.cpu_count(),
        "memory_bytes": memory_bytes(),
        "os_version": platform.platform(),
        "os_release": platform.mac_ver()[0] if sys.platform == "darwin" else platform.release(),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "toolchain_mode": mode,
        "yugo_revision": toolchain.snapshot(config)["revision"] if mode == "snapshot" else None,
        "max_rss_source_unit_bytes": RSS_UNIT,
    }


def executable_identity(argv, cwd):
    """Resolve argv[0] the way the child will be found and hash it when it is a file."""
    program = argv[0]
    if os.sep in program:
        path = program if os.path.isabs(program) else os.path.join(cwd or os.getcwd(), program)
    else:
        path = shutil.which(program)
    if not path or not os.path.isfile(path):
        return {"argv": argv, "executable": None, "executable_sha256": None}
    resolved = os.path.realpath(path)
    with open(resolved, "rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"argv": argv, "executable": resolved, "executable_sha256": sha}


def build_report(cases, samples, order, rounds, warmup, cwd, allow_unstable_output, notes):
    baseline = cases[0][0]
    return {
        "schema": 1,
        "tool": "scripts/bench.py",
        "identity": identity(),
        "config": {"rounds": rounds, "warmup": warmup, "cwd": os.path.realpath(cwd or os.getcwd()),
                   "baseline": baseline, "allow_unstable_output": allow_unstable_output,
                   "meets_project_minimum_rounds": rounds >= MINIMUM_ROUNDS,
                   "bootstrap": {"seed": SEED, "resamples": RESAMPLES, "level": 0.95,
                                 "method": "percentile bootstrap of the median, ratios paired by round"}},
        "commands": {label: executable_identity(argv, cwd) for label, argv in cases},
        "order": order,
        "samples": samples,
        "summary": summarize(samples, baseline),
        "notes": list(notes),
    }


def table(report):
    rows = [("label", "wall ms", "wall 95% ms", "cpu ms", "rss MiB", "ratio", "ratio 95%")]
    for label, s in report["summary"].items():
        rows.append((label, f"{s['wall_median_s'] * 1e3:.2f}",
                     f"[{s['wall_interval_s'][0] * 1e3:.2f}, {s['wall_interval_s'][1] * 1e3:.2f}]",
                     f"{s['cpu_median_s'] * 1e3:.2f}", f"{s['max_rss_median_bytes'] / (1 << 20):.1f}",
                     f"{s['wall_ratio_to_baseline']:.3f}",
                     f"[{s['wall_ratio_interval'][0]:.3f}, {s['wall_ratio_interval'][1]:.3f}]"))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = ["  ".join(cell.ljust(widths[i]) if i == 0 else cell.rjust(widths[i])
                       for i, cell in enumerate(row)).rstrip() for row in rows]
    config = report["config"]
    lines.append(f"medians of {config['rounds']} rotating rounds after {config['warmup']} warmup; "
                 f"ratio is wall time against {config['baseline']}, paired by round; "
                 f"intervals are 95% bootstrap, seed {SEED}")
    if not config["meets_project_minimum_rounds"]:
        lines.append(f"note: fewer than {MINIMUM_ROUNDS} rounds; not a reportable measurement")
    return "\n".join(lines)


def parse_cases(specs):
    cases = []
    for spec in specs:
        label, separator, command = spec.partition("=")
        try:
            argv = shlex.split(command)
        except ValueError as error:
            raise BenchError(f"--label {spec!r}: {error}")
        if not separator or not label.strip() or not argv:
            raise BenchError(f"--label {spec!r}: expected NAME=CMD")
        if label in dict(cases):
            raise BenchError(f"--label {label!r} is given twice")
        cases.append((label, argv))
    if not cases:
        raise BenchError("at least one --label NAME=CMD is required")
    return cases


def write_json(path, report):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(report, indent=1) + "\n")
    os.replace(temporary, path)


def self_test():
    """Checks of the harness itself; needs only this Python interpreter."""
    python = sys.executable
    fast = [python, "-c", "pass"]
    slow = [python, "-c", "import time; time.sleep(0.15)"]
    big = [python, "-c", "b = bytearray(96 << 20); b[::4096] = b'x' * len(b[::4096])"]
    passed = []

    def check(name, condition, detail=""):
        if not condition:
            raise AssertionError(f"self-test failed: {name} {detail}")
        passed.append(name)
        print(f"ok   {name}" + (f"  ({detail})" if detail else ""))

    def fails(name, needle, **arguments):
        try:
            measure(**arguments)
        except BenchError as error:
            check(name, needle in str(error), f"expects {needle!r} in the message")
        else:
            check(name, False, "no error was raised")

    with tempfile.TemporaryDirectory() as scratch:
        scratch = os.path.realpath(scratch)
        cases = [("fast", fast), ("slow", slow), ("big", big)]
        samples, order, _ = measure(cases, rounds=7, warmup=1, cwd=scratch)
        report = build_report(cases, samples, order, 7, 1, scratch, False, ["self-test"])
        summary = report["summary"]
        check("sample counts", all(len(samples[label]) == 7 for label, _ in cases))
        check("rotation", order[0] == ["fast", "slow", "big"] and order[1] == ["slow", "big", "fast"]
              and order[3] == order[0] and all(sorted(o) == ["big", "fast", "slow"] for o in order))
        check("positions recorded", [s["position"] for s in samples["fast"]] == [0, 2, 1, 0, 2, 1, 0])
        check("wall ordering", summary["slow"]["wall_median_s"] > summary["fast"]["wall_median_s"] + 0.1,
              f"fast {summary['fast']['wall_median_s'] * 1e3:.1f} ms, slow {summary['slow']['wall_median_s'] * 1e3:.1f} ms")
        check("sleep is wall time, not CPU time",
              summary["slow"]["cpu_median_s"] < summary["slow"]["wall_median_s"] - 0.1)
        check("CPU time recorded", all(s["cpu_s"] > 0 and s["cpu_s"] == s["user_s"] + s["sys_s"]
                                       for runs in samples.values() for s in runs))
        low, high = summary["slow"]["wall_ratio_interval"]
        check("ratio and interval", low > 1 and low <= summary["slow"]["wall_ratio_to_baseline"] <= high,
              f"slow/fast {summary['slow']['wall_ratio_to_baseline']:.2f} [{low:.2f}, {high:.2f}]")
        check("baseline ratio is one", summary["fast"]["wall_ratio_to_baseline"] == 1.0
              and summary["fast"]["wall_ratio_interval"] == [1.0, 1.0])
        extra = summary["big"]["max_rss_median_bytes"] - summary["fast"]["max_rss_median_bytes"]
        check("peak RSS is the child's, in bytes", 80 << 20 <= extra <= 160 << 20
              and 1 << 20 < summary["fast"]["max_rss_median_bytes"] < 1 << 30,
              f"fast {summary['fast']['max_rss_median_bytes'] / (1 << 20):.1f} MiB, 96 MiB child +{extra / (1 << 20):.1f} MiB")
        check("peak RSS does not accumulate across runs",
              all(s["max_rss_bytes"] < summary["big"]["max_rss_median_bytes"] / 2 for s in samples["fast"]))

        values = [1.0, 1.2, 0.9, 1.1, 1.05, 0.95, 1.3]
        check("bootstrap is reproducible", bootstrap_median(values) == bootstrap_median(values))
        low, high = bootstrap_median(values)
        check("bootstrap brackets the median", min(values) <= low <= statistics.median(values) <= high <= max(values),
              f"[{low}, {high}]")
        check("bootstrap of a constant", bootstrap_median([2.0] * 7) == [2.0, 2.0])

        out = os.path.join(scratch, "report.json")
        write_json(out, report)
        loaded = json.loads(Path(out).read_text())
        check("JSON top level", sorted(loaded) == ["commands", "config", "identity", "notes", "order",
                                                    "samples", "schema", "summary", "tool"])
        check("JSON identity", all(loaded["identity"].get(key) for key in (
            "platform", "machine", "cores", "os_version", "python", "utc", "toolchain_mode"))
            and loaded["identity"]["yugo_revision"] == report["identity"]["yugo_revision"] and "cpu_brand" in loaded["identity"])
        check("JSON samples", all(sorted(s) == ["cpu_s", "max_rss_bytes", "position", "round", "stderr_bytes",
                                                 "stdout_bytes", "stdout_sha256", "sys_s", "user_s", "wall_s"]
                                  for runs in loaded["samples"].values() for s in runs))
        with open(os.path.realpath(python), "rb") as stream:
            python_sha = hashlib.file_digest(stream, "sha256").hexdigest()
        check("JSON commands and executable hash", loaded["commands"]["fast"]["argv"] == fast
              and loaded["commands"]["fast"]["executable_sha256"] == python_sha)
        check("JSON summary", all(sorted(s) == ["cpu_median_s", "max_rss_median_bytes", "samples",
                                                 "wall_interval_s", "wall_max_s", "wall_median_s", "wall_min_s",
                                                 "wall_ratio_interval", "wall_ratio_to_baseline"]
                                  for s in loaded["summary"].values()))
        check("table", len(table(loaded).splitlines()) == 5 and "slow" in table(loaded))

        fails("non-zero exit is an error", "exit status 3", rounds=2, warmup=0,
              cases=[("bad", [python, "-c", "import sys; sys.stderr.write('kelewele'); sys.exit(3)"])])
        fails("stderr is quoted on failure", "kelewele", rounds=2, warmup=0,
              cases=[("bad", [python, "-c", "import sys; sys.stderr.write('kelewele'); sys.exit(3)"])])
        fails("signal is an error", "killed by signal 6", rounds=1, warmup=0,
              cases=[("abort", [python, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGABRT)"])])
        fails("timeout is an error", "timed out", rounds=1, warmup=0, timeout=0.3,
              cases=[("hang", [python, "-c", "import time; time.sleep(30)"])])
        fails("missing program is an error", "cannot start", rounds=1, warmup=0,
              cases=[("missing", [os.path.join(scratch, "no-such-program")])])
        unstable = [("pid", [python, "-c", "import os; print(os.getpid())"])]
        fails("unstable output is an error", "differs from its first run", cases=unstable, rounds=2, warmup=0)
        fails("warmup output counts as the first run", "in round 1 differs", cases=unstable, rounds=1, warmup=1)
        samples, _, _ = measure(unstable, rounds=2, warmup=0, allow_unstable_output=True)
        check("--allow-unstable-output", len({s["stdout_sha256"] for s in samples["pid"]}) == 2)
        samples, _, _ = measure([("cwd", [python, "-c", "import os; print(os.getcwd())"])], rounds=1, warmup=0, cwd=scratch)
        check("--cwd", samples["cwd"][0]["stdout_sha256"] == hashlib.sha256((scratch + "\n").encode()).hexdigest())

        script = os.path.abspath(__file__)
        cli_out = os.path.join(scratch, "cli.json")
        done = subprocess.run([python, "-B", script, "--rounds", "2", "--warmup", "0", "--out", cli_out,
                               "--label", "a=" + shlex.join(fast), "--label", "b=" + shlex.join(["false"])],
                              capture_output=True, text=True)
        check("command line: failure exits non-zero and writes nothing",
              done.returncode == 1 and "exit status 1" in done.stderr and not os.path.exists(cli_out),
              f"exit {done.returncode}")
        done = subprocess.run([python, "-B", script, "--rounds", "2", "--out", cli_out, "--cwd", scratch,
                               "--label", "a=" + shlex.join(fast), "--label", "b=" + shlex.join(fast)],
                              capture_output=True, text=True)
        check("command line: success", done.returncode == 0 and "not a reportable measurement" in done.stdout
              and json.loads(Path(cli_out).read_text())["config"]["baseline"] == "a", f"exit {done.returncode}")
        done = subprocess.run([python, "-B", script, "--rounds", "2", "--out", cli_out, "--label", "nocommand"],
                              capture_output=True, text=True)
        check("command line: malformed label", done.returncode == 1 and "expected NAME=CMD" in done.stderr)
    print(f"self-test passed: {len(passed)} checks")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--self-test", action="store_true", help="check the harness itself and exit")
    parser.add_argument("--rounds", type=int, default=MINIMUM_ROUNDS, help="timed rounds (default 7)")
    parser.add_argument("--warmup", type=int, default=1, help="untimed rounds first (default 1)")
    parser.add_argument("--out", metavar="FILE.json", help="where to write every sample and the summary")
    parser.add_argument("--label", action="append", default=[], metavar="NAME=CMD",
                        help="a command to time; the first is the baseline")
    parser.add_argument("--cwd", help="working directory for every command")
    parser.add_argument("--allow-unstable-output", action="store_true",
                        help="do not fail when a command's standard output changes between runs")
    parser.add_argument("--timeout", type=float, default=600.0, help="seconds allowed per run (default 600)")
    parser.add_argument("--note", action="append", default=[], help="free text stored in the JSON (repeatable)")
    options = parser.parse_args(argv)
    if options.self_test:
        return self_test()
    try:
        if not options.out:
            raise BenchError("--out FILE.json is required")
        if options.rounds < 1 or options.warmup < 0 or options.timeout <= 0:
            raise BenchError("--rounds must be at least 1, --warmup at least 0 and --timeout positive")
        if options.cwd and not os.path.isdir(options.cwd):
            raise BenchError(f"--cwd {options.cwd!r} is not a directory")
        if not os.path.isdir(os.path.dirname(os.path.abspath(options.out))):
            raise BenchError(f"the directory for --out {options.out!r} does not exist")
        cases = parse_cases(options.label)
        samples, order, _ = measure(cases, options.rounds, options.warmup, options.cwd,
                                    options.allow_unstable_output, options.timeout)
        report = build_report(cases, samples, order, options.rounds, options.warmup, options.cwd,
                              options.allow_unstable_output, options.note)
        write_json(options.out, report)
    except BenchError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(table(report))
    print(f"wrote {options.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
