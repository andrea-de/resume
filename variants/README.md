# Variants

A variant is the resume's text for one application: `variants/<name>.json` replaces parts
of `resume.json` for one print, without touching `resume.json`.

```bash
./ref-print.sh k7q --variant acme        # prints variants/acme.json over resume.json
# in the browser: index.html?variant=acme
```

The files here are **gitignored**: this repo is public, and a variant says which company
it was written for. Only this README, `example.json` (the format) and `two-page.json` (the
two-page cut, see the main README's "Earlier designs") are committed.

## Format

Every key is optional. Unknown keys, an unknown company or an unknown project title stop
the print with an error, so a typo cannot print the generic resume by mistake.

```json
{
  "note": "Free text for yourself. Never printed.",
  "location": "Springfield, USA",
  "lead": "fde",
  "titles": ["Senior AI Engineer", "Product Engineer"],
  "summary": "Replaces the Summary paragraph.",
  "skills": [{ "label": "Languages", "text": "Python, TypeScript" }],
  "tiles": [{ "icon": "calendar", "value": "8", "caption": "Years in production" }],
  "jobs": {
    "Mesa Cloud, Inc.": {
      "about": "Replaces the italic line under the job.",
      "bullets": ["Replaces the job's bullets."],
      "projects": [
        "Configuration-based flag-detection service",
        { "title": "Test system and CI/CD built from zero", "summary": "Replaces this project's summary." },
        { "title": "A project not in resume.json", "time": "2022", "sections": [{ "label": "Built", "text": "..." }] }
      ]
    },
    "Alps Fund Services, Inc": { "hidden": true }
  },
  "additionalProjects": [],
  "education": { "coursework": "" },
  "pages": 2
}
```

- `location`: the location row (`--location` on the command line wins).
- `lead`: a title-line order from `resume.json` → `leads` (`--lead` wins); `titles` sets the
  line outright and beats both.
- `summary`, `skills`, `tiles`: replace the whole of that part.
- `jobs`: keyed by the job's `company`, exactly as in `resume.json`. `title`, `time`,
  `about`, `bullets` replace that field; `hidden: true` leaves the job out.
- `projects` (in a job) and `additionalProjects`: the list that prints, in this order. An
  entry is a project's title (printed as it is in `resume.json`), or an object: with the
  title of an existing project, its keys are laid over that project (`sections` and
  `stack` are replaced whole); with a new title it is a new project and needs `title`,
  `time` and `sections`. A project left out of the list is not printed. `[]` prints none
  (and no "Additional projects" heading).
- `education`: its keys replace the same keys (`"coursework": ""` drops that line).
- `pages`: how many pages the print must have (default 3). `check-extract.sh` fails
  otherwise; `2` also sets the type slightly smaller (`body.pages-2` in `index.html`).

## Rules

- What a variant replaces or leaves out is absent from the PDF, the Word file and the
  plain PDF, and `check-extract.sh` fails if replaced text is still found.
- The resume's content rules hold in a variant too: years only, published product names
  only, and the words in `FORBIDDEN` (`tools/check_extract.py`) fail the print.
- After writing one, print it and look at every page: a project never splits across
  pages, so a few more lines can move a whole project and add a page.
- A variant written for the earlier two-column page (`chips`, `skillsLine`, bullets keyed
  by scope) is refused with a pointer to this file.
