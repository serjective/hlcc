"""Run with python3 tests/repros/build_optional_snapshot.py and yugoc on PATH."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "yugo.toml").write_text("""[package]
name = "accra"
version = "0.1.0"

[build]
script = "build.yugo"

[toolchain.example]
optional = true
""")
    (root / "build.yugo").write_text("""import build
func plan(_ b: inout build.Builder) {
    let mode = b.choice_option("toolchain-mode", default_value: "live", choices: ["live", "snapshot"])
    if mode.equals(build.text_of("snapshot")) && !b.toolchain("example").available {
        b.error("missing snapshot")
    }
    _ = b.add(build.group("all"))
}
""")
    folder = root / "snapshot"
    folder.mkdir()
    artifact = folder / "artifact"
    artifact.write_text("original")
    document = json.dumps({"files": {"artifact": hashlib.sha256(artifact.read_bytes()).hexdigest()}})
    (folder / "snapshot.json").write_text(document)
    (root / "yugo.local.toml").write_text(
        '[options]\ntoolchain-mode = "snapshot"\n[toolchain.example]\npath = "snapshot"\n'
        f'snapshot-sha256 = "{hashlib.sha256(document.encode()).hexdigest()}"\n')
    command = ["yugoc", "build", "--list", "--option", "toolchain-mode=live"]
    subprocess.run(command, cwd=root, check=True, timeout=60)
    artifact.write_text("changed")
    # Same live graph, no input references the optional toolchain.
    subprocess.run(command, cwd=root, check=True, timeout=60)
    selected = subprocess.run(["yugoc", "build", "--list"], cwd=root, capture_output=True,
                              text=True, timeout=60)
    if selected.returncode != 1 or "E0565" not in selected.stderr or "changed pinned input" not in selected.stderr:
        raise SystemExit(f"expected E0565 for selected snapshot, got {selected.returncode}: {selected.stderr}")
    print("PASS live override ignores an unused snapshot and snapshot mode rejects changed files")
