"""Plain single-column versions of the resume, from the same data as the designed PDF.

    .venv/bin/python tools/plain_outputs.py <name> [--region us|eu] [--lead <name>] [--variant <name>]
                                            [--location <text>] [--code <code>]

Writes <name>.docx (Word) and .plain-<name>.html (make-plain.sh prints that to
<name>-plain.pdf and removes it). Both are made for software that reads resumes: real
headings, name, title line and contacts first as plain text, then Summary, Skills,
Experience (each employer as title, company | years, about line, bullets, and each
project as "title | years", its summary, "Label: text" lines and a "Tech:" line),
Additional projects and Education. No tables, text boxes, headers, footers or images; no
hyperlink fields in the Word file (some readers drop their text). No stat tiles, no QR.
"""
import argparse
import html
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resume_data


def contact_lines(data):
    """Two lines of contacts: [(text, href or None), ...] each."""
    c = data["contacts"]
    first = [(c[k]["text"], c[k].get("href")) for k in ("email", "phone") if k in c]
    if data["citizenship"]:
        first.append((data["citizenship"], None))
    if data["location"]:
        first.append((data["location"], None))
    second = [(c[k].get("plain", c[k]["text"]), c[k].get("href")) for k in ("website", "linkedin", "github") if k in c]
    return [first, second]


def project_lines(p):
    """(kind, text) for one project: head, summary, labelled lines, tech."""
    out = [("head", " | ".join(x for x in (p["title"], p["company"], p["time"]) if x))]
    summary = " ".join(x for x in (p["summary"], p["link"]["text"] if p["link"] else "") if x)
    if summary:
        out.append(("summary", summary))
    out += [("line", f"{label}: {text}") for label, text in p["sections"]]
    if p["stack"]:
        out.append(("line", "Tech: " + ", ".join(p["stack"])))
    return out


def write_html(data, path):
    # a hyphenated word stays on one line: broken at its hyphen it reads back as two words
    e = lambda text: re.sub(r"[\w.+#]+(?:-[\w.+#]+)+", lambda m: f'<span class="nw">{m.group(0)}</span>', html.escape(text))
    link = lambda text, href: f'<a href="{html.escape(href)}">{e(text)}</a>' if href else e(text)
    out = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        f'<title>{html.escape(data["name"])} - Resume</title>',
        "<style>@page{size:letter;margin:0.5in 0.6in}"
        "body{font:9.5pt/1.25 Helvetica,Arial,'Liberation Sans',sans-serif;color:#111;margin:0}"
        "h1{font-size:18pt;margin:0}h2{font-size:11.5pt;margin:8pt 0 3pt;border-bottom:1px solid #999;break-after:avoid}"
        "h3{font-size:10.5pt;margin:7pt 0 0;break-after:avoid}h4{font-size:9.5pt;margin:5pt 0 0;break-after:avoid}"
        "p{margin:1pt 0}ul{margin:1pt 0 1pt 16pt;padding:0}li{margin:0}"
        "a{color:inherit;text-decoration:none}.nw{white-space:nowrap}</style></head><body>",
        f'<h1>{e(data["name"])}</h1>',
        f'<p>{e(data["titleLine"])}</p>',
    ]
    out += ["<p>" + " | ".join(link(t, h) for t, h in line) + "</p>" for line in contact_lines(data) if line]

    def projects(items):
        for p in items:
            for kind, text in project_lines(p):
                if kind == "head":
                    out.append(f"<h4>{e(text)}</h4>")
                elif kind == "summary" and p["link"]:
                    out.append(f'<p><i>{e(p["summary"])}</i> {link(p["link"]["text"], p["link"]["href"])}</p>')
                else:
                    out.append(f"<p><i>{e(text)}</i></p>" if kind == "summary" else f"<p>{e(text)}</p>")

    out += ["<h2>Summary</h2>", f'<p>{e(data["summary"])}</p>', "<h2>Skills</h2>"]
    out += [f"<p>{e(label)}: {e(text)}</p>" for label, text in data["skills"]]
    out.append("<h2>Experience</h2>")
    for job in data["jobs"]:
        out.append(f'<h3>{e(job["title"])}</h3>')
        out.append(f'<p>{e(" | ".join(x for x in (job["company"], job["time"]) if x))}</p>')
        if job["about"]:
            out.append(f'<p><i>{e(job["about"])}</i></p>')
        if job["bullets"]:
            out.append("<ul>" + "".join(f"<li>{e(b)}</li>" for b in job["bullets"]) + "</ul>")
        projects(job["projects"])
    if data["additionalProjects"]:
        out.append("<h2>Additional projects</h2>")
        projects(data["additionalProjects"])
    ed = data["education"]
    if ed["school"]:
        out += ["<h2>Education</h2>", f'<h3>{e(ed["school"])}</h3>']
        if ed["degrees"]:
            out.append(f'<p>{e(", ".join(ed["degrees"]))}</p>')
        if ed["coursework"]:
            out.append(f'<p>{e(ed["coursework"])}</p>')
    out.append("</body></html>")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def write_docx(data, path):
    from docx import Document
    from docx.shared import Inches, Pt

    doc = Document()
    for section in doc.sections:
        section.page_width, section.page_height = Inches(8.5), Inches(11)
        section.left_margin = section.right_margin = Inches(0.7)
        section.top_margin = section.bottom_margin = Inches(0.6)
    doc.core_properties.author = data["name"]
    doc.core_properties.title = f'{data["name"]} - Resume'
    doc.styles["Normal"].font.size = Pt(10.5)

    def para(text, italic=False, style=None):
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(2)
        p.add_run(text).italic = italic
        return p

    def projects(items):
        for p in items:
            for kind, text in project_lines(p):
                if kind == "head":
                    doc.add_heading(text, 3)
                else:
                    para(text, italic=kind == "summary")

    doc.add_heading(data["name"], 0)
    para(data["titleLine"])
    for line in contact_lines(data):
        if line:
            para(" | ".join(text for text, _ in line))
    doc.add_heading("Summary", 1)
    para(data["summary"])
    doc.add_heading("Skills", 1)
    for label, text in data["skills"]:
        para(f"{label}: {text}")
    doc.add_heading("Experience", 1)
    for job in data["jobs"]:
        doc.add_heading(job["title"], 2)
        para(" | ".join(x for x in (job["company"], job["time"]) if x))
        if job["about"]:
            para(job["about"], italic=True)
        for bullet in job["bullets"]:
            para(bullet, style="List Bullet")
        projects(job["projects"])
    if data["additionalProjects"]:
        doc.add_heading("Additional projects", 1)
        projects(data["additionalProjects"])
    ed = data["education"]
    if ed["school"]:
        doc.add_heading("Education", 1)
        doc.add_heading(ed["school"], 2)
        if ed["degrees"]:
            para(", ".join(ed["degrees"]))
        if ed["coursework"]:
            para(ed["coursework"])
    doc.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write <name>.docx and .plain-<name>.html")
    parser.add_argument("name")
    parser.add_argument("--no-docx", action="store_true", help="only the HTML (python-docx not needed)")
    resume_data.add_arguments(parser)
    args = parser.parse_args()
    data = resume_data.load_from_args(args)
    os.chdir(resume_data.REPO)
    write_html(data, f".plain-{args.name}.html")
    if not args.no_docx:
        write_docx(data, f"{args.name}.docx")
