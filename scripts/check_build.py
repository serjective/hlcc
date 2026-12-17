"""Exercise the root build graph's toolchain selection in an isolated project."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from toolchain import ROOT, settings


def plan(root, *options, error=None):
    command = [sys.argv[1], "build", "--plan", "--frozen"]
    for option in options:
        command.extend(["--option", option])
    run = subprocess.run(command, cwd=root, text=True, capture_output=True, timeout=60)
    if error:
        if not run.returncode or error not in run.stderr:
            raise RuntimeError(f"expected {error} from {command}, got {run.returncode}: {run.stderr}")
        return
    if run.returncode:
        raise RuntimeError(f"{command}: {run.stderr}")
    graph = json.loads(run.stdout)
    return ({item["name"]: item for item in graph["actions"]},
            {item["name"]: item for item in graph["tests"]})


def check_routing(graph, compiler, frontend):
    actions, tests = graph
    for action in actions.values():
        if action["kind"] == "yugo-executable":
            assert action.get("compiler", "{yugoc}") == compiler, action["name"]
            assert "--borrow-check=on" in action["flags"] and "--overflow-checks=on" in action["flags"]
    for name in ("verify_c", "verify_osu", "verify_hld"):
        assert actions[name]["arguments"][0] == compiler
    assert compiler in actions["verify_mutations"]["arguments"]
    for name in ("check_cli", "core_O0", "core_O2", "c_interpreter", "backend_O2", "hld_O2"):
        assert tests[name]["arguments"][0] == compiler, name
    for test in tests.values():
        if "frontend" in test["labels"]:
            assert test["enabled"] == bool(frontend)
            if frontend:
                assert frontend in test["arguments"]


def check(root):
    for file in ("yugo.toml", "yugo.lock", "build.yugo"):
        shutil.copy2(ROOT / file, root)
    for folder in ("src", "lib", "tools", "examples", "tests/build", "tests/native", "scripts"):
        shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("build", ".yugo", "__pycache__"))
    check_routing(plan(root), "{yugoc}", None)
    check_routing(plan(root, "frontend-compiler=/example/yugoc"), "{yugoc}", "/example/yugoc")
    plan(root, "toolchain-mode=snapshot", error="snapshot mode needs")
    plan(root, "toolchain-mode=unknown", error="toolchain-mode")

    local = root / "yugo.local.toml"
    fixture = root / "fixture"
    fixture.mkdir()
    document = json.dumps({"files": {"artifact": hashlib.sha256(b"original").hexdigest()}})
    (fixture / "snapshot.json").write_text(document)
    (fixture / "artifact").write_bytes(b"changed")
    local.write_text('[options]\ntoolchain-mode = "snapshot"\n[toolchain.hlcc]\npath = "fixture"\n'
                     f'snapshot-sha256 = "{hashlib.sha256(document.encode()).hexdigest()}"\n')
    plan(root, error="changed pinned input")
    (fixture / "snapshot.json").write_text(document + "\n")
    plan(root, error="snapshot identity mismatch")

    config = settings().get("toolchain", {}).get("hlcc")
    if config and (ROOT / config["path"] / "snapshot.json").is_file():
        base = ROOT / config["path"]
        local.write_text('[options]\ntoolchain-mode = "snapshot"\n[toolchain.hlcc]\n'
                         f'path = {json.dumps(str(base))}\nsnapshot-sha256 = "{config["snapshot-sha256"]}"\n')
        frontend = "{toolchain:hlcc}/frontend/yugoc" if (base / "frontend-identity.json").exists() else None
        llvm = str(root / "host/libLLVM.so")
        graph = plan(root, f"llvm-library={llvm}")
        check_routing(graph, "{toolchain:hlcc}/native/yugoc", frontend)
        actions, tests = graph
        assert llvm in actions["hlcc"]["links"] and llvm in tests["backend_O2"]["arguments"]
        # A linker-only build must work even when the specified libLLVM is absent.
        subprocess.run([sys.argv[1], "build", "hld", "--frozen", "--option", f"llvm-library={llvm}"],
                       cwd=root, check=True, timeout=120)
        check_routing(plan(root, "toolchain-mode=live"), "{yugoc}", None)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
    print("PASS build toolchain selection")
