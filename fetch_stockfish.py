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
    os.makedirs(SF_DIR, exist_ok=True)
    api_url = "https://api.github.com/repos/official-stockfish/Stockfish/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})

    asset_url = None
    asset_name = None
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assets = data.get("assets", [])
            preferred_order = [
                "stockfish-ubuntu-x86-64.tar",
                "stockfish-linux-x86-64.tar.gz",
                "stockfish-ubuntu-x86-64-avx2.tar",
            ]
            for pref in preferred_order:
                for a in assets:
                    name = a.get("name", "")
                    if pref in name and name.endswith((".tar", ".tar.gz", ".tgz", ".zip")):
                        asset_url = a.get("browser_download_url")
                        asset_name = name
                        break
                if asset_url:
                    break

            if not asset_url:
                for a in assets:
                    name = a.get("name", "").lower()
                    if "linux" in name or "ubuntu" in name:
                        if name.endswith((".tar", ".tar.gz", ".tgz", ".zip")):
                            asset_url = a.get("browser_download_url")
                            asset_name = a.get("name")
                            break
    except Exception as e:
        print(f"[fetch_stockfish] API lookup failed: {e}", flush=True)
        return

    if not asset_url:
        print("[fetch_stockfish] No Linux Stockfish asset found.", flush=True)
        return

    archive_path = os.path.join(SF_DIR, asset_name or "sf_archive")
    print(f"[fetch_stockfish] Downloading {asset_url}", flush=True)
    try:
        dl_req = urllib.request.Request(asset_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(dl_req, timeout=60) as r, open(archive_path, "wb") as f:
            shutil.copyfileobj(r, f)
    except Exception as e:
        print(f"[fetch_stockfish] Download failed: {e}", flush=True)
        return

    try:
        if archive_path.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(SF_DIR)
        else:
            with tarfile.open(archive_path, "r:*") as tf:
                tf.extractall(SF_DIR)
    except Exception as e:
        print(f"[fetch_stockfish] Extract failed: {e}", flush=True)
        return

    for root, _, files in os.walk(SF_DIR):
        for fname in files:
            fpath = os.path.join(root, fname)
            lower = fname.lower()
            if "stockfish" in lower and not lower.endswith((".tar", ".gz", ".tgz", ".zip", ".nnue", ".txt", ".md")):
                try:
                    os.chmod(fpath, os.stat(fpath).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    print(f"[fetch_stockfish] Ready binary: {fpath}", flush=True)
                except Exception as e:
                    print(f"[fetch_stockfish] chmod failed on {fpath}: {e}", flush=True)


if __name__ == "__main__":
    main()
