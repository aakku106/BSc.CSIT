# Assets & Syllabus Extraction Tools

This folder holds the source **B.Sc.CSIT 2079 syllabus/grading PDF** and the Python tools used to turn it into the `Syllabus.md`, subject-hub, and semester-hub notes across the vault.

## Contents

- `B.Sc_.-CSIT-Syllabus-Grading_2079.pdf` — official 2079 curriculum source PDF.
- `tools/extract_syllabus.py` — **main entrypoint**: extracts the PDF with `pdftotext -layout` and regenerates the Markdown notes.
- `tools/parse_syllabus.py` — parses the extracted text into course blocks, metadata, sections, and units.
- `tools/build_syllabi.py` — formats the parsed content into Markdown notes and defines the course → semester/folder/hub mapping (`COURSES`).
- `tools/sync_site.py` — mirrors the vault hubs/syllabi into the Eleventy site (`src/site/notes/`) with JSON frontmatter and permalinks.
- `tools/folder_slugs.json` — folder-name → URL-slug mapping used by `sync_site.py` (`@sindresorhus/slugify` values).

## Requirements

- Python 3
- `pdftotext` from Poppler:
  - macOS: `brew install poppler`
  - Debian/Ubuntu: `sudo apt install poppler-utils`

## Regenerate the vault notes

Run from the vault root:

```bash
# Verify the current notes match the PDF (writes nothing; exit 1 if different)
python3 assets/tools/extract_syllabus.py --check

# Regenerate the 55 syllabi + 55 subject hubs + 7 semester hubs in place
python3 assets/tools/extract_syllabus.py
```

Useful options:

```bash
# Use a newer/replacement PDF
python3 assets/tools/extract_syllabus.py --pdf path/to/new-syllabus.pdf

# Stage output somewhere else first
python3 assets/tools/extract_syllabus.py --out /tmp/generated_vault

# Keep the extracted raw text for debugging
python3 assets/tools/extract_syllabus.py --text-out /tmp/csit-syllabus.txt
```

The extractor does **not** modify the curated 6th-semester syllabus files (`6th_sem/*/Syllabus.md`). It generates only the other 55 subjects plus their hubs and semester hubs.

## Sync to the published site

After regenerating vault notes, mirror the changed docs/hubs/syllabi into the `csit` repo:

```bash
python3 assets/tools/sync_site.py --site ~/Documents/Puplish6thNotes/csit
```

`--site` accepts either the `csit` repo root or its `src/site/notes/` directory. `--vault` defaults to this vault root.

## When the syllabus changes

1. Put the new PDF in `assets/` (or pass `--pdf`).
2. If the PDF changes course order, titles, or semester/folder structure, update `COURSES` in `tools/build_syllabi.py`; if folders change, update `tools/folder_slugs.json` for site URLs.
3. If the new PDF has different spacing/heading quirks, adjust the parsing/formatting rules in `tools/parse_syllabus.py` / `tools/build_syllabi.py` (`TEXT_FIXES` and the special-case helpers). This extractor was tailored to the 2079 PDF layout.
4. Run `extract_syllabus.py --check` to inspect differences, then regenerate and (optionally) run `sync_site.py`.
5. Rebuild the site (`npm test && npm run build`) and check the result.

## Debugging the parser

`parse_syllabus.py` can print a per-course diagnostics summary when given extracted text:

```bash
python3 assets/tools/extract_syllabus.py --text-out /tmp/csit-syllabus.txt
CSIT_SYLLABUS_TEXT=/tmp/csit-syllabus.txt python3 assets/tools/parse_syllabus.py
```
