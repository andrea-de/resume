"""Read a printed resume back the way software does and compare it with the data.

    python3 tools/check_extract.py <file.pdf|file.docx> [--plain] [--region us|eu] [--lead <name>]
                                   [--variant <name>] [--location <text>] [--code <code>]

Designed PDF (default): fails (exit 1) when
  - the page count is not the expected one (3; a variant's "pages" says otherwise)
  - the name is not in the first lines, or the title line is not whole on one line
  - the email, phone, website, LinkedIn or GitHub address or the citizenship line is not
    found whole in the text (pdftotext -raw; the default and -layout modes are checked
    too, as warnings), or the other region's phone number is in it
  - the body does not read as one run in document order: Summary, Skills, then every
    employer with its about line, bullets and projects (title, years, summary, each
    labelled line, Tech), Additional projects, Education. The first place where the
    text departs from the data is shown.
  - the stat tiles are missing or out of order
  - a location was asked for and is missing, or text a variant replaced is still there
  - a word the resume must never carry is in the text (forbidden-words.txt)
--plain (the single-column PDF) and .docx: the same content and order checks on their
own layout, without the page count.

Needs only pdftotext and pdfinfo (poppler-utils). About 0.2 s.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resume_data

NAME_WITHIN = 3  # the name must be inside the first lines of text
# Words the resume must never carry, whatever the data says (case-insensitive, whole words):
# one per line in forbidden-words.txt beside the scripts, a local file that is not committed.
_WORDS = pathlib.Path(__file__).resolve().parent.parent / "forbidden-words.txt"
FORBIDDEN = (
    [w.strip() for w in _WORDS.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]
    if _WORDS.exists()
    else []
)


def squash(text):
    """One line, single spaces, no bullet glyphs, lowercase (labels print in capitals)."""
    return re.sub(r"\s+", " ", text.replace("•", " ")).strip().lower()


def pdf_text(path, *mode):
    return subprocess.run(["pdftotext", *mode, path, "-"], capture_output=True, text=True, check=True).stdout


def docx_text(path):
    """The paragraphs of a .docx, one per line: every <w:t> inside each <w:p>."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        parts = [n for n in z.namelist() if re.match(r"word/(header|footer)\d*\.xml", n)]
    unescape = lambda s: s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")
    lines = ["".join(unescape(t) for t in re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", p))
             for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)]
    extras = []
    if "<w:tbl>" in xml:
        extras.append("the document contains a table")
    if "<w:txbxContent" in xml or "<w:drawing" in xml or "<w:pict" in xml:
        extras.append("the document contains a text box or an image")
    if parts:
        extras.append("the document has headers or footers")
    return "\n".join(lines), extras


def project_parts(p, designed):
    """One project's texts in reading order, as the designed PDF or the plain files print it."""
    link = p["link"]["text"] if p["link"] else ""
    if designed:
        head = [p["title"] + (f' · {p["company"]}' if p["company"] else ""), p["time"]]
        lines = [f"{label} {text}" for label, text in p["sections"]]
        tech = "Tech " + ", ".join(p["stack"]) if p["stack"] else ""
    else:
        head = [" | ".join(x for x in (p["title"], p["company"], p["time"]) if x)]
        lines = [f"{label}: {text}" for label, text in p["sections"]]
        tech = "Tech: " + ", ".join(p["stack"]) if p["stack"] else ""
    return [*head, " ".join(x for x in (p["summary"], link) if x), *lines, tech]


def body_parts(data, designed):
    """(what it is, text) for everything from Summary to the end, in reading order."""
    parts = [("the Summary heading", "Summary"), ("the summary", data["summary"]), ("the Skills heading", "Skills")]
    parts += [(f"skills line {label}", f"{label}: {text}") for label, text in data["skills"]]
    parts.append(("the Experience heading", "Experience"))
    for job in data["jobs"]:
        who = f'{job["title"]}, {job["company"]}'
        if designed:
            parts.append((f"header of {who}", f'{who} {job["time"]}'))
        else:
            parts += [(f"title of {who}", job["title"]), (f"company and years of {who}", f'{job["company"]} | {job["time"]}')]
        parts.append((f"about line of {who}", job["about"]))
        parts += [(f"bullet of {who}", b) for b in job["bullets"]]
        for p in job["projects"]:
            parts += [(f'project "{p["title"]}" ({job["company"]})', x) for x in project_parts(p, designed)]
    if data["additionalProjects"]:
        parts.append(("the Additional projects heading", "Additional projects"))
        for p in data["additionalProjects"]:
            parts += [(f'additional project "{p["title"]}"', x) for x in project_parts(p, designed)]
    ed = data["education"]
    parts += [("the Education heading", "Education"), ("the school", ed["school"]),
              ("the degrees", (" · " if designed else ", ").join(ed["degrees"])), ("the coursework line", ed["coursework"])]
    return [(what, squash(text)) for what, text in parts if text]


