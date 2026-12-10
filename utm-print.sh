#!/bin/bash
# utm-print.sh <ref-name> [job-url] [--region us|eu] [--lead <name>]
#
# Prints resume-<ref>.pdf (+ -preview.png pages) whose QR code and site links carry a
# campaign tag instead of a job link: utm_source=resume&utm_campaign=<ref> (and
# utm_content=<job-url> on the written links). For a resume handed out somewhere, not
# sent for one job: for a job, use ref-print.sh with its link code.
# The PDF is read back (check-extract.sh); no Word or plain version is written.

REF=$1
if [ -z "$REF" ] || [[ "$REF" == -* ]]; then
    echo "Usage: ./utm-print.sh <ref-name> [job-url] [--region us|eu] [--lead <name>]"
    exit 1
fi
shift
JOB_URL=""
if [ $# -gt 0 ] && [[ "$1" != --* ]]; then JOB_URL=$1; shift; fi
REGION="us"
LEAD=""
while [ $# -gt 0 ]; do
    case "$1" in
        --region) REGION=$2; shift 2 ;;
        --lead) LEAD=$2; shift 2 ;;
        *) echo "Error: unknown option $1"; exit 1 ;;
    esac
done
if [ "$REGION" != "us" ] && [ "$REGION" != "eu" ]; then
    echo "Error: --region must be us or eu."
    exit 1
fi
if ! [[ "$REF" =~ ^[A-Za-z0-9_-]+$ ]]; then
    echo "Error: the ref name may hold letters, digits, - and _ only."
    exit 1
fi

cd "$(dirname "$0")" || exit 1
. tools/common.sh
python3 tools/resume_data.py --region "$REGION" --lead "$LEAD" > /dev/null || exit 1
find_chrome

urlencode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$1"; }
QUERY="ref=$REF&region=$REGION"
[ -n "$JOB_URL" ] && QUERY="$QUERY&job=$(urlencode "$JOB_URL")"
[ -n "$LEAD" ] && QUERY="$QUERY&lead=$LEAD"

PORT=8989
echo "Starting temporary server for $REF..."
fuser -k $PORT/tcp > /dev/null 2>&1 || true
python3 -m http.server $PORT > /dev/null 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID > /dev/null 2>&1' EXIT
sleep 2

NAME="resume-$REF"
print_pdf "$NAME" "http://localhost:$PORT/index.html?$QUERY" || { echo "Error: $NAME.pdf was not generated."; exit 1; }
ARGS=(--region "$REGION")
[ -n "$LEAD" ] && ARGS+=(--lead "$LEAD")
./check-extract.sh "$NAME.pdf" "${ARGS[@]}"
STATUS=$?

echo "---------------------------------"
echo "Saved to: $(pwd)/$NAME.pdf (QR -> https://www.andreadecandia.com/?utm_source=resume&utm_campaign=$REF)"
echo "---------------------------------"
exit $STATUS
