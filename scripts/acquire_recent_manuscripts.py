
import hashlib
import json
import shutil

from pathlib import Path
from datetime import datetime, timezone

HOME = Path.home()
ROOT = HOME / "flyxion-corpus"
QUARANTINE = HOME / "corpus-quarantine"

DEST = ROOT / "imports/local"
MANIFEST = ROOT / "metadata/incremental-acquisition-v1.jsonl"

TARGETS = [
    "antivenom/economics/participatory-economies-at-scale.tex",
    "operating-systems/unfinished-commodity/unfinished-commodity.tex",
    "research/attrition-of-human-capability.tex",
    "research/counterfeiting-of-participation-source/counterfeiting-of-participation.tex",
    "admissibility-lab/partial-evaluation-without-semantic-guarantees.tex",
    "research/commercial-attenuation-of-material-utility.tex",
    "research/conversion-pathways-in-food-systems.tex",
    "reference-geometry/preservation-of-heterogeneity/preservation-of-heterogeneity.tex",
    "research/relationally-preservative-compression.tex",
]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def excluded(path):
    return any(
        "quarantine" in part.casefold()
        or "quaranteen" in part.casefold()
        for part in path.resolve().parts
    )

assert ROOT.is_dir()
assert QUARANTINE.is_dir()
assert not MANIFEST.exists()
assert len(TARGETS) == len(set(TARGETS)) == 9

# Read quarantined files only to establish a content denylist.
# No quarantined content is copied or incorporated.

denied_hashes = {
    digest(p)
    for p in QUARANTINE.rglob("*")
    if p.is_file()
    and not p.is_symlink()
    and p.suffix.casefold() == ".tex"
}

print("Excluded content hashes:", len(denied_hashes))

existing = {
    digest(p)
    for p in ROOT.rglob("*.tex")
    if p.is_file() and ".git" not in p.parts
}

print("Existing unique TeX hashes:", len(existing))

records = []
seen = set()

# Validate the entire acquisition before copying anything.

for relative in TARGETS:
    source = HOME / relative
    destination = DEST / relative

    assert source.is_file(), source
    assert not excluded(source), source
    assert not excluded(destination), destination

    assert destination.resolve().is_relative_to(
        DEST.resolve()
    )

    assert not destination.exists(), destination
    assert not destination.is_symlink(), destination

    sha = digest(source)

    assert sha not in denied_hashes, source
    assert sha not in existing, source
    assert sha not in seen, source

    seen.add(sha)

    records.append({
        "version": "incremental-acquisition-v1",
        "source_path": str(source),
        "corpus_path": str(destination.relative_to(ROOT)),
        "repository": relative.split("/")[0],
        "repository_relative_path": relative.split("/", 1)[1],
        "file_sha256": sha,
        "bytes": source.stat().st_size,
        "authorial_acquisition_approved": True,
        "quarantine_hash_match": False,
        "bibliographic_identity_verified": False,
        "composition_date_verified": False,
        "acquired_at": datetime.now(timezone.utc).isoformat(),
    })

    print(f"Validated: {relative}")

assert len(records) == 9

# Copy only the explicitly approved files.

for r in records:
    source = Path(r["source_path"])
    destination = ROOT / r["corpus_path"]

    assert digest(source) == r["file_sha256"]

    destination.parent.mkdir(parents=True, exist_ok=True)

    with source.open("rb") as src:
        with destination.open("xb") as dst:
            shutil.copyfileobj(src, dst)

    assert digest(destination) == r["file_sha256"]

    print(f"Acquired: {r['corpus_path']}")

MANIFEST.parent.mkdir(parents=True, exist_ok=True)

with MANIFEST.open("x") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print("\nAcquired manuscripts:", len(records))
print("Acquired bytes:", sum(r["bytes"] for r in records))
print("Manifest:", MANIFEST)
print("Manifest SHA256:", digest(MANIFEST))
print("Quarantined files acquired: 0")

