"""Downloads llama.cpp (official Windows CPU build) into the llama folder beside this file."""
import json, shutil, sys, urllib.request, zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent
API = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"

try:
    with urllib.request.urlopen(API, timeout=60) as r:
        releases = json.load(r)
    asset = next(a for rel in releases for a in rel["assets"]
                 if a["name"].endswith("bin-win-cpu-x64.zip"))
    print("Downloading", asset["name"], f"({asset['size'] / 1e6:.0f} MB)...")
    zip_path = APP / "llama.zip"
    with urllib.request.urlopen(asset["browser_download_url"], timeout=60) as r, open(zip_path, "wb") as f:
        shutil.copyfileobj(r, f)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(APP / "llama")
    zip_path.unlink()
    if not list((APP / "llama").rglob("llama-server.exe")):
        sys.exit("The download did not contain llama-server.exe.")
    print("llama.cpp is ready.")
except (OSError, StopIteration, zipfile.BadZipFile) as e:
    sys.exit(f"Could not download llama.cpp: {e!r}")
