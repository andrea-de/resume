# Shared by print.sh, ref-print.sh, utm-print.sh, print-two-column.sh and make-plain.sh (sourced, not run).

# find_chrome: sets CHROME_BIN to Chrome, Chromium or Playwright's headless_shell; exits if none.
find_chrome() {
    CHROME_BIN=""
    if command -v google-chrome &> /dev/null; then
        CHROME_BIN="google-chrome"
    elif command -v chromium &> /dev/null; then
        CHROME_BIN="chromium"
    else
        CHROME_BIN=$(find "$HOME/.cache/ms-playwright" -name "headless_shell" -type f 2>/dev/null | head -n 1)
    fi
    if [ -z "$CHROME_BIN" ]; then
        echo "Error: No Chrome or headless_shell binary found."
        exit 1
    fi
}

# print_pdf <name> <url>: <name>.pdf from the page, and its pages as images:
# <name>-preview.png (page 1), <name>-preview-2.png, <name>-preview-3.png ...
# --no-pdf-header-footer: the page sets its own margins (@page), and Chromium would
# otherwise print its date / URL lines into them.
print_pdf() {
    local NAME=$1 URL=$2
    echo "Generating $NAME.pdf..."
    "$CHROME_BIN" --no-sandbox --headless --disable-gpu --print-to-pdf="$NAME.pdf" --no-margins --no-pdf-header-footer --virtual-time-budget=5000 "$URL" 2>/dev/null
    [ -s "$NAME.pdf" ] || return 1
    echo "Generating $NAME-preview.png..."
    rm -f "$NAME"-preview-[0-9].png
    if command -v pdftoppm &> /dev/null; then
        pdftoppm "$NAME.pdf" "$NAME-preview" -png -rx 300 -ry 300 -singlefile
        local PAGES PAGE
        PAGES=$(pdfinfo "$NAME.pdf" 2>/dev/null | awk '/^Pages:/ {print $2}')
        for ((PAGE = 2; PAGE <= ${PAGES:-1}; PAGE++)); do
            pdftoppm "$NAME.pdf" "$NAME-preview-$PAGE" -png -rx 300 -ry 300 -f "$PAGE" -l "$PAGE" -singlefile
        done
    else
        "$CHROME_BIN" --no-sandbox --headless --screenshot="$NAME-preview.png" --window-size=1200,1650 --virtual-time-budget=5000 "$URL" 2>/dev/null
    fi
}

# after_print <name> <region> [variant] [location] [code] [lead]: what every print ends with.
# Reads <name>.pdf back as text (check-extract.sh), then writes the plain versions,
# <name>.docx and <name>-plain.pdf (make-plain.sh), which are checked the same way.
# Returns non-zero when a check or a step failed; the files that were made are kept.
after_print() {
    local NAME=$1 ARGS=(--region "$2") STATUS=0
    [ -n "$3" ] && ARGS+=(--variant "$3")
    [ -n "$4" ] && ARGS+=(--location "$4")
    [ -n "$5" ] && ARGS+=(--code "$5")
    [ -n "$6" ] && ARGS+=(--lead "$6")
    ./check-extract.sh "$NAME.pdf" "${ARGS[@]}" || STATUS=1
    ./make-plain.sh "$NAME" "${ARGS[@]}" || STATUS=1
    return $STATUS
}