def check(path, data, plain, is_docx):
    errors, warnings = [], []
    extras = []
    if is_docx:
        text, extras = docx_text(path)
    else:
        text = pdf_text(path, "-raw")
    errors += extras
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    flat = squash(text)
    designed = not plain and not is_docx

    if designed:
        info = subprocess.run(["pdfinfo", path], capture_output=True, text=True, check=True).stdout
        pages = int(re.search(r"^Pages:\s+(\d+)", info, flags=re.M).group(1))
        if pages != data["pages"]:
            errors.append(f'{pages} pages (must be exactly {data["pages"]})')

    # Name at the top, then the title line
    top = squash(" ".join(lines[:NAME_WITHIN]))
    if squash(data["name"]) not in top:
        errors.append(f'the name "{data["name"]}" is not in the first {NAME_WITHIN} lines of text (they read: {" / ".join(lines[:NAME_WITHIN])})')
    if squash(data["titleLine"]) not in flat:
        errors.append(f'the title line is not in the text: {data["titleLine"]}')
    elif data["titleLine"] not in lines:
        errors.append(f'the title line is not whole on one line: {data["titleLine"]}')

    # Contacts: whole, as text; one phone number only
    contacts = dict(data["contacts"])
    expected = {k: contacts[k]["text"] for k in ("email", "phone", "linkedin", "github") if k in contacts}
    if "website" in contacts:
        expected["website"] = contacts["website"]["text"] if designed else contacts["website"].get("plain", contacts["website"]["text"])
    if data["citizenship"]:
        expected["citizenship"] = data["citizenship"]
    if data["location"]:
        expected["location"] = data["location"]
    for kind, value in expected.items():
        if squash(value) not in flat:
            errors.append(f"{kind} not found as text: {value}")
    for phone in data["otherPhones"]:
        if squash(phone) in flat:
            errors.append(f"the other region's phone number is in the text: {phone}")
    if not is_docx:
        for mode in ((), ("-layout",)):
            other = squash(pdf_text(path, *mode))
            for kind in ("email", "phone", "linkedin"):
                if kind in expected and squash(expected[kind]) not in other:
                    warnings.append(f'{kind} not found whole with pdftotext {" ".join(mode) or "(default mode)"}')

    # Stat tiles (designed PDF only), in order
    if designed:
        position = 0
        for value, caption in data["tiles"]:
            at = flat.find(squash(f"{value} {caption}"), position)
            if at < 0:
                errors.append(f"stat tile missing or out of order: {value} {caption}")
            else:
                position = at

    # The body: one contiguous run, in document order
    parts = body_parts(data, designed)
    want = " ".join(text for _, text in parts)
    start = flat.find(parts[0][1] + " " + parts[1][1][:40])
    if start < 0:
        errors.append("the Summary section is not in the text")
    elif not flat.startswith(want, start):
        position = start
        for what, part in parts:
            if flat.startswith(part, position):
                position += len(part) + 1
                continue
            reads = flat[position:position + 90]
            where = "missing from the text" if part not in flat else "in the text, but not at this place"
            errors.append(f"the text stops following the data at {what} ({where}).\n      expected: {part[:90]}\n      reads:    {reads}")
            break
    elif designed and flat[start + len(want):].strip():
        errors.append(f"text after the end of the resume: {flat[start + len(want):][:90]}")

    # A variant's replaced text must be gone
    for old in data["replaced"]:
        if squash(old) in flat:
            errors.append(f"text the variant replaces is still in the file: {old}")

    for word in FORBIDDEN:
        if re.search(rf"\b{re.escape(word)}\b", text, flags=re.I):
            errors.append(f'the text contains "{word}", which the resume never carries')

    return errors, warnings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check how a printed resume reads back as text.")
    parser.add_argument("file")
    parser.add_argument("--plain", action="store_true", help="the single-column PDF: content checks only")
    resume_data.add_arguments(parser)
    args = parser.parse_args()
    data = resume_data.load_from_args(args)
    if not os.path.exists(args.file):
        sys.exit(f"Error: {args.file} not found")
    is_docx = args.file.lower().endswith(".docx")
    errors, warnings = check(args.file, data, args.plain, is_docx)
    for w in warnings:
        print(f"  warning: {w}")
    if errors:
        print(f"EXTRACTION CHECK FAILED: {args.file}")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    count = sum(len(j["projects"]) for j in data["jobs"]) + len(data["additionalProjects"])
    layout = "" if args.plain or is_docx else f', {data["pages"]} pages'
    print(f"Extraction check OK: {os.path.basename(args.file)} (name, title line, contacts, {len(data['jobs'])} employers and {count} projects in document order{layout})")
