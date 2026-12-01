import json
import os
import shutil
import stat
import tarfile
import urllib.request
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SF_DIR = os.path.join(BASE_DIR, "sf_bin")


def main():
    if os.path.exists(SF_DIR):
        shutil.rmtree(SF_DIR, ignore_errors=True)
    os.makedirs(SF_DIR, exist_ok=True)

    api_url = "https://api.github.com/repos/official-stockfish/Stockfish/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})

    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        assets = data.get("assets", [])

    candidates = []
    for a in assets:
        name = a.get("name", "")
        lower = name.lower()
        if not name.endswith((".tar", ".tar.gz", ".tgz", ".zip")):
            continue
        if any(bad in lower for bad in ("arm64", "aarch64", "android", "apple", "macos", "osx", "windows", ".exe")):
            continue
        if "linux" in lower or "ubuntu" in lower or "x86-64" in lower or "x86_64" in lower:
            score = 0
            if "x86-64-sse41-popcnt" in lower or "x86-64-modern" in lower:
                score = 100
            elif "x86-64-avx2" in lower:
                score = 90
            elif "x86-64-vnni512" in lower or "x86-64-avx512" in lower:
                score = 70
            elif "x86-64" in lower:
                score = 80
            candidates.append((score, name, a.get("browser_download_url")))

    candidates.sort(key=lambda x: x[0], reverse=True)
    print("[fetch_stockfish] x86-64 candidates:", [(c[0], c[1]) for c in candidates], flush=True)

    if not candidates:
        raise RuntimeError("No x86-64 Linux Stockfish asset found in latest release!")

    _, asset_name, asset_url = candidates[0]
    archive_path = os.path.join(SF_DIR, asset_name)
    print(f"[fetch_stockfish] Downloading {asset_url}", flush=True)

    dl_req = urllib.request.Request(asset_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(dl_req, timeout=90) as r, open(archive_path, "wb") as f:
        shutil.copyfileobj(r, f)

    if archive_path.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(SF_DIR)
    else:
        with tarfile.open(archive_path, "r:*") as tf:
            tf.extractall(SF_DIR)

    found_any = False
    for root, _, files in os.walk(SF_DIR):
        for fname in files:
            fpath = os.path.join(root, fname)
            lower = fname.lower()
            if "stockfish" in lower and not lower.endswith((".tar", ".gz", ".tgz", ".zip", ".nnue", ".txt", ".md")):
                os.chmod(fpath, os.stat(fpath).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                print(f"[fetch_stockfish] Ready binary: {fpath}", flush=True)
                found_any = True

    if not found_any:
        raise RuntimeError("Extracted archive but no stockfish binary found!")


if __name__ == "__main__":
    main()
