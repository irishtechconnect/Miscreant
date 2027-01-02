#!/bin/bash
APP="$(cd "$(dirname "$0")" && pwd)"
URL=http://127.0.0.1:8080
if (exec 3<>/dev/tcp/127.0.0.1/8080) 2>/dev/null; then xdg-open "$URL"; exit; fi
BIN="$(find "$APP/llama" -name llama-server -type f 2>/dev/null | head -1)"
[ -n "$BIN" ] && export PATH="$(dirname "$BIN"):$PATH" LD_LIBRARY_PATH="$(dirname "$BIN")"
(sleep 2; xdg-open "$URL") >/dev/null 2>&1 &
MODELS="$HOME/A.I./LLM/Models"
[ -d "$MODELS" ] || MODELS="$APP/models"
exec python3 "$APP/local.py" "$MODELS"
