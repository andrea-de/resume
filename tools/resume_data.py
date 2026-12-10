"""The resume as it prints: resume.json with the region, lead, variant and location applied.

index.html does the same in the browser (loadResume / applyVariant). The Word file, the
plain PDF and check-extract.sh read the data through here, so they show the same text as
the designed PDF.

As a command it validates a variant and a lead before a print and names the location:
    python3 tools/resume_data.py --variant acme     # prints the variant's location, if any
"""
import argparse
import copy
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.andreadecandia.com"
VARIANT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
PAGES = 3  # the designed PDF; a variant says otherwise with "pages"
VARIANT_KEYS = {"note", "pages", "location", "lead", "titles", "summary", "skills", "tiles", "jobs",
                "additionalProjects", "education"}
VARIANT_JOB_KEYS = {"hidden", "title", "time", "about", "bullets", "projects"}


class ResumeError(Exception):
    pass


def bare_url(href):
    return re.sub(r"/$", "", re.sub(r"^https?://(www\.)?", "", href))


def load_variant(name):
    """variants/<name>.json, its top-level keys checked (apply_variant checks the rest)."""
    if not VARIANT_NAME.match(name):
        raise ResumeError(f'variant name "{name}" is not valid (letters, digits, - and _)')
    path = os.path.join(REPO, "variants", f"{name}.json")
    if not os.path.exists(path):
        have = sorted(f[:-5] for f in os.listdir(os.path.join(REPO, "variants")) if f.endswith(".json"))
        raise ResumeError(f'unknown variant "{name}": variants/{name}.json not found (have: {", ".join(have) or "none"})')
    try:
        with open(path) as f:
            variant = json.load(f)
    except json.JSONDecodeError as e:
        raise ResumeError(f"variants/{name}.json is not valid JSON: {e}")
    unknown = set(variant) - VARIANT_KEYS
    if unknown:
        raise ResumeError(f'variant "{name}": unknown key(s) {", ".join(sorted(unknown))} '
                          f'(the format changed with the one-column resume: see variants/README.md)')
    return variant


def project_texts(project):
    return [project.get("summary", ""), *(s["text"] for s in project.get("sections") or [])]


def printed_texts(resume):
    """Every sentence-sized text of the resume, for telling what a variant took out."""
    texts = [resume.get("summary", ""), *(s["text"] for s in resume.get("skills") or [])]
    for job in resume.get("experience") or []:
        texts += [job.get("about", ""), *(job.get("bullets") or [])]
        for p in job.get("projects") or []:
            texts += project_texts(p)
    for p in resume.get("additionalProjects") or []:
        texts += project_texts(p)
    texts.append((resume.get("education") or {}).get("coursework", ""))
    return [t for t in texts if t]


def apply_variant(resume, variant, name):
    """Swap the variant's text into the resume (the same rules as applyVariant in index.html)."""
    def fail(msg):
        raise ResumeError(f'variant "{name}": {msg}')

    def projects(items, base, where):
        out = []
        for item in items:
            title = item if isinstance(item, str) else item.get("title")
            found = next((p for p in base if p["title"] == title), None)
            if isinstance(item, str):
                if found is None:
                    fail(f'{where} has no project "{item}"')
                out.append(found)
            else:
                if found is None and not (item.get("title") and item.get("time") and isinstance(item.get("sections"), list)):
                    fail(f'{where}: a new project needs title, time and sections ("{title}")')
                out.append({**(found or {}), **item})
        return out

    for key in ("titles", "summary", "skills", "tiles"):
        if key in variant:
            resume[key] = variant[key]
    jobs = variant.get("jobs") or {}
    if not isinstance(jobs, dict):
        fail('"jobs" must be an object keyed by company')
    for company, override in jobs.items():
        job = next((j for j in resume["experience"] if j.get("company") == company), None)
        if job is None:
            fail(f'no job at "{company}" in resume.json')
        unknown = set(override) - VARIANT_JOB_KEYS
        if unknown:
            fail(f'{company}: unknown key(s) {", ".join(sorted(unknown))} (see variants/README.md)')
        if override.get("hidden"):
            resume["experience"] = [j for j in resume["experience"] if j is not job]
            continue
        for key in ("title", "time", "about", "bullets"):
            if key in override:
                job[key] = override[key]
        if "projects" in override:
            job["projects"] = projects(override["projects"], job.get("projects") or [], f'"{company}"')
    if "additionalProjects" in variant:
        resume["additionalProjects"] = projects(variant["additionalProjects"], resume.get("additionalProjects") or [], "additionalProjects")
    if "education" in variant:
        resume["education"] = {**resume["education"], **variant["education"]}


