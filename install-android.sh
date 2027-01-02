#!/data/data/com.termux/files/usr/bin/bash
# Run inside Termux from this folder. Then add the Termux:Widget shortcut.
set -e
APP="$(cd "$(dirname "$0")" && pwd)"
# A Miscreant that is still running would keep serving the old code, so stop it first
pkill -f 'python3? local\.py' 2>/dev/null || true
pkill -f 'llama-server .*--port 8081' 2>/dev/null || true
pkg install -y python llama-cpp
[ -d ~/storage ] || termux-setup-storage
mkdir -p ~/.shortcuts
cat > ~/.shortcuts/Miscreant <<END
#!/data/data/com.termux/files/usr/bin/bash
cd "$APP"
URL=http://127.0.0.1:8080
if curl -s -o /dev/null \$URL; then
  termux-open-url \$URL
else
  termux-wake-lock
  (sleep 3; termux-open-url \$URL) &
  python local.py "\$HOME/storage/shared/Documents/A.I. - Models"
fi
END
chmod 700 ~/.shortcuts/Miscreant
mkdir -p ~/.shortcuts/icons
cp "$APP/icon.png" ~/.shortcuts/icons/Miscreant.png
echo "Done. Add the Miscreant shortcut with Termux:Widget."
