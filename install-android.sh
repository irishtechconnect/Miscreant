#!/data/data/com.termux/files/usr/bin/bash
# Run inside Termux from this folder. Then add the Termux:Widget shortcut.
set -e
APP="$(cd "$(dirname "$0")" && pwd)"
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
