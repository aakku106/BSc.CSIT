#!/usr/bin/env python3
"""Extract the B.Sc.CSIT syllabus PDF and regenerate the Markdown notes.

Examples:
    python3 assets/tools/extract_syllabus.py --check
    python3 assets/tools/extract_syllabus.py
    python3 assets/tools/extract_syllabus.py --pdf path/to/new.pdf
    python3 assets/tools/extract_syllabus.py --out /tmp/generated_vault

Requires Python 3 and `pdftotext` (Poppler; on macOS: `brew install poppler`).
The script only writes the generated 2079 syllabus/subject/semester notes; it
does not touch the curated 6th-semester syllabus files.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ASSETS_DIR = TOOLS_DIR.parent
VAULT_ROOT = ASSETS_DIR.parent
DEFAULT_PDF = ASSETS_DIR / 'B.Sc_.-CSIT-Syllabus-Grading_2079.pdf'


def extract_text(pdf: Path, txt: Path) -> None:
    pdftotext = shutil.which('pdftotext')
    if not pdftotext:
        raise SystemExit(
            'Error: pdftotext was not found. Install Poppler '
            '(macOS: brew install poppler, Debian/Ubuntu: sudo apt install poppler-utils).'
        )
    if not pdf.exists():
        raise SystemExit(f'Error: PDF not found: {pdf}')
    result = subprocess.run(
        [pdftotext, '-layout', str(pdf), str(txt)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(
            f'Error: pdftotext failed for {pdf}: {result.stderr.strip() or result.returncode}'
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Extract the B.Sc.CSIT syllabus PDF into Markdown notes.'
    )
    parser.add_argument(
        '--pdf',
        type=Path,
        default=DEFAULT_PDF,
        help=f'Source syllabus PDF (default: {DEFAULT_PDF})',
    )
    parser.add_argument(
        '--out',
        type=Path,
        default=VAULT_ROOT,
        help=f'Vault/output directory (default: {VAULT_ROOT})',
    )
    parser.add_argument(
        '--check',
        action='store_true',
        help='Compare generated files with --out without writing; exit 1 if different.',
    )
    parser.add_argument(
        '--text-out',
        type=Path,
        default=None,
        help='Optional path to keep the extracted pdftotext text for debugging.',
    )
    args = parser.parse_args()

    pdf = args.pdf.expanduser().resolve()
    out = args.out.expanduser().resolve()

    with tempfile.TemporaryDirectory(prefix='csit-syllabus-') as tmpdir:
        txt = Path(tmpdir) / 'csit-syllabus.txt'
        extract_text(pdf, txt)
        if args.text_out:
            text_out = args.text_out.expanduser().resolve()
            text_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(txt, text_out)

        os.environ['CSIT_SYLLABUS_TEXT'] = str(txt)
        sys.path.insert(0, str(TOOLS_DIR))
        import build_syllabi

        files = build_syllabi.build_all()

    if args.check:
        missing = []
        changed = []
        for rel, content in files.items():
            dst = out / rel
            if not dst.exists():
                missing.append(rel)
            elif dst.read_text(encoding='utf-8') != content:
                changed.append(rel)
        print(
            f'Checked {len(files)} generated files in {out}: '
            f'{len(missing)} missing, {len(changed)} changed.'
        )
        for rel in missing[:20]:
            print(f'  missing: {rel}')
        for rel in changed[:20]:
            print(f'  changed: {rel}')
        return 1 if (missing or changed) else 0

    out.mkdir(parents=True, exist_ok=True)
    written = 0
    unchanged = 0
    for rel, content in files.items():
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.read_text(encoding='utf-8') == content:
            unchanged += 1
            continue
        dst.write_text(content, encoding='utf-8', newline='\n')
        written += 1
    print(f'Wrote {written} generated files to {out} ({unchanged} already up to date).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
