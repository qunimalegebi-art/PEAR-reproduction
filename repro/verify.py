"""Verify archived PEAR sources and optionally streamed checkpoint shards."""
import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "来源" / "PEAR_复现审查_20261126"
UPSTREAM = HERE.parent / "upstream"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(path, size, expected):
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", nargs=2, metavar=("base|libero|final", "DIRECTORY"))
    args = parser.parse_args()
    sources = read_json(EVIDENCE / "source_manifest.json")["sources"]
    for row in sources:
        check(EVIDENCE / row["file"], row["bytes"], row["sha256"])
    audited = read_json(EVIDENCE / "official_git_blobs.json")["files"]
    for row in audited:
        if (UPSTREAM / row["path"]).read_bytes() != (EVIDENCE / row["file"]).read_bytes():
            raise ValueError(f"Upstream source differs from archive: {row['path']}")
    models = {m["key"]: m for m in read_json(EVIDENCE / "hf_model_locks.json")["models"]}
    for key, model in models.items():
        expected = [f"MODEL_REPO={model['model']}", f"MODEL_REVISION={model['revision']}"]
        if (HERE / "models" / (key + ".sh")).read_text().splitlines() != expected:
            raise ValueError(f"Download configuration differs: {key}")
    print(f"Verified {len(sources)} archive files, {len(audited)} source files and {len(models)} model identities.")
    if args.weights:
        key, directory = args.weights
        if key not in models:
            parser.error("Choose base, libero or final.")
        meta = read_json(EVIDENCE / f"hf_{key}_api.json")
        shards = [f for f in meta["siblings"] if f["rfilename"].endswith(".safetensors")]
        if meta["sha"] != models[key]["revision"] or len(shards) != models[key]["weight_files"]:
            raise ValueError(f"Inconsistent model metadata: {key}")
        for shard in shards:
            check(Path(directory) / shard["rfilename"], shard["size"], shard["lfs"]["sha256"])
        print(f"Verified {len(shards)} weight shards for {meta['id']} at {meta['sha']}.")


if __name__ == "__main__":
    main()
