#!/usr/bin/env python3
"""Fetch and verify C source inputs into build/corpus/, and generate synthetic lexer inputs.

    python3 -I -B scripts/corpus.py              fetch every item in tests/c/corpus.json
    python3 -I -B scripts/corpus.py --only NAME  fetch one item (repeatable)
    python3 -I -B scripts/corpus.py --list       show the status of every item, no network
    python3 -I -B scripts/corpus.py --synthetic  write build/corpus/synthetic/, no network

An archive is used only when its SHA-256 equals the value recorded in the manifest.
An item with an empty hash is refused. Nothing is written outside build/corpus/.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests/c/corpus.json"
CORPUS = ROOT / "build/corpus"
ARCHIVES = CORPUS / "archives"
SYNTHETIC = CORPUS / "synthetic"
MARKER = ".corpus.json"
MAX_ARCHIVE_BYTES = 256 << 20
MAX_MEMBER_BYTES = 256 << 20
MAX_MEMBERS = 20000
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
RESERVED = {"archives", "synthetic"}
GENERATOR_VERSION = 1


class CorpusError(Exception):
    pass


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_manifest(path=MANIFEST):
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        raise CorpusError(f"cannot read manifest {path}: {error}")
    if data.get("schema") != 1 or not isinstance(data.get("items"), list):
        raise CorpusError(f"{path}: expected schema 1 with an items list")
    seen = set()
    for item in data["items"]:
        check_item(item)
        if item["name"] in seen:
            raise CorpusError(f"{path}: duplicate item {item['name']}")
        seen.add(item["name"])
    for entry in data.get("synthetic", []):
        if not NAME.match(str(entry.get("name", ""))) or not isinstance(entry.get("bytes"), int) \
                or not isinstance(entry.get("seed"), int) or not 0 < entry["bytes"] <= 1 << 30:
            raise CorpusError(f"{path}: malformed synthetic entry {entry!r}")
        if entry.get("sha256", "") and not SHA256.match(entry["sha256"]):
            raise CorpusError(f"{path}: malformed synthetic sha256 for {entry['name']}")
    return data


def check_item(item):
    name = item.get("name")
    if not isinstance(name, str) or not NAME.match(name) or name in RESERVED:
        raise CorpusError(f"manifest: invalid item name {name!r}")
    url = item.get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise CorpusError(f"{name}: url must be https")
    if item.get("format") not in ("zip", "tar.gz", "tar.xz"):
        raise CorpusError(f"{name}: format must be zip, tar.gz or tar.xz")
    sha = item.get("sha256")
    if not isinstance(sha, str) or (sha and not SHA256.match(sha)):
        raise CorpusError(f"{name}: sha256 must be 64 lowercase hex digits or empty")
    prefix = item.get("prefix", "")
    if not isinstance(prefix, str) or (prefix and (not prefix.endswith("/") or not safe_member(prefix[:-1]))):
        raise CorpusError(f"{name}: prefix must be a relative directory ending in /")
    extract = item.get("extract")
    if extract != "*":
        if not isinstance(extract, list) or not extract or len(set(extract)) != len(extract) \
                or not all(isinstance(e, str) and safe_member(e) for e in extract):
            raise CorpusError(f"{name}: extract must be \"*\" or a list of relative file names")


def safe_member(name):
    """A relative POSIX path with no empty, '.', '..' or drive components and no backslash or NUL."""
    if not name or "\\" in name or "\0" in name or name.startswith("/") or ":" in name:
        return False
    return all(part not in ("", ".", "..") for part in name.split("/"))


def archive_path(item):
    base = PurePosixPath(item["url"].split("?", 1)[0]).name
    if not NAME.match(base):
        raise CorpusError(f"{item['name']}: cannot derive an archive file name from the url")
    return ARCHIVES / f"{item['name']}--{base}"


def status(item):
    """Return (state, detail). state is present, missing, stale or unusable."""
    if not item["sha256"]:
        return "unusable", "no SHA-256 recorded in the manifest; refusing to use this item"
    dest = CORPUS / item["name"]
    marker = dest / MARKER
    if not marker.is_file():
        return "missing", "not extracted"
    try:
        record = json.loads(marker.read_text())
        files = record["files"]
        if record["archive_sha256"] != item["sha256"]:
            return "stale", "extracted from an archive with a different SHA-256"
        if record["prefix"] != item.get("prefix", "") or record["extract"] != item["extract"]:
            return "stale", "extraction list differs from the manifest"
        if item["extract"] != "*" and sorted(files) != sorted(item["extract"]):
            return "stale", "extracted file set differs from the manifest"
        for rel, sha in files.items():
            path = dest / rel
            if not safe_member(rel) or path.is_symlink() or not path.is_file() or digest(path) != sha:
                return "stale", f"{rel} is missing or changed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return "stale", f"unreadable marker: {error}"
    return "present", f"{len(files)} files verified"


SYSTEM_CA_BUNDLES = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt",
                     "/etc/pki/tls/certs/ca-bundle.crt")


def tls_context():
    """Certificate verification stays on. Some Python builds point at a CA file that was
    never installed; then, and only then, the operating system's bundle is loaded instead."""
    context = ssl.create_default_context()
    paths = ssl.get_default_verify_paths()
    if not (paths.cafile and os.path.isfile(paths.cafile)) and not context.cert_store_stats()["x509_ca"]:
        for bundle in SYSTEM_CA_BUNDLES:
            if os.path.isfile(bundle):
                context.load_verify_locations(cafile=bundle)
                break
    return context


