#!/bin/bash
# print-two-column.sh [--region us|eu] [--pages 1|2|3]
#
# REFERENCE ONLY. Prints the earlier two-column resume (index-two-column.html, with its
# own frozen data, resume-two-column.json) to two-column.pdf and two-column-preview.png.
# --pages 2 or 3 adds its "Selected Work" pages. Nothing here is checked or kept in step
# with resume.json: the resume is index.html (print.sh, ref-print.sh).

REGION="us"
PAGES=1
while [ $# -gt 0 ]; do
    case "$1" in
        --region) REGION=$2; shift 2 ;;
        --pages) PAGES=$2; shift 2 ;;
        *) echo "Usage: ./print-two-column.sh [--region us|eu] [--pages 1|2|3]"; exit 1 ;;
    esac
done

cd "$(dirname "$0")" || exit 1
. tools/common.sh
find_chrome

PORT=8989
fuser -k $PORT/tcp > /dev/null 2>&1 || true
python3 -m http.server $PORT > /dev/null 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID > /dev/null 2>&1' EXIT
sleep 2

NAME="two-column"
"$CHROME_BIN" --no-sandbox --headless --disable-gpu --print-to-pdf="$NAME.pdf" --no-margins --virtual-time-budget=5000 "http://localhost:$PORT/index-two-column.html?region=$REGION&pages=$PAGES" 2>/dev/null
[ -s "$NAME.pdf" ] || { echo "Error: $NAME.pdf was not generated."; exit 1; }
command -v pdftoppm &> /dev/null && pdftoppm "$NAME.pdf" "$NAME-preview" -png -rx 300 -ry 300 -singlefile
echo "Saved the earlier two-column design to $(pwd)/$NAME.pdf ($(pdfinfo "$NAME.pdf" 2>/dev/null | awk '/^Pages:/ {print $2}') page(s))"
