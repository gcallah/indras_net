#!/bin/bash
# Renders an HTML page to a 1200x630 PNG with headless Chrome: the size
# Open Graph (link preview) images use. Run by `make images/og-image.png`.
# Usage: og_image.sh <source.html> <output.png>
set -euo pipefail

SRC="$1"
OUT="$2"
WIDTH=1200
HEIGHT=630
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

if [ ! -x "$CHROME" ]
then
    CHROME="$(command -v google-chrome || command -v chromium || true)"
fi
if [ -z "$CHROME" ]
then
    echo "Can't find Chrome: set CHROME to its path."
    exit 1
fi

"$CHROME" --headless=new --hide-scrollbars --disable-gpu \
    --window-size="$WIDTH,$HEIGHT" --screenshot="$(pwd)/$OUT" \
    "file://$(cd "$(dirname "$SRC")" && pwd)/$(basename "$SRC")" 2>/dev/null
echo "Wrote $OUT."