def download(item, target):
    request = urllib.request.Request(item["url"], headers={"User-Agent": "corpus-fetch/1"})
    ARCHIVES.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".download-", dir=ARCHIVES)
    try:
        hasher, total = hashlib.sha256(), 0
        with os.fdopen(handle, "wb") as out:
            try:
                with urllib.request.urlopen(request, timeout=60, context=tls_context()) as response:
                    if not response.geturl().startswith("https://"):
                        raise CorpusError(f"{item['name']}: redirected away from https")
                    while block := response.read(1 << 16):
                        total += len(block)
                        if total > MAX_ARCHIVE_BYTES:
                            raise CorpusError(f"{item['name']}: archive exceeds {MAX_ARCHIVE_BYTES} bytes")
                        hasher.update(block)
                        out.write(block)
            except OSError as error:
                raise CorpusError(f"{item['name']}: download failed: {error}")
        actual = hasher.hexdigest()
        if actual != item["sha256"]:
            raise CorpusError(f"{item['name']}: SHA-256 mismatch for {item['url']}\n"
                              f"  expected {item['sha256']}\n  actual   {actual}\n"
                              "  the download was discarded")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return total


def obtain_archive(item, log):
    target = archive_path(item)
    if target.is_file() and not target.is_symlink():
        if digest(target) == item["sha256"]:
            log(f"{item['name']}: cached archive verified")
            return target
        log(f"{item['name']}: cached archive does not match the manifest; downloading again")
        target.unlink()
    size = download(item, target)
    log(f"{item['name']}: downloaded {size} bytes, SHA-256 verified")
    return target


def wanted(item, member_name):
    """Map an archive member name to its path below the item directory, or None."""
    prefix = item.get("prefix", "")
    if not member_name.startswith(prefix):
        return None
    rel = member_name[len(prefix):]
    if not rel or rel.endswith("/"):
        return None
    if item["extract"] != "*" and rel not in item["extract"]:
        return None
    return rel


