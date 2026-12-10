#!/bin/bash
# check-extract.sh <file.pdf|file.docx> [--plain] [--region us|eu] [--lead <name>] [--variant <name>] [--location <text>] [--code <code>]
#
# Reads a printed resume back the way software does (pdftotext) and compares it with
# resume.json: name and title line at the top, email / phone / site / LinkedIn / GitHub /
# citizenship whole and only this region's phone, the stat tiles, then the whole body as
# one run in document order (summary, skills, every employer with its bullets and
# projects, additional projects, education), on the expected number of pages (3).
# Exits 1 with the list of what is wrong. print.sh and ref-print.sh run it after every
# print; pass the same --region / --lead / --variant / --location / --code the print used.
# Details: tools/check_extract.py
FILE=$1
[ -n "$FILE" ] && [ -f "$FILE" ] && FILE=$(realpath "$FILE")
shift
cd "$(dirname "$0")" || exit 1
exec python3 tools/check_extract.py "$FILE" "$@"
