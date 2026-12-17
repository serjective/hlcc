"""Read and verify the Yugo toolchain identities recorded by bootstrap.py."""
import hashlib
import json
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "yugo.local.toml"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(root):
    return {str(p.relative_to(root)): digest(p)
            for p in sorted(root.rglob("*")) if p.is_file()}


def identity_path(base, frontend=False):
    return base / ("frontend-identity.json" if frontend else "identity.json")


def artifacts(base, frontend):
    out = base / ("frontend" if frontend else "native")
    return {"compiler": out / "yugoc", "runtime": out / "libyugo_runtime.a",
            "instrumented_runtime": out / "libyugo_runtime_instrumented.a"}


def verify(base, frontend=False):
    path = identity_path(base, frontend)
    if not path.exists():
        raise RuntimeError("missing " + str(path) + " (run scripts/bootstrap.py" +
                           (" --frontend" if frontend else "") + " first)")
    data = json.loads(path.read_text())
    if data.get("revision") != base.name or data.get("schema") != 2:
        raise RuntimeError("bootstrap identity does not match the recorded Yugo revision")
    if (data["llvm"] is None) != frontend:
        raise RuntimeError("bootstrap compiler does not match the selected configuration")
    source = base / "source"
    if data["source_path"] != str(source):
        raise RuntimeError("bootstrap has moved from its recorded source path")
    # Older identities also recorded the host libLLVM. Only Yugo artifacts
    # belong to the toolchain and need to be present when reusing it.
    for name, expected in artifacts(base, frontend).items():
        record = data["files"].get(name, {})
        if record.get("path") != str(expected):
            raise RuntimeError(f"bootstrap {name} path does not match {expected}")
        if digest(expected) != record["sha256"]:
            raise RuntimeError(f"bootstrap artifact changed: {expected}")
    if manifest(source) != data["source"]:
        raise RuntimeError("immutable bootstrap source changed")
    if data["stdlib"] != {k: v for k, v in data["source"].items() if k.startswith("stdlib/")}:
        raise RuntimeError("bootstrap standard-library identity is inconsistent")
    return data


def settings():
    return tomllib.loads(LOCAL.read_text()) if LOCAL.exists() else {}


def snapshot(config):
    pin = config.get("toolchain", {}).get("hlcc", {})
    if not pin.get("path") or not pin.get("snapshot-sha256"):
        raise RuntimeError("snapshot mode requires [toolchain.hlcc] path and snapshot-sha256 "
                           "in yugo.local.toml (see docs_public/install.md)")
    base = (ROOT / pin["path"]).resolve()
    path = base / "snapshot.json"
    if digest(path) != pin["snapshot-sha256"]:
        raise RuntimeError("toolchain snapshot identity mismatch: " + str(path))
    # Standalone tools also need to authenticate the identity files.
    record = json.loads(path.read_text())
    if record["revision"] != base.name:
        raise RuntimeError("snapshot revision does not match its bootstrap directory")
    for frontend in (False, True):
        identity = identity_path(base, frontend)
        if frontend and not identity.exists() and identity.name not in record["files"]:
            continue
        if record["files"].get(identity.name) != digest(identity):
            raise RuntimeError("changed or unpinned bootstrap identity: " + str(identity))
    data = verify(base)
    if identity_path(base, True).exists():
        verify(base, True)
    return data