def extract_zip(item, archive, staging):
    done = []
    with zipfile.ZipFile(archive) as bundle:
        infos = bundle.infolist()
        if len(infos) > MAX_MEMBERS:
            raise CorpusError(f"{item['name']}: archive has more than {MAX_MEMBERS} members")
        for info in infos:
            if not safe_member(info.filename.rstrip("/")):
                raise CorpusError(f"{item['name']}: unsafe archive member name {info.filename!r}")
            rel = wanted(item, info.filename)
            if rel is None or info.is_dir():
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise CorpusError(f"{item['name']}: archive member {info.filename!r} is a symbolic link")
            if info.file_size > MAX_MEMBER_BYTES:
                raise CorpusError(f"{item['name']}: archive member {info.filename!r} is too large")
            if rel in done:
                raise CorpusError(f"{item['name']}: duplicate archive member {info.filename!r}")
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info) as source, target.open("xb") as out:
                copied = 0
                while block := source.read(1 << 16):
                    copied += len(block)
                    if copied > MAX_MEMBER_BYTES:
                        raise CorpusError(f"{item['name']}: archive member {info.filename!r} is too large")
                    out.write(block)
            done.append(rel)
    return done


def extract_tar(item, archive, staging):
    """Extract through tarfile's "data" filter, which rejects absolute names, parent
    traversal, links leaving the destination and special files, then keep regular files."""
    raw = staging / ".raw"
    raw.mkdir()
    selected = {}
    with tarfile.open(archive, "r:xz" if item["format"] == "tar.xz" else "r:gz") as bundle:
        members = bundle.getmembers()
        if len(members) > MAX_MEMBERS:
            raise CorpusError(f"{item['name']}: archive has more than {MAX_MEMBERS} members")
        for member in members:
            if not safe_member(member.name.rstrip("/")):
                raise CorpusError(f"{item['name']}: unsafe archive member name {member.name!r}")
            rel = wanted(item, member.name)
            if rel is None or member.isdir():
                continue
            if not member.isreg():
                if item["extract"] == "*":
                    continue
                raise CorpusError(f"{item['name']}: archive member {member.name!r} is not a regular file")
            if member.size > MAX_MEMBER_BYTES:
                raise CorpusError(f"{item['name']}: archive member {member.name!r} is too large")
            if rel in selected:
                raise CorpusError(f"{item['name']}: duplicate archive member {member.name!r}")
            selected[rel] = member
        try:
            bundle.extractall(raw, members=list(selected.values()), filter="data")
        except tarfile.TarError as error:
            raise CorpusError(f"{item['name']}: refused by the tar data filter: {error}")
    for rel, member in selected.items():
        source = raw / member.name
        if source.is_symlink() or not source.is_file():
            raise CorpusError(f"{item['name']}: {member.name!r} was not extracted as a regular file")
        target = staging / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(source, target)
    shutil.rmtree(raw)
    return list(selected)


def fetch(item, log):
    state, detail = status(item)
    if state == "unusable":
        raise CorpusError(f"{item['name']}: {detail}")
    if state == "present":
        log(f"{item['name']}: present, {detail}; skipped")
        return
    archive = obtain_archive(item, log)
    CORPUS.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".staging-{item['name']}-", dir=CORPUS))
    try:
        extractor = extract_zip if item["format"] == "zip" else extract_tar
        done = extractor(item, archive, staging)
        if item["extract"] != "*":
            missing = sorted(set(item["extract"]) - set(done))
            if missing:
                raise CorpusError(f"{item['name']}: not found in the archive: {', '.join(missing)}")
        if not done:
            raise CorpusError(f"{item['name']}: the archive contains nothing below {item.get('prefix', '')!r}")
        record = {"schema": 1, "name": item["name"], "url": item["url"],
                  "archive_sha256": item["sha256"], "prefix": item.get("prefix", ""),
                  "extract": item["extract"],
                  "files": {rel: digest(staging / rel) for rel in sorted(done)}}
        (staging / MARKER).write_text(json.dumps(record, indent=1) + "\n")
        dest = CORPUS / item["name"]
        if dest.is_symlink():
            dest.unlink()
        elif dest.exists():
            shutil.rmtree(dest)
        os.replace(staging, dest)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    log(f"{item['name']}: extracted {len(done)} files into {os.path.relpath(dest, ROOT)}")