def load(region="us", variant=None, location=None, code=None, lead=None):
    """The effective resume: a dict of plain values, in the order they print."""
    with open(os.path.join(REPO, "resume.json")) as f:
        resume = json.load(f)
    generic = printed_texts(copy.deepcopy(resume))

    variant_data = None
    if variant:
        variant_data = load_variant(variant)
        apply_variant(resume, variant_data, variant)
    variant_data = variant_data or {}
    location = (location or variant_data.get("location") or "").strip()

    lead = "" if "titles" in variant_data else (lead or variant_data.get("lead") or "")
    leads = resume.get("leads") or {}
    if lead and lead not in leads:
        raise ResumeError(f'lead "{lead}" is not in resume.json -> leads (have: {", ".join(leads) or "none"})')
    titles = leads[lead] if lead else resume["titles"]

    contacts, other_phones = {}, []
    for c in resume.get("contact", []):
        kind = c["icon"].replace("-img", "")
        if c.get("region") and c["region"] != region:
            if kind == "phone":
                other_phones.append(c["text"])
            continue
        if kind == "website":
            href = f"{SITE}/r/{code}" if code else c["href"]
            # the designed PDF shows the bare domain and links it; plain text shows the link itself
            contacts[kind] = {"text": c["text"], "href": href, "plain": bare_url(href) if code else c["text"]}
        else:
            contacts[kind] = {"text": c["text"], "href": c.get("href")}

    def project(p):
        return {"title": p["title"], "company": p.get("company", ""), "time": p.get("time", ""),
                "summary": p.get("summary", ""), "link": p.get("link") or None,
                "sections": [(s["label"], s["text"]) for s in p.get("sections") or []],
                "stack": list(p.get("stack") or [])}

    jobs = [{"title": j["title"], "company": j.get("company", ""), "time": j.get("time", ""),
             "about": j.get("about", ""), "bullets": list(j.get("bullets") or []),
             "projects": [project(p) for p in j.get("projects") or []]} for j in resume["experience"]]
    education = resume.get("education") or {}
    now = set(printed_texts(resume))
    return {
        "name": resume["personalInfo"]["name"],
        "titleLine": " · ".join(titles),
        "contacts": contacts,
        "citizenship": (resume.get("citizenship") or {}).get(region, ""),
        "otherPhones": other_phones,
        "location": location,
        "tiles": [(t["value"], t["caption"]) for t in resume.get("tiles") or []],
        "summary": resume.get("summary", ""),
        "skills": [(s["label"], s["text"]) for s in resume.get("skills") or []],
        "jobs": jobs,
        "additionalProjects": [project(p) for p in resume.get("additionalProjects") or []],
        "education": {"school": education.get("school", ""), "degrees": education.get("degrees", []),
                      "coursework": education.get("coursework", "")},
        # generic text a variant took out: it must not be in the print
        "replaced": [t for t in generic if t not in now and not any(t in n for n in now)],
        "pages": int(variant_data.get("pages") or PAGES),
        "region": region,
        "variant": variant or "",
        "code": code or "",
    }


def add_arguments(parser):
    parser.add_argument("--region", default="us", choices=["us", "eu"])
    parser.add_argument("--variant", default="")
    parser.add_argument("--location", default="")
    parser.add_argument("--code", default="")
    parser.add_argument("--lead", default="")


def load_from_args(args):
    try:
        return load(args.region, args.variant or None, args.location or None, args.code or None, args.lead or None)
    except ResumeError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate a variant and a lead; prints the location the print carries.")
    add_arguments(parser)
    print(load_from_args(parser.parse_args())["location"])
