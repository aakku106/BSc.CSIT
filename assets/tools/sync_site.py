#!/usr/bin/env python3
"""Mirror vault semester hubs, subject hubs, and 2079 syllabi into the site notes."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_VAULT = TOOLS_DIR.parent.parent
DEFAULT_SITE = Path.home() / 'Documents/Puplish6thNotes/csit'
DEFAULT_SLUGS = TOOLS_DIR / 'folder_slugs.json'

sys.path.insert(0, str(TOOLS_DIR))
import build_syllabi as b  # noqa: E402


def parse_vault(text):
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', text, re.S)
    if not m:
        raise ValueError('no frontmatter')
    fm, body = m.group(1), m.group(2)
    props = {}
    lines = fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        key, rest = line.split(':', 1)
        key = key.strip()
        rest = rest.strip()
        if rest == '':
            vals = []
            i += 1
            while i < len(lines) and lines[i].startswith('  - '):
                v = lines[i][4:].strip()
                if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                    v = v[1:-1]
                vals.append(v)
                i += 1
            props[key] = vals
            continue
        if rest == 'true':
            props[key] = True
        elif rest == 'false':
            props[key] = False
        elif re.fullmatch(r'-?\d+', rest):
            props[key] = int(rest)
        elif len(rest) >= 2 and rest[0] == '"' and rest[-1] == '"':
            props[key] = rest[1:-1]
        else:
            props[key] = rest
        i += 1
    return props, body.lstrip('\n').rstrip() + '\n'


def site_text(vault_path, permalink, home=False):
    props, body = parse_vault(vault_path.read_text(encoding='utf-8'))
    if not props.get('dg-publish'):
        raise ValueError(f'not published: {vault_path}')
    note_props = {k: v for k, v in props.items() if k not in ('dg-publish', 'dg-home')}
    data = {'dg-publish': True, 'permalink': permalink}
    if home:
        data['tags'] = ['gardenEntry']
    elif 'tags' in props:
        data['tags'] = props['tags']
    data['noteIcon'] = ''
    data['dg-note-properties'] = note_props
    json_line = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return f'---\n{json_line}\n---\n\n{body}'


def resolve_notes_dir(site: Path) -> Path:
    site = site.expanduser().resolve()
    if (site / 'src' / 'site' / 'notes').is_dir():
        return site / 'src' / 'site' / 'notes'
    if site.name == 'notes' and site.is_dir():
        return site
    raise SystemExit(
        f'Error: could not find src/site/notes under {site}. '
        'Pass the csit repo root (or its src/site/notes directory) with --site.'
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Sync vault semester/subject hubs and 2079 syllabi to the Eleventy site.'
    )
    parser.add_argument(
        '--vault',
        type=Path,
        default=DEFAULT_VAULT,
        help=f'Vault root (default: {DEFAULT_VAULT})',
    )
    parser.add_argument(
        '--site',
        type=Path,
        default=DEFAULT_SITE,
        help=f'csit site repo or its src/site/notes directory (default: {DEFAULT_SITE})',
    )
    parser.add_argument(
        '--slugs',
        type=Path,
        default=DEFAULT_SLUGS,
        help=f'Folder slug mapping JSON (default: {DEFAULT_SLUGS})',
    )
    args = parser.parse_args()

    vault = args.vault.expanduser().resolve()
    site_notes = resolve_notes_dir(args.site)
    slugs_path = args.slugs.expanduser().resolve()
    slugs = json.loads(slugs_path.read_text(encoding='utf-8'))

    outputs = {}
    outputs['BSc.CSIT.md'] = site_text(vault / 'BSc.CSIT.md', '/', home=True)
    outputs['README.md'] = site_text(vault / 'README.md', '/readme/')
    outputs['AGENTS.md'] = site_text(vault / 'AGENTS.md', '/agents/')

    for sem in (1, 2, 3, 4, 5, 7, 8):
        sem_folder = b.SEM_FOLDER[sem]
        sem_slug = sem_folder.replace('_', '-')
        outputs[f'{sem_folder}/{sem_folder}.md'] = site_text(
            vault / sem_folder / f'{sem_folder}.md',
            f'/{sem_slug}/{sem_slug}/',
        )

    for idx, sem, folder, hub, category in b.COURSES:
        if sem == 6:
            continue
        sem_folder = b.SEM_FOLDER[sem]
        sem_slug = sem_folder.replace('_', '-')
        key = f'{sem_folder}/{folder}'
        if key not in slugs:
            raise SystemExit(
                f'Error: missing slug for {key} in {slugs_path}. '
                'Add its @sindresorhus/slugify value to folder_slugs.json.'
            )
        folder_slug = slugs[key]
        hub_src = vault / sem_folder / f'{hub}.md'
        syl_src = vault / sem_folder / folder / 'Syllabus.md'
        if not hub_src.exists() or not syl_src.exists():
            raise FileNotFoundError((hub_src, syl_src))
        outputs[f'{sem_folder}/{hub}.md'] = site_text(
            hub_src, f'/{sem_slug}/{folder_slug}/'
        )
        outputs[f'{sem_folder}/{folder}/Syllabus.md'] = site_text(
            syl_src, f'/{sem_slug}/{folder_slug}/syllabus/'
        )

    written = 0
    unchanged = 0
    for rel, content in outputs.items():
        dst = site_notes / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.read_text(encoding='utf-8') == content:
            unchanged += 1
            continue
        dst.write_text(content, encoding='utf-8', newline='\n')
        written += 1

    print(f'Synced {len(outputs)} site notes to {site_notes} ({written} written, {unchanged} unchanged).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