class SplitMix64:
    """Fixed 64-bit generator, written out so the bytes do not depend on the Python version."""
    MASK = (1 << 64) - 1

    def __init__(self, seed):
        self.state = seed & self.MASK

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & self.MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        return z ^ (z >> 31)

    def below(self, bound):
        return self.next() % bound

    def pick(self, sequence):
        return sequence[self.next() % len(sequence)]


KEYWORDS = ("auto break case char const continue default do double else enum extern float for goto "
            "if inline int long register restrict return short signed sizeof static struct switch "
            "typedef union unsigned void volatile while _Bool").split()
TYPES = ("int", "unsigned", "long", "unsigned long", "short", "char", "double", "float",
         "const char *", "unsigned char", "long long", "void *")
STEMS = ("accra osu labadi kumasi tamale volta kofi ama kwame abena yaa esi kente adinkra jollof "
         "waakye kenkey banku fufu sarajevo mostar skopje ohrid drina vardar neretva izmir ankara "
         "bosphorus galata burek baklava ajvar sevdah kolo cantonments embassy").split()
OPERATORS = ("+ - * / % & | ^ << >> && || == != < > <= >=").split()
ASSIGN = ("= += -= *= /= %= &= |= ^= <<= >>=").split()
WORDS = ("the frontend reads tokens from one buffer and never looks back past a line "
         "akwaaba merhaba dobrodosli sixty seven lanes of traffic near the embassy").split()
ESCAPES = ("\\n", "\\t", "\\\\", "\\\"", "\\x43", "\\0", "\\101")
CHARS = ("'a'", "'Z'", "'0'", "'\\n'", "'\\t'", "'\\\\'", "'\\''", "'\\x41'", "'\\0'", "L'q'")
INT_SUFFIX = ("", "", "", "u", "U", "l", "L", "ul", "UL", "ll", "LL", "ull")


def synth_identifier(rng):
    shape = rng.below(5)
    stem = rng.pick(STEMS)
    if shape == 0:
        return stem
    if shape == 1:
        return f"{stem}_{rng.pick(STEMS)}"
    if shape == 2:
        return f"{stem}{rng.below(1000)}"
    if shape == 3:
        return f"_{stem}_{rng.below(68)}"
    return f"{stem.capitalize()}{rng.pick(STEMS).capitalize()}"


def synth_integer(rng):
    shape = rng.below(4)
    if shape == 0:
        text = str(rng.below(100000))
    elif shape == 1:
        text = f"0x{rng.next() >> rng.below(60):X}"
    elif shape == 2:
        text = f"0{rng.below(4096):o}"
    else:
        text = str(rng.pick((0, 1, 67, 255, 65535, 2147483647)))
    return text + rng.pick(INT_SUFFIX)


def synth_float(rng):
    shape = rng.below(5)
    if shape == 0:
        return f"{rng.below(1000)}.{rng.below(1000):03d}"
    if shape == 1:
        return f"{rng.below(100)}.{rng.below(100)}e{'-' if rng.below(2) else '+'}{rng.below(38)}"
    if shape == 2:
        return f".{rng.below(10000)}f"
    if shape == 3:
        return f"{rng.below(1000)}e{rng.below(20)}L"
    return f"0x{rng.below(4096):x}.{rng.below(256):x}p{'-' if rng.below(2) else ''}{rng.below(64)}"


def synth_string(rng):
    parts = []
    for _ in range(1 + rng.below(6)):
        parts.append(rng.pick(ESCAPES) if rng.below(5) == 0 else rng.pick(WORDS))
    return '"' + " ".join(parts) + '"'


def synth_operand(rng):
    shape = rng.below(12)
    if shape < 5:
        return synth_identifier(rng)
    if shape < 8:
        return synth_integer(rng)
    if shape == 8:
        return synth_float(rng)
    if shape == 9:
        return rng.pick(CHARS)
    if shape == 10:
        return f"{synth_identifier(rng)}[{rng.below(67)}]"
    return f"{synth_identifier(rng)}->{synth_identifier(rng)}"


