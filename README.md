# Resume Project

A three-page, one-column resume: `index.html` (**Petite-Vue**, plain CSS) renders the texts
of `resume.json`, with icons from `icons.json`, and headless Chromium prints it. Every text
on the page is in `resume.json`; `index.html` holds the layout only.

## Quick View
![Resume Preview](./resume-preview.png)

Pages 2 and 3: `resume-preview-2.png`, `resume-preview-3.png`.

## How to View Locally
Because it fetches JSON, it **must be served via a web server**:

```bash
python3 -m http.server      # or: npx serve .
```

Then open `http://localhost:8000/index.html`. URL params choose the version, the same ones
the print scripts pass: `?region=eu`, `?lead=fde`, `?code=k7q`, `?variant=<name>`,
`?location=<text>`, `?ref=<name>`, `?qrColor=`, `?qrShape=`, `?qrStyle=square`.

---

## How to Print (PDF, PNG, Word, plain PDF)
One command prints the designed PDF, a PNG preview of each page, a Word file and a plain
PDF, then reads each back as text and fails if any reads wrong. It requires **Google
Chrome** or Chromium (Playwright's headless shell in `~/.cache/ms-playwright` is found too), **poppler-utils** (`pdftoppm`, `pdftotext`, `pdfinfo`) and
**python3** with `venv` (the first run creates `.venv/` with python-docx, gitignored).

### Generate the standard version:
```bash
./print.sh                 # title line: Senior AI Engineer · Product Engineer · Forward Deployed Engineer
./print.sh --lead fde      # title line: Senior AI Engineer · Forward Deployed Engineer · Product Engineer
```

This prints two versions from the same `resume.json`:
- `resume.pdf` (three pages) with `resume-preview.png`, `resume-preview-2.png`,
  `resume-preview-3.png`: the US version, with the US phone number and "US citizen".
- `cv.pdf` and its previews: the European version, the same page with the Spanish phone
  number and "EU citizen" (`index.html?region=eu`). andreadecandia.com serves it to
  visitors in Europe.
- `resume.docx`, `resume-plain.pdf`, `cv.docx`, `cv-plain.pdf`: the same text for software
  that reads resumes (see [Word file and plain PDF](#word-file-and-plain-pdf)).

`./print.sh --location "City, Country"` adds a location row to both (`--eu-location` gives
the European version its own); see [Location](#location).

### Generate a custom version for tracking:
This will append tracking parameters to your website links (`?utm_source=resume&utm_campaign=REF_NAME`).

```bash
./utm-print.sh <ref-name> [job-url] [--region us|eu] [--lead <name>]
# Example: ./utm-print.sh bobby-at-apple "https://jobs.apple.com/..."
```

This will output `resume-REF_NAME.pdf` and its `-preview` images, read back by
`check-extract.sh`.

### Generate a version for a personal job link (QR code):
Andrea's site hands out personal job links: the site API returns a 3-character code, and
`https://www.andreadecandia.com/r/<code>` is the link for that company. `ref-print.sh` prints a
resume whose QR code (the white tile in the header), site link and name point to that link.

```bash
./ref-print.sh <code> [--region us|eu] [--color <hex>] [--logo-shape <path|url>] [--brand <name>]
               [--lead <name>] [--variant <name>] [--location "<text>"]
# Examples:
./ref-print.sh k7q                                        # US number, default teal QR
./ref-print.sh k7q --region eu                            # Spanish number, "EU citizen"
./ref-print.sh k7q --lead fde                             # Forward Deployed Engineer second in the title line
./ref-print.sh k7q --color 0b5fff                         # brand-colored QR
./ref-print.sh k7q --color c2410c --logo-shape shape.svg  # the dots form a silhouette
./ref-print.sh k7q --brand stripe                         # the company's logo and color, looked up
./ref-print.sh k7q --variant acme                         # text tailored in variants/acme.json
./ref-print.sh k7q --variant two-page                     # the two-page cut (see Earlier designs)
./ref-print.sh k7q --location "Springfield, USA"          # with a location row
```

This will output (all gitignored):
- `resume-<code>.pdf`
- `resume-<code>-preview.png` (page 1), `-preview-2.png`, `-preview-3.png`
- `resume-<code>.docx`
- `resume-<code>-plain.pdf`

`--variant <name>` prints the text of `variants/<name>.json` in place of the generic one
(see [Variants](#variants-one-application-one-file)); an unknown name stops the script.

The code must be exactly 3 lowercase letters or digits. A local `--logo-shape` file is copied into
the repo as `.qr-logo-*` while printing (the page can only load files the print server can see) and
removed afterwards.

`--brand <name>` does the logo-in-dots lookup for you (made for agents): it finds the company in
[Simple Icons](https://simpleicons.org) (CC0 brand silhouettes: one SVG path plus the official brand
hex each), pinned to `simple-icons@16.30.0` on jsDelivr (`data/simple-icons.json` for the colors,
`icons/<slug>.svg` for the shape), and uses them as `--logo-shape` and `--color`. The name is
matched by Simple Icons' own slug rules (lowercase; `+` → `plus`, `.` → `dot`, `&` → `and`; accents
dropped; anything else not a-z/0-9 removed, so `"AT&T"` → `atandt`, `"Citroën"` → `citroen`), then
by title or alias, case-insensitively. Downloads are cached in `.brand-cache/` (gitignored).
- An explicit `--color` beats the brand color.
- A brand color under 4.5:1 on white (Spotify's green, McDonald's yellow…) prints near-black with
  a grey tint; the script says so.
- Not found (or offline): a note, and a plain QR in `--color` if given, else the default teal. A
  missing brand never stops the print.
- Brand logos are trademarks: only for a one-off resume sent to that company, never published.

---

## Content

All of it is in `resume.json`, in the order it prints:

| key | what it is |
| --- | --- |
| `personalInfo` | `name` (the header), `website` (the name's link) |
| `titles` | the title line under the name, joined with ` · ` |
| `leads` | other orders of the title line, by name: `--lead fde` / `?lead=fde` |
| `contact` | the header's contacts: `icon` (a key of `icons.json`), `text`, `href`, and `region` (`us` / `eu`) on the two phone numbers, so a print carries one of them, never both |
| `citizenship` | `us` / `eu`: the last contact slot, by region ("US citizen" / "EU citizen") |
| `tiles` | the five stat tiles: `icon` (`calendar`, `building`, `database`, `rocket`, `pipeline`: `TILE_ICONS` in `index.html`), `value`, `caption` |
| `summary` | the Summary paragraph |
| `skills` | the Skills lines: `label`, `text` |
| `experience` | the employers: `title`, `company`, `time`, `about` (the italic line), `bullets`, `projects` |
| a project | `title`, `time`, `summary` (italic line), `link` (`text`, `href`: printed after the summary), `sections` (`label` + `text` lines: Problem, Built, AI, Scale, Result...; a `Result` or `Scale` line is tinted), `stack` (the Tech line) |
| `additionalProjects` | projects printed under their own heading, each with its `company` |
| `education` | `school`, `degrees`, `coursework` |

Dates are years only. A project never splits across two pages, so a longer text can move a
whole project to the next page: after an edit, print and look at all three pages
(`check-extract.sh` fails a print that is not exactly three pages).

A compound that must not break at its hyphen ("app-server") is listed in `NOWRAP` in
`index.html`: broken across lines, software reads it back as two words.

### Title line
The default is `titles`. `leads` holds named alternatives; `--lead <name>` on `print.sh`,
`ref-print.sh` and `utm-print.sh`, `?lead=<name>` on the page, or `"lead"` in a variant
selects one. An unknown name stops the print.

### Region
`--region us` (default) prints the US phone and "US citizen"; `--region eu` the Spanish
number and "EU citizen". Nothing else differs: `cv.pdf` is the `eu` print of the same page.

### Location
The resume shows no location by default: the row is absent, not hidden. It appears only
when asked for, as free text: `--location "<text>"` on `print.sh` and `ref-print.sh`,
`"location"` in a variant file, or `index.html?location=<text>`. The command line wins
over the variant. It takes a third contact row; the band tightens its spacing so the page
breaks stay where they are.

### Variants: one application, one file
`variants/<name>.json` replaces the title line, the summary, the skills, the tiles, a
job's about line, bullets and projects, the additional projects, and sets the location,
for one application, without touching `resume.json`. The files are **gitignored** (this
repo is public); only `variants/README.md`, which has the format and the rules,
`variants/example.json` and `variants/two-page.json` are committed. Select one with
`./ref-print.sh <code> --variant <name>` or `index.html?variant=<name>`. What a variant
replaces is absent from every output.

---

## Earlier designs (reference, not the resume)

Kept so they can be looked at or printed; neither is what `print.sh` produces.

- **Two-column, one page** (the design before the one-column resume):
  `index-two-column.html` with its own frozen data, `resume-two-column.json`.
  `./print-two-column.sh [--region us|eu] [--pages 1|2|3]` writes `two-column.pdf` and
  `two-column-preview.png` (gitignored). It is not checked, has no Word or plain version,
  and does not follow `resume.json`; the old variant format (chips, bullets by scope)
  applied to this page only.
- **Two-page cut of the one-column resume**: `variants/two-page.json`, a variant that
  shortens the skills, merges and drops projects, and leaves out the last employer,
  Additional projects and the coursework line. `./ref-print.sh <code> --variant two-page`
  prints it on two pages (`"pages": 2` in the file is what `check-extract.sh` then
  expects, and sets the type a little smaller). Its texts are its own copy: when
  `resume.json` changes, this file does not follow.

---

## Reading by software

### The rule: text is never positioned or translucent
Chromium writes a PDF's text in **paint order**, and anything with `position` (other than
static) or `opacity` below 1 is painted after the normal flow. Text in such a box lands at
the end of the PDF's text, whatever it looks like on the page. So in `index.html` nothing
that holds text is positioned or has opacity (quieter text uses a color; the QR tile hangs
over the band's edge by overflowing a shorter box, and a project's teal bar is its left
border), and the order of the HTML is the order software reads: name, title line,
contacts, "Click or scan", the tiles, then the sections top to bottom. The comment at the
top of the `<style>` block says the same.

The print scripts pass `--no-pdf-header-footer`: the page sets its own margins (`@page`),
and Chromium would otherwise print a date and URL line into them, and into the text.

### `check-extract.sh`
Runs after every print (`print.sh`, `ref-print.sh`, `utm-print.sh`); also by hand:

```bash
./check-extract.sh resume.pdf
./check-extract.sh cv.pdf --region eu
./check-extract.sh resume-k7q.pdf --region eu --lead fde --variant acme --code k7q
```

It reads the file with `pdftotext -raw` (about 0.2 s) and compares it with `resume.json`
(plus the lead, variant and location). It fails, with exit code 1 and the place, when:
- the PDF is not exactly three pages (or the variant's `"pages"`);
- the name is not in the first lines, or the title line is not whole on one line;
- the email, phone, site, LinkedIn or GitHub address or the citizenship line is not in the
  text whole, or the other region's phone number is in it;
- a stat tile is missing or out of order;
- the body, from Summary to Education, is not one run in document order: it shows the
  first text that is missing or out of place, with what the file reads there;
- a location was asked for and is missing, or text a variant replaced is still in the file;
- a word the resume never carries is in it (`FORBIDDEN` in `tools/check_extract.py`).

The Word file and the plain PDF get the same content and order checks (`--plain` for the PDF).

### Word file and plain PDF
`make-plain.sh <name>` (called by the print scripts) writes, from the same data as the
designed PDF, with the same region, lead, variant and location:
- `<name>.docx`: real heading styles, name, title line and contacts first as plain text,
  then Summary, Skills, Experience (each employer as title, `Company | years`, about line,
  bullets, and each project as `Title | years`, its summary, `Label: text` lines and a
  `Tech:` line), Additional projects and Education. No tables, text boxes, headers,
  footers, images or hyperlink fields; no stat tiles, no QR. Written by python-docx; no
  Microsoft software involved.
- `<name>-plain.pdf`: the same content as a plain PDF, printed by Chromium.
- `<name>-docx-preview.pdf`: optional, the Word file as LibreOffice lays it out, only when
  `soffice` is installed (`libreoffice-writer-nogui` is enough). Without it, or if the
  conversion fails, a one-line notice and everything else still succeeds. Gitignored.

The designed PDF is one column and reads in order; the Word file and the plain PDF are for
forms that ask for Word or strip a PDF's styling.

Only one browser at a time: both scripts start Chromium, and `soffice` is heavy too.

---

## QR Code
The right of the header is a QR code that fills a white rounded tile, with "Click or scan"
under it (inline SVG, so it stays crisp in the PDF; the tile and the caption are links to
what the code encodes). It's drawn from the module matrix of the vendored
[qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) 1.4.4 (MIT,
`src/vendor/qrcode.js`): dot modules, softly rounded finder eyes. The code's own quiet
zone is cropped to 1.5 modules (`QR_MARGIN` in `index.html`); the tile's white padding
(0.45em) is the rest of it. Checked with OpenCV's decoder on the printed page at 200 and
72 dpi; a logo-in-dots code needs more than 72 dpi (it decodes at 200, and at 72 only
after enlarging).

What it encodes, from the `index.html` URL params:
- `?code=k7q` → `https://www.andreadecandia.com/r/k7q`
- no code → `https://www.andreadecandia.com/?utm_source=resume`, plus `&utm_campaign=<ref>` with `?ref=`

Styling params:
- `?qrColor=0b5fff`: module color (hex, no `#`). Colors under 4.5:1 contrast on white can't be
  relied on to scan, so they fall back to near-black with a console warning. Default: dark teal.
- `?qrShape=<path or URL>` (`--logo-shape`, `--brand`): logo-in-dots. A silhouette (SVG, or a PNG read by its
  alpha, or by darkness if it's opaque) is cropped to its bounding box and scaled to 90% of the code;
  the code is forced to version 7 (45×45, larger only if the data needs it) with error correction H.
  Dark modules inside the shape are full dots in the `qrColor` brand color, dark modules outside are
  smaller grey dots, light modules inside get a pale tint of the brand color, and the finder eyes are
  neutral dark. A brand color under 4.5:1 falls back to near-black with a light grey tint. Never
  put a real company's logo on anything published.

Error correction is M for a plain code and H for logo-in-dots. There is no centre-logo option.
- `?qrStyle=square`: plain square modules and eyes, if a scanner ever struggles with the dots.

Keep the finder eyes' outer corners only slightly rounded: rounder rings stop some decoders
(e.g. OpenCV's) from finding the code at all. Keep the outside dots of the logo-in-dots style at
radius 0.4 or more: smaller ones fail zxing once the print is blurred or tilted.

---

## Tracking
The resume automatically tracks clicks to your website by appending UTM parameters. 
- The base link is `?utm_source=resume`.
- Custom campaigns can be added via the script or by visiting `index.html?ref=MY_REF`.
- The QR code carries the same tag (`?utm_source=resume`, plus `utm_campaign` with `?ref=`),
  unless a personal link code is given with `?code=`.
