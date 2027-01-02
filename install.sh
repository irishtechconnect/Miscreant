#!/bin/bash
# One-time setup: fetches llama.cpp if needed and adds a Miscreant launcher.
set -e
APP="$(cd "$(dirname "$0")" && pwd)"
# A Miscreant that is still running would keep serving the old code, so stop it first
pkill -f "$APP/local.py" 2>/dev/null || true
pkill -f 'llama-server .*--port 8081' 2>/dev/null || true
if ! command -v llama-server >/dev/null && [ -z "$(find "$APP/llama" -name llama-server 2>/dev/null)" ]; then
  echo "Downloading llama.cpp..."
  python3 - "$APP" <<'PY'
import json, platform, sys, tarfile, urllib.request
app = sys.argv[1]
end = "bin-ubuntu-arm64.tar.gz" if platform.machine() == "aarch64" else "bin-ubuntu-x64.tar.gz"
rel = json.load(urllib.request.urlopen("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"))
url = next(a["browser_download_url"] for r in rel for a in r["assets"] if a["name"].endswith(end))
print(url)
path, _ = urllib.request.urlretrieve(url, app + "/llama.tar.gz")
with tarfile.open(path) as t:
    t.extractall(app + "/llama", filter="data")
PY
  rm "$APP/llama.tar.gz"
fi
chmod +x "$APP/start.sh"
mkdir -p "$HOME/.local/share/applications"
ENTRY="$HOME/.local/share/applications/miscreant.desktop"
cat > "$ENTRY" <<END
[Desktop Entry]
Type=Application
Name=Miscreant
Exec="$APP/start.sh"
Icon=$APP/icon.png
Terminal=true
Categories=Utility;
END
DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
[ -d "$DESK" ] && cp "$ENTRY" "$DESK/" && chmod +x "$DESK/miscreant.desktop"
echo "Done. Click the Miscreant icon, or run: $APP/start.sh"