def synth_expression(rng):
    parts = [synth_operand(rng)]
    for _ in range(rng.below(5)):
        parts.append(rng.pick(OPERATORS))
        operand = synth_operand(rng)
        parts.append(f"({operand} {rng.pick(OPERATORS)} {synth_operand(rng)})" if rng.below(6) == 0 else operand)
    return " ".join(parts)


def synth_line(rng, depth):
    """Return (text, depth change). Every line is made of valid C preprocessing tokens."""
    indent = "    " * depth
    shape = rng.below(100)
    if shape < 6:
        return f"{indent}/* {' '.join(rng.pick(WORDS) for _ in range(2 + rng.below(9)))} */", 0
    if shape < 12:
        return f"{indent}// {' '.join(rng.pick(WORDS) for _ in range(2 + rng.below(9)))}", 0
    if shape < 15:
        words = [rng.pick(WORDS) for _ in range(12)]
        return (f"{indent}/*\n{indent} * {' '.join(words[:6])}\n"
                f"{indent} * {' '.join(words[6:])}\n{indent} */"), 0
    if shape < 21:
        kind = rng.below(4)
        if kind == 0:
            return f"#define {synth_identifier(rng).upper()} {synth_expression(rng)}", 0
        if kind == 1:
            name = synth_identifier(rng).upper()
            return f"#define {name}(x, y) ((x) {rng.pick(OPERATORS)} (y) {rng.pick(OPERATORS)} {synth_integer(rng)})", 0
        if kind == 2:
            return f"#undef {synth_identifier(rng).upper()}", 0
        return f"#pragma cantonments lane({rng.below(68)})", 0
    if shape < 26 and depth < 6:
        kind = rng.below(4)
        if kind == 0:
            return f"{indent}if ({synth_expression(rng)}) {{", 1
        if kind == 1:
            return f"{indent}while ({synth_expression(rng)}) {{", 1
        if kind == 2:
            name = synth_identifier(rng)
            return f"{indent}for ({name} = 0; {name} < {synth_integer(rng)}; ++{name}) {{", 1
        return f"{indent}do {{", 1
    if shape < 31 and depth > 1:
        return f"{'    ' * (depth - 1)}}}", -1
    if shape < 45:
        return f"{indent}{rng.pick(TYPES)} {synth_identifier(rng)} = {synth_expression(rng)};", 0
    if shape < 50:
        return f"{indent}static const char {synth_identifier(rng)}[] = {synth_string(rng)};", 0
    if shape < 56:
        arguments = ", ".join(synth_operand(rng) for _ in range(rng.below(5)))
        return f"{indent}{synth_identifier(rng)}({arguments});", 0
    if shape < 60:
        return f"{indent}return {synth_expression(rng)};", 0
    if shape < 63:
        return f"{indent}{rng.pick(KEYWORDS)} {rng.pick(KEYWORDS)} {synth_identifier(rng)};", 0
    if shape < 66:
        return f"{indent}{synth_identifier(rng)} = {synth_operand(rng)} ? {synth_operand(rng)} : {synth_operand(rng)};", 0
    if shape < 69:
        return f"{indent}{synth_identifier(rng)}{rng.pick(('++', '--'))}; {synth_identifier(rng)}.{synth_identifier(rng)} = ~{synth_operand(rng)}, !{synth_operand(rng)};", 0
    if shape < 71:
        return "", 0
    return f"{indent}{synth_identifier(rng)} {rng.pick(ASSIGN)} {synth_expression(rng)};", 0


