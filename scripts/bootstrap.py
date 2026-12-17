#!/usr/bin/env python3
"""Build immutable revision-specific Yugo bootstraps without editing the checkout."""
import argparse
import datetime
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib

from toolchain import LOCAL, ROOT, artifacts, digest, identity_path, manifest, snapshot, verify


def freeze(root):
    for path in root.rglob("*"):
        if path.is_file():
            path.chmod(0o555 if os.access(path, os.X_OK) else 0o444)
    for path in sorted(root.rglob("*"), reverse=True):
        if path.is_dir():
            path.chmod(0o555)
    root.chmod(0o555)


def show_selection(base, select):
    pin = digest(base / "snapshot.json")
    selection = {"toolchain": {"hlcc": {"path": str(base), "snapshot-sha256": pin}}}
    snapshot(selection)
    config = ('[options]\ntoolchain-mode = "snapshot"\n\n'
              f'[toolchain.hlcc]\npath = "{base.relative_to(ROOT)}"\nsnapshot-sha256 = "{pin}"\n')
    print(f'export PATH="$PWD/{base.relative_to(ROOT)}/native:$PATH"')
    print("Settings for yugo.local.toml:\n" + config)
    if select:
        try:
            with LOCAL.open("x") as file:
                file.write(config)
        except FileExistsError:
            existing = tomllib.loads(LOCAL.read_text())
            if (existing.get("toolchain", {}).get("hlcc") != tomllib.loads(config)["toolchain"]["hlcc"]
                    or existing.get("options", {}).get("toolchain-mode") != "snapshot"):
                raise RuntimeError("kept existing yugo.local.toml. Merge the settings above to change snapshots")
        print("Selected snapshot in yugo.local.toml")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / "yugolang")
    parser.add_argument("--revision", default="HEAD", help="Git revision to pin (default: checkout HEAD)")
    parser.add_argument("--select", action="store_true", help="select this snapshot in a new yugo.local.toml")
    parser.add_argument("--llvm-config", default=os.environ.get("LLVM_CONFIG",
        "/usr/bin/llvm-config-22" if platform.system() == "Linux" else "/opt/homebrew/opt/llvm@22/bin/llvm-config"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--frontend", action="store_true", help="also build a separate no-LLVM checking/interpreter compiler")
    args = parser.parse_args()
    if args.jobs < 1 or args.jobs > 256:
        parser.error("--jobs must be between 1 and 256")
    revision = args.revision
    if not re.fullmatch("[0-9a-f]{40}", revision):
        revision = subprocess.check_output(
            ["git", "-C", args.source, "rev-parse", "--verify", "--end-of-options",
             revision + "^{commit}"], text=True).strip()
    if not re.fullmatch("[0-9a-f]{40}", revision):
        parser.error("expected a full Yugo Git commit ID")
    base = ROOT / "build/toolchains" / revision
    source = base / "source"
    modes = (False, True) if args.frontend else (False,)
    if (base / "snapshot.json").exists() and all(identity_path(base, f).exists() for f in modes):
        show_selection(base, args.select)
        print("Verified immutable bootstrap:", base)
        return
    base.mkdir(parents=True, exist_ok=True)
    logs = ROOT / "build/logs"
    logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    log_path = logs / (stamp + "-bootstrap.log")
    with tempfile.TemporaryDirectory(dir=base) as temporary:
        archive = Path(temporary) / "source.tar"
        subprocess.run(["git", "-C", str(args.source), "archive", revision, "-o", str(archive)], check=True, timeout=60)
        staged = Path(temporary) / "source"
        staged.mkdir()
        with tarfile.open(archive) as tar:
            tar.extractall(staged, filter="data")
        source_manifest = manifest(staged)
        if source.exists():
            if manifest(source) != source_manifest:
                raise RuntimeError("bootstrap source differs from pinned revision; refusing to replace it")
        else:
            staged.rename(source)
            freeze(source)
    llvm_version = subprocess.check_output([args.llvm_config, "--version"], text=True).strip()
    if not llvm_version.startswith("22."):
        raise RuntimeError("LLVM 22.x required, found " + llvm_version)
    llvm_dir = subprocess.check_output([args.llvm_config, "--cmakedir"], text=True).strip()
    try:
        with log_path.open("w") as log:
            for frontend in modes:
                if identity_path(base, frontend).exists():
                    verify(base, frontend)
                    print("Verified immutable bootstrap:", identity_path(base, frontend), flush=True)
                    log.write("Verified existing identity: " + str(identity_path(base, frontend)) + "\n")
                    continue
                out = base / ("frontend" if frontend else "native")
                configure = ["cmake", "-S", str(source), "-B", str(out), "-G", "Ninja",
                    "-DCMAKE_BUILD_TYPE=Release", "-DYUGO_BUILD_TESTS=OFF", "-DYUGO_BUILD_BINDGEN=OFF",
                    "-DYUGO_ALLOW_BORROW_CHECK_OFF=OFF", "-DYUGO_ENABLE_USER_ASYNC=OFF",
                    "-DYUGO_ENABLE_LLVM=" + ("OFF" if frontend else "ON")]
                if not frontend:
                    configure.append("-DLLVM_DIR=" + llvm_dir)
                bindir = Path(subprocess.check_output([args.llvm_config, "--bindir"], text=True).strip())
                if platform.system() == "Linux" and (bindir / "clang++").exists():
                    configure += ["-DCMAKE_C_COMPILER=" + str(bindir / "clang"), "-DCMAKE_CXX_COMPILER=" + str(bindir / "clang++")]
                commands = [configure, ["cmake", "--build", str(out), "--target", "yugoc",
                    "yugo_runtime", "yugo_runtime_instrumented", "-j" + str(args.jobs)]]
                for command in commands:
                    print("Running:", " ".join(command), flush=True)
                    log.write("\n$ " + " ".join(command) + "\n"); log.flush()
                    subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=2400)
                if manifest(source) != source_manifest:
                    raise RuntimeError("bootstrap source changed during build")
                files = artifacts(base, frontend)
                data = {"schema": 2, "revision": revision, "llvm": None if frontend else llvm_version,
                    "source_path": str(source), "configure": configure,
                    "files": {name: {"path": str(path), "sha256": digest(path)} for name, path in files.items()},
                    "source": source_manifest,
                    "stdlib": {name: value for name, value in source_manifest.items() if name.startswith("stdlib/")}}
                for name, path in files.items():
                    path.chmod(0o555 if name == "compiler" else 0o444)
                pending = identity_path(base, frontend).with_suffix(".json.tmp")
                pending.write_text(json.dumps(data, indent=2) + "\n")
                pending.replace(identity_path(base, frontend))
                verify(base, frontend)
                print("Bootstrap ready:", files["compiler"], flush=True)
            pinned = {"source/" + name: value for name, value in source_manifest.items()}
            for frontend in (False, True):
                if identity_path(base, frontend).exists():
                    data = verify(base, frontend)
                    pinned[identity_path(base, frontend).name] = digest(identity_path(base, frontend))
                    for name, path in artifacts(base, frontend).items():
                        pinned[str(path.relative_to(base))] = data["files"][name]["sha256"]
            snapshot_file = base / "snapshot.json"
            content = json.dumps({"revision": revision, "files": pinned}, indent=2) + "\n"
            if not snapshot_file.exists() or snapshot_file.read_text() != content:
                pending = snapshot_file.with_suffix(".json.tmp")
                pending.write_text(content)
                pending.replace(snapshot_file)
    finally:
        print("Bootstrap log:", log_path.relative_to(ROOT))
    show_selection(base, args.select)

if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"bootstrap: {error}")
