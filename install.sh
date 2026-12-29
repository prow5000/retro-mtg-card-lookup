#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$SCRIPT_DIR/mtg"

if [ ! -f "$SRC" ]; then
  echo "Error: mtg executable not found at $SRC" >&2
  exit 1
fi

if [ "$(id -u)" -eq 0 ]; then
  DEST_DIR="/usr/local/bin"
else
  DEST_DIR="${PREFIX:-$HOME/.local/bin}"
fi

mkdir -p "$DEST_DIR"
install -m 0755 "$SRC" "$DEST_DIR/mtg"

echo "Installed mtg to $DEST_DIR/mtg"

case ":$PATH:" in
  *":$DEST_DIR:"*) ;;
  *)
    echo "Note: $DEST_DIR is not in your PATH. Add this to ~/.bashrc:"
    echo "  export PATH=\"$DEST_DIR:\$PATH\""
    ;;
esac

if ! command -v chafa >/dev/null 2>&1; then
  echo "Optional: install 'chafa' if you want --style photo ASCII card art:"
  echo "  sudo apt update && sudo apt install -y chafa"
fi

echo "Run 'mtg' for interactive Kaypro mode, or 'mtg --party' for attract mode."