def synthesize(size, seed):
    """At least `size` bytes of ASCII C-like text ending in a newline, fully determined by
    (size, seed, GENERATOR_VERSION). It is lexer input: token-valid, not meant to parse."""
    rng = SplitMix64(seed)
    lines = [f"/* synthetic lexer input: seed {seed}, target {size} bytes, generator {GENERATOR_VERSION} */"]
    total, depth, function = len(lines[0]) + 1, 0, 0
    while total < size:
        if depth == 0:
            text, change = f"{rng.pick(TYPES)} {synth_identifier(rng)}_{function}(int n, const char *text) {{", 1
            function += 1
        else:
            text, change = synth_line(rng, depth)
            if depth + change == 0:
                change = 0
                text = "    return 67;"
            elif rng.below(40) == 0:
                text, change = "    " * depth + "/* end */\n" + "}\n" * depth, -depth
                text = text.rstrip("\n")
        depth += change
        lines.append(text)
        total += len(text) + 1
    lines.append("}\n" * depth if depth else "")
    return ("\n".join(lines)).rstrip("\n").encode("ascii") + b"\n"


def write_synthetic(entries, log):
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    records = []
    for entry in entries:
        data = synthesize(entry["bytes"], entry["seed"])
        actual = hashlib.sha256(data).hexdigest()
        expected = entry.get("sha256", "")
        if expected and actual != expected:
            raise CorpusError(f"synthetic {entry['name']}: generated SHA-256 {actual} differs from the "
                              f"manifest value {expected}; the generator is not reproducing its recorded output")
        target = SYNTHETIC / entry["name"]
        handle, temporary = tempfile.mkstemp(prefix=".synthetic-", dir=SYNTHETIC)
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.replace(temporary, target)
        records.append({"name": entry["name"], "bytes": len(data), "lines": data.count(b"\n"),
                        "seed": entry["seed"], "target_bytes": entry["bytes"], "sha256": actual,
                        "matches_tracked_manifest": bool(expected)})
        log(f"synthetic {entry['name']}: {len(data)} bytes, sha256 {actual}"
            + ("" if expected else " (no expected value in the manifest)"))
    manifest = {"schema": 1, "generator_version": GENERATOR_VERSION, "files": records}
    (SYNTHETIC / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--list", action="store_true", help="show item status and exit; no network")
    parser.add_argument("--only", action="append", metavar="NAME", help="restrict to this item (repeatable)")
    parser.add_argument("--synthetic", action="store_true",
                        help="generate the synthetic lexer inputs instead of fetching; no network")
    options = parser.parse_args(argv)
    log = lambda text: print(text, flush=True)
    try:
        manifest = load_manifest()
        items = manifest["items"]
        if options.only:
            known = {item["name"] for item in items}
            unknown = [name for name in options.only if name not in known]
            if unknown:
                raise CorpusError(f"unknown item {', '.join(unknown)}; known: {', '.join(sorted(known))}")
            items = [item for item in items if item["name"] in options.only]
        if options.list:
            for item in items:
                state, detail = status(item)
                cached = "archive cached" if item["sha256"] and archive_path(item).is_file() else "no archive"
                print(f"{item['name']:30} {state:9} {detail}; {cached}")
            record = SYNTHETIC / "manifest.json"
            for entry in manifest.get("synthetic", []):
                state = "missing"
                if record.is_file() and (SYNTHETIC / entry["name"]).is_file():
                    known = {f["name"]: f["sha256"] for f in json.loads(record.read_text())["files"]}
                    actual = digest(SYNTHETIC / entry["name"])
                    state = "present" if actual == known.get(entry["name"]) == (entry.get("sha256") or actual) else "stale"
                print(f"{'synthetic/' + entry['name']:30} {state}")
            return 0
        if options.synthetic:
            if options.only:
                raise CorpusError("--only does not apply to --synthetic")
            write_synthetic(manifest.get("synthetic", []), log)
            return 0
        failures = []
        for item in items:
            try:
                fetch(item, log)
            except CorpusError as error:
                failures.append(str(error))
                print(f"error: {error}", file=sys.stderr, flush=True)
        if failures:
            print(f"error: {len(failures)} of {len(items)} items failed", file=sys.stderr)
            return 1
        return 0
    except CorpusError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
