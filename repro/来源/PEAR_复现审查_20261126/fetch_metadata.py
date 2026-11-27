"""Archive small public model metadata only; never download weights or run a model."""
import concurrent.futures
import datetime
import hashlib
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
MODELS = [
    ("base", "Qwen/Qwen3.8-27B", "1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0"),
    ("libero", "mit-han-lab/Qwen3.8-27B-PEAR-LIBERO_only", "63e96d966ad0af83f4eb63b79b94cadb06289bea"),
    ("final", "mit-han-lab/Qwen3.8-27B-PEAR", "65176e435e5fa80a059ebfafaf8215e6ad00a83e"),
]
def read_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PEAR-reproduction-source-audit"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()
def inspect(item):
    key, name, revision = item
    endpoint = f"https://huggingface.co/api/models/{name}"
    if revision:
        endpoint += f"/revision/{revision}"
    endpoint += "?blobs=true"
    raw = read_url(endpoint)
    meta = json.loads(raw)
    (ROOT / f"hf_{key}_api.json").write_bytes(raw)
    revision = meta["sha"]
    files = []
    for filename in ("config.json", "generation_config.json", "model.safetensors.index.json", "chat_template.jinja"):
        url = f"https://huggingface.co/{name}/resolve/{revision}/{filename}"
        try:
            data = read_url(url)
            output = f"hf_{key}_{filename.replace('/', '__')}.txt"
            (ROOT / output).write_bytes(data)
            files.append({"file": output, "url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        except Exception as exc:
            files.append({"url": url, "error": str(exc)})
    tensors = [x for x in meta.get("siblings", []) if x["rfilename"].endswith(".safetensors")]
    return {"key": key, "model": name, "revision": revision, "private": meta.get("private"), "gated": meta.get("gated"), "files": files, "weight_files": len(tensors), "weight_bytes": sum(x.get("size",0) for x in tensors), "api_url": endpoint}
results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for item, future in zip(MODELS, [pool.submit(inspect, x) for x in MODELS]):
        try:
            results.append(future.result())
        except Exception as exc:
            results.append({"key": item[0], "error": str(exc)})
result = {"checked_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(), "downloaded_weights": False, "models": results}
(ROOT / "hf_model_locks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))

