#!/usr/bin/env python3
"""Convert the extracted 2079 BSc.CSIT syllabus text into Markdown notes."""
import json
import os
import pathlib
import re
import sys
import textwrap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import parse_syllabus as ps

SEM_FOLDER = {
    1: '1st_sem', 2: '2nd_sem', 3: '3rd_sem', 4: '4th_sem',
    5: '5th_sem', 6: '6th_sem', 7: '7th_sem', 8: '8th_sem',
}
ROMAN = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII'}

# idx, semester, folder, hub file stem, category
COURSES = [
    (1, 1, 'IIT', 'Introduction to Information Technology', 'Core'),
    (2, 1, 'C-Programming', 'C Programming', 'Core'),
    (3, 1, 'DL', 'Digital Logic', 'Core'),
    (4, 1, 'Math-I', 'Mathematics I', 'Core'),
    (5, 1, 'Physics', 'Physics', 'Core'),
    (6, 2, 'DS', 'Discrete Structures', 'Core'),
    (7, 2, 'OOP', 'Object Oriented Programming', 'Core'),
    (8, 2, 'Microprocessor', 'Microprocessor', 'Core'),
    (9, 2, 'Math-II', 'Mathematics II', 'Core'),
    (10, 2, 'Statistics-I', 'Statistics I', 'Core'),
    (11, 3, 'DSA', 'Data Structures and Algorithms', 'Core'),
    (12, 3, 'NM', 'Numerical Method', 'Core'),
    (13, 3, 'CA', 'Computer Architecture', 'Core'),
    (14, 3, 'CG', 'Computer Graphics', 'Core'),
    (15, 3, 'Statistics-II', 'Statistics II', 'Core'),
    (16, 4, 'TOC', 'Theory of Computation', 'Core'),
    (17, 4, 'CN', 'Computer Networks', 'Core'),
    (18, 4, 'OS', 'Operating Systems', 'Core'),
    (19, 4, 'DBMS', 'Database Management System', 'Core'),
    (20, 4, 'AI', 'Artificial Intelligence', 'Core'),
    (21, 5, 'DAA', 'Design and Analysis of Algorithms', 'Core'),
    (22, 5, 'SAD', 'System Analysis and Design', 'Core'),
    (23, 5, 'Cryptography', 'Cryptography', 'Core'),
    (24, 5, 'Simulation', 'Simulation and Modeling', 'Core'),
    (25, 5, 'WebTech', 'Web Technology', 'Core'),
    (26, 5, 'Multimedia', 'Multimedia Computing', 'Elective'),
    (27, 5, 'Wireless', 'Wireless Networking', 'Elective'),
    (28, 5, 'ImageProcessing', 'Image Processing', 'Elective'),
    (29, 5, 'KM', 'Knowledge Management', 'Elective'),
    (30, 5, 'SocietyEthics', 'Society and Ethics in Information Technology', 'Elective'),
    (31, 5, 'MPD', 'Microprocessor Based Design', 'Elective'),
    (43, 7, 'AJP', 'Advanced Java Programming', 'Core'),
    (44, 7, 'DWDM', 'Data Warehousing and Data Mining', 'Core'),
    (45, 7, 'POM', 'Principles of Management', 'Core'),
    (46, 7, 'ProjectWork', 'Project Work', 'Core'),
    (47, 7, 'IR', 'Information Retrieval', 'Elective'),
    (48, 7, 'DBA', 'Database Administration', 'Elective'),
    (49, 7, 'SPM', 'Software Project Management', 'Elective'),
    (50, 7, 'NetworkSecurity', 'Network Security', 'Elective'),
    (51, 7, 'DSD', 'Digital System Design', 'Elective'),
    (52, 7, 'IntlMarketing', 'International Marketing', 'Elective'),
    (53, 8, 'ADB', 'Advanced Database', 'Core'),
    (54, 8, 'Internship', 'Internship', 'Core'),
    (55, 8, 'IPv6', 'Advanced Networking with IPv6', 'Elective'),
    (56, 8, 'DistNet', 'Distributed Networking', 'Elective'),
    (57, 8, 'GameTech', 'Game Technology', 'Elective'),
    (58, 8, 'DOODB', 'Distributed and Object Oriented Database', 'Elective'),
    (59, 8, 'Cloud', 'Introduction to Cloud Computing', 'Elective'),
    (60, 8, 'GIS', 'Geographical Information System', 'Elective'),
    (61, 8, 'DSS-ES', 'Decision Support System and Expert System', 'Elective'),
    (62, 8, 'MobileApp', 'Mobile Application Development', 'Elective'),
    (63, 8, 'RTS', 'Real Time Systems', 'Elective'),
    (64, 8, 'NSA', 'Network and System Administration', 'Elective'),
    (65, 8, 'Embedded', 'Embedded Systems Programming', 'Elective'),
    (66, 8, 'IBM', 'International Business Management', 'Elective'),
]
BY_IDX = {}
for row in COURSES:
    BY_IDX[row[0]] = {
        'idx': row[0], 'semester': row[1], 'folder': row[2],
        'hub': row[3], 'category': row[4],
    }

# ---------------------------------------------------------------------------
# Pre-processing fixes for source layout quirks
# ---------------------------------------------------------------------------
def apply_source_fixes():
    """Apply PDF layout fixes before parsing (call after syllabus text is loaded)."""
    ps.ensure_loaded()
    # Statistics I: "5. Random Variables..." is a unit heading in the PDF.
    if not getattr(ps, '_sta169_fixed', False):
        blk = ps.blocks[9]
        for i, line in enumerate(blk):
            if line.strip().startswith('5. Random Variables and Mathematical Expectation'):
                blk[i] = 'Unit 5: Random Variables and Mathematical Expectation (5 Hrs.)'
                break
        ps._sta169_fixed = True

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def norm_space(s):
    return re.sub(r'\s+', ' ', s.replace('\u00a0', ' ')).strip()


TEXT_FIXES = [
    ('internship durationshould', 'internship duration should'),
    ('internshipperiod', 'internship period'),
    ('planafter', 'plan after'),
    ('weekof', 'week of'),
    ('11thweek', '11th week'),
    ('committee.Students', 'committee. Students'),
    ('flowfor', 'flow for'),
    ('ProposalDefense- ', 'Proposal Defense - '),
    ('Midterm- ', 'Midterm - '),
    ('HagitAttiya', 'Hagit Attiya'),
]


def fix_text(s):
    for old, new in TEXT_FIXES:
        s = s.replace(old, new)
    return s


def smart_join(parts):
    """Join wrapped lines, taking care of words hyphenated across a line break."""
    out = ''
    for part in parts:
        seg = norm_space(part)
        if not seg:
            continue
        if not out:
            out = seg
        elif out[-1] in '-([/':
            out += seg
        else:
            out += ' ' + seg
    return fix_text(out)


def markdown_yaml_frontmatter(props):
    """YAML matching the hand-written 6th-semester notes."""
    lines = ['---']
    for key, val in props.items():
        if key == 'tags':
            lines.append('tags:')
            for tag in val:
                lines.append(f'  - {tag}')
        elif isinstance(val, bool):
            lines.append(f'{key}: {"true" if val else "false"}')
        elif isinstance(val, str):
            escaped = val.replace('"', '\\"')
            lines.append(f'{key}: "{escaped}"')
        else:
            lines.append(f'{key}: {val}')
    lines.append('---')
    return '\n'.join(lines)


def md_frontmatter(props):
    return markdown_yaml_frontmatter(props)


# ---------------------------------------------------------------------------
# Unit heading parsing
# ---------------------------------------------------------------------------
ROMAN_VALUES = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}


def roman_to_int(s):
    s = s.upper()
    total = 0
    prev = 0
    for ch in reversed(s):
        val = ROMAN_VALUES[ch]
        if val < prev:
            total -= val
        else:
            total += val
        prev = val
    return total


def parse_unit_heading(raw):
    s = norm_space(raw)
    m = re.match(r'^Unit\s*([0-9]+|[IVXLC]+)\s*[:.]?\s*(.*)$', s, re.I)
    if not m:
        raise ValueError(f'bad unit heading: {raw!r}')
    tok, rest = m.group(1), m.group(2)
    num = int(tok) if tok.isdigit() else roman_to_int(tok)
    hours = None
    for rx in (
        r'[\(\[]\s*(\d+)\s*(?:Hrs?\.?|Hours?|hrs?)\s*[\)\]]\.?',
        r'[\(\[]\s*(\d+)\s*[\)\]]',
        r'(\d+)\s*(?:Hrs?\.?|Hours?|hrs?)\b',
    ):
        mh = re.search(rx, rest, re.I)
        if mh:
            hours = int(mh.group(1))
            rest = (rest[:mh.start()] + ' ' + rest[mh.end():]).strip()
            break
    title = norm_space(rest)
    title = re.sub(r'^[\s:.\-–]+', '', title)
    title = re.sub(r'[\s:.\-–]+$', '', title)
    return num, title, hours


# ---------------------------------------------------------------------------
# General markdown helpers
# ---------------------------------------------------------------------------
ITEM_SUB_RE = re.compile(r'^(\d+(?:\.\d+)+\.?)\s*(.*)$')
ITEM_NUM_RE = re.compile(r'^(\d+\.)\s*(.*)$')
ITEM_BULLET_RE = re.compile(r'^[•]\s*(.*)$')
ITEM_DASH_RE = re.compile(r'^[-*]\s+(.*)$')
ITEM_LAB_NUM_RE = re.compile(r'^Lab\s+(\d+)\s*:\s*(.*)$', re.I)


def num_item_match(s):
    """Return (label, rest) if line starts a numbered syllabus item."""
    m = ITEM_SUB_RE.match(s)
    if m and m.group(2).strip():
        return m.group(1), m.group(2).strip()
    m = ITEM_NUM_RE.match(s)
    if m and m.group(2).strip():
        return m.group(1), m.group(2).strip()
    return None


def format_unit_body(lines, prose_only=False):
    """Format lines inside one unit as Markdown."""
    cleaned = [l for l in lines if l.strip()]
    if not cleaned:
        return []
    if not prose_only and not any(num_item_match(l.strip()) for l in cleaned):
        prose_only = True
    if prose_only:
        return format_prose_paragraphs(lines)

    items = []  # [label, text]
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        m = num_item_match(s)
        if m:
            label, rest = m
            items.append([label, rest])
        elif items:
            items[-1][1] = smart_join([items[-1][1], s])
        else:
            items.append([None, s])
    rendered = []
    for label, text in items:
        text = fix_text(norm_space(text))
        rendered.append(f'{label} {text}' if label else text)
    return ['  \n'.join(rendered)] if rendered else []


def format_prose_paragraphs(lines):
    paras = []
    cur = []

    def flush():
        nonlocal cur
        if cur:
            paras.append(smart_join(cur))
            cur = []

    for l in lines:
        if not l.strip():
            flush()
            continue
        if l.strip().startswith('Problems and illustrative examples'):
            flush()
            paras.append(smart_join([l]))
            continue
        cur.append(l)
    flush()
    # A blank line in the PDF often comes from a page break in the middle of a
    # sentence.  Re-join such fragments (never across the Statistics problem
    # note, which was appended as its own paragraph above).
    merged = []
    for p in paras:
        if merged and not p.strip().startswith('Problems and illustrative examples'):
            prev = merged[-1].rstrip().rstrip('"\'')
            if not prev.endswith(('.', '!', '?')):
                merged[-1] = smart_join([merged[-1], p])
                continue
        merged.append(p)
    return merged


def format_objectives(lines):
    return format_flow(lines)


def _line_indent(raw):
    return len(raw) - len(raw.lstrip(' '))


def format_flow(lines):
    """Format prose + bullet/numbered lists (for objectives, labs)."""
    blocks = []  # list of dicts: {'type':'p'|'list', ...}
    para = []
    active_list = None
    current_target = None  # dict with 'text' and maybe 'children'
    blank_seen = False
    last_item_indent = 0

    def flush_para():
        nonlocal para
        if para:
            txt = smart_join(para)
            # bold a short leading label such as "Tools Needed:" or a standalone "Samples:"
            m = re.match(r'^([A-Z][A-Za-z /&.-]{1,35}:)\s+(.*)$', txt)
            if m:
                txt = f'**{m.group(1)}** {m.group(2)}'
            elif re.match(r'^[A-Z][A-Za-z /&.-]{1,35}:$', txt):
                txt = f'**{txt}**'
            blocks.append({'type': 'p', 'text': txt})
            para = []

    def flush_list():
        nonlocal active_list, current_target
        if active_list is not None:
            blocks.append(active_list)
            active_list = None
            current_target = None

    def new_list(kind):
        nonlocal active_list
        active_list = {'type': 'list', 'kind': kind, 'items': []}

    def add_item(kind, text, raw_indent):
        nonlocal active_list, current_target, last_item_indent
        flush_para()
        if active_list is None or active_list['kind'] != kind:
            flush_list()
            new_list(kind)
        item = {'text': text, 'children': []}
        active_list['items'].append(item)
        current_target = item
        last_item_indent = raw_indent

    for raw in lines:
        s = raw.strip()
        indent = _line_indent(raw)
        if not s:
            if para:
                flush_para()
            blank_seen = True
            continue

        # nested bullet 'o' in lab lists
        m = re.match(r'^o\s+(.*)$', s)
        if m and indent >= 5 and active_list is not None and active_list['kind'] == 'bullet':
            if active_list['items']:
                item = active_list['items'][-1]
                item['children'].append(norm_space(m.group(1)))
                current_target = {'text': item['children'][-1], 'is_child': True}
                blank_seen = False
                continue

        # bullet
        m = ITEM_BULLET_RE.match(s) or ITEM_DASH_RE.match(s)
        if m:
            add_item('bullet', norm_space(m.group(1)), indent)
            blank_seen = False
            continue

        # Lab N: lines in IPv6 lab
        m = ITEM_LAB_NUM_RE.match(s)
        if m:
            add_item('bullet', norm_space(s), indent)
            blank_seen = False
            continue

        # numbered list item
        m = re.match(r'^(\d+)[.)]\s+(.*)$', s)
        if m:
            add_item('ol', f'{m.group(1)}. {norm_space(m.group(2))}', indent)
            blank_seen = False
            continue

        # continuation / plain text
        if current_target is not None and not para and (not blank_seen or indent > last_item_indent):
            if current_target.get('is_child'):
                # find child in last item and append
                ch = active_list['items'][-1]['children']
                ch[-1] = smart_join([ch[-1], s])
            else:
                current_target['text'] = smart_join([current_target['text'], s])
            blank_seen = False
            continue

        if blank_seen and current_target is not None:
            flush_list()
        para.append(s)
        blank_seen = False

    flush_para()
    flush_list()

    out = []
    for b in blocks:
        if b['type'] == 'p':
            out.append(b['text'])
        else:
            lines_out = []
            for item in b['items']:
                if b['kind'] == 'ol':
                    lines_out.append(item['text'])
                else:
                    lines_out.append(f"- {item['text']}")
                    for child in item['children']:
                        lines_out.append(f"  - {child}")
            out.append('\n'.join(lines_out))
    return out


BOOK_ITEM_RE = re.compile(r'^(\d+)[.)]?\s+(.*)$')


def format_books(lines):
    items = []
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if re.match(r'^Prerequisite\s*:', s, re.I):
            continue
        m = BOOK_ITEM_RE.match(s)
        if m:
            items.append(f"{m.group(1)}. {norm_space(m.group(2))}")
        else:
            if items:
                # continuation of the previous book entry
                # If previous line was literally "1. ...", preserve numbering
                items[-1] = smart_join([items[-1], s])
            else:
                items.append(norm_space(s))
    return items


# ---------------------------------------------------------------------------
# Details (Project Work / Internship) formatting
# ---------------------------------------------------------------------------
MAIN_DETAIL_HEADINGS = {
    'Citation and Referencing', 'Report Format Standards',
}


def is_details_heading(raw):
    if raw and raw[0].isspace():
        return None
    s = norm_space(raw)
    if not s or s.startswith('The '):
        return None
    if re.match(r'^[A-Fa-c]\.\s+\S', s) and len(s) < 90 and not s.endswith('.'):
        return ('sub', s.rstrip(':').strip())
    if s in MAIN_DETAIL_HEADINGS:
        return ('main', s)
    if s.endswith(':') and len(s) < 70 and re.match(r'^[A-Z]', s) and not re.search(r'[.;]$', s[:-1]):
        return ('main', s[:-1].strip())
    return None


def format_report_contents(lines, idx):
    """Render the nested Report Contents outline of Project Work / Internship."""
    items = []  # dict: depth, text, kind
    trailing = []
    top_idx = 0
    last_numeric_depth = 0
    last_kind = None
    last_item_depth = 0
    roman_depth = None
    special_depth = None
    ROMAN_ITEM_RE = re.compile(r'^(?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\.\s+', re.I)

    def add_item(depth, text, kind):
        nonlocal last_kind, last_item_depth, last_numeric_depth, special_depth
        items.append({'depth': depth, 'text': text, 'kind': kind})
        last_kind = kind
        last_item_depth = depth
        if kind == 'num':
            last_numeric_depth = depth
        if kind != 'bullet':
            special_depth = None

    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        s = norm_space(s)
        indent = _line_indent(raw)

        m_top = re.match(r'^(\d+)\.\s+Prescribed\b', s)
        if m_top:
            top_idx = int(m_top.group(1))
            add_item(0, s, 'top')
            continue

        if s.startswith('If structured approach') or s.startswith('If object oriented approach'):
            depth = last_numeric_depth + 1 if last_numeric_depth else 1
            items.append({'depth': depth, 'text': f'**{s}**', 'kind': 'special'})
            last_kind = 'special'
            last_item_depth = depth
            special_depth = depth
            continue

        # chapter line
        if re.match(r'^\d+\.\s+Chapter\b', s):
            add_item(1, s, 'chapter')
            continue

        # sub-numbered line e.g. 1.1. / 3.1.1.
        m = re.match(r'^(\d+(?:\.\d+)+\.?)\s*(.*)$', s)
        if m and m.group(2).strip():
            label, rest = m.group(1), m.group(2).strip()
            parts = [p for p in label.rstrip('.').split('.') if p]
            depth = len(parts) if top_idx == 3 else 1
            add_item(depth, f'{label} {rest}', 'num')
            continue

        # roman item i. / ii. ... (check before single-letter items)
        if ROMAN_ITEM_RE.match(s):
            if last_kind == 'roman':
                depth = roman_depth
            elif top_idx == 3:
                depth = (last_numeric_depth + 1) if last_numeric_depth else 1
            else:
                depth = last_item_depth + 1 if items else 1
            roman_depth = depth
            add_item(depth, s, 'roman')
            continue

        # letter item a. / b. / c.
        m = re.match(r'^([a-z])\.\s+(.*)$', s)
        if m:
            depth = 2 if top_idx in (1, 2) else last_item_depth + 1
            add_item(depth, f'{m.group(1)}. {m.group(2)}', 'letter')
            continue

        # numbered item 1. ...
        m = re.match(r'^(\d+)\.\s+(.*)$', s)
        if m:
            if top_idx in (1, 2):
                add_item(1, s, 'num')
            else:
                add_item(last_item_depth, s, 'num')
            continue

        # bullet item
        m = ITEM_BULLET_RE.match(s)
        if m:
            if special_depth is not None:
                depth = special_depth + 1
            elif items:
                depth = items[-1]['depth'] + 1
            else:
                depth = 1
            items.append({'depth': depth, 'text': norm_space(m.group(1)), 'kind': 'bullet'})
            last_kind = 'bullet'
            last_item_depth = depth
            continue

        # plain line
        if indent == 0 and top_idx == 3 and items:
            trailing.append(s)
        elif items:
            items[-1]['text'] = smart_join([items[-1]['text'], s])
        else:
            trailing.append(s)

    out = []
    if items:
        out_lines = []
        for it in items:
            text = f"**{it['text']}**" if it['kind'] == 'top' else it['text']
            out_lines.append('  ' * it['depth'] + f"- {text}")
        out.append('\n'.join(out_lines))
    if trailing:
        out.append(smart_join(trailing))
    return out


def format_details(lines, idx):
    """Convert Course Details block (Project Work / Internship)."""
    # Split into heading chunks
    chunks = []
    cur_heading = None
    cur_lines = []
    for raw in lines:
        h = is_details_heading(raw)
        if h:
            if cur_heading is not None or any(l.strip() for l in cur_lines):
                chunks.append((cur_heading, cur_lines))
            cur_heading = h
            cur_lines = []
        else:
            cur_lines.append(raw)
    if cur_heading is not None or any(l.strip() for l in cur_lines):
        chunks.append((cur_heading, cur_lines))

    out = []
    for heading, chunk_lines in chunks:
        if heading is not None:
            level, text = heading
            if level == 'main':
                out.append(f'### {text}')
            else:
                out.append(f'#### {text}')
        name = heading[1] if heading else ''
        if name == 'Report Contents':
            out.extend(format_report_contents(chunk_lines, idx))
        else:
            out.extend(format_details_generic(chunk_lines))
    return out


def format_details_generic(lines):
    blocks = []  # ('p', text) / ('ul', [lines]) / ('ol', [lines])
    para = []
    active = None  # {'kind':'ul'|'ol', 'items':[{'text':...}]}
    current_item = None
    current_item_indent = 0
    blank_seen = False

    def flush_para():
        nonlocal para
        if para:
            txt = smart_join(para)
            m = re.match(r'^([A-Z][A-Za-z /&.-]{1,35}:)\s+(.*)$', txt)
            if m:
                txt = f'**{m.group(1)}** {m.group(2)}'
            blocks.append(('p', txt))
            para = []

    def flush_list():
        nonlocal active, current_item
        if active is not None:
            if active['kind'] == 'ul':
                lines = [f"- {it['text']}" for it in active['items']]
                blocks.append(('p', '\n'.join(lines)))
            else:
                blocks.append(('p', '\n'.join(it['text'] for it in active['items'])))
            active = None
            current_item = None

    def item_match(s):
        mb = ITEM_BULLET_RE.match(s) or ITEM_DASH_RE.match(s)
        if mb:
            return 'ul', norm_space(mb.group(1))
        mn = re.match(r'^(\d+)[.)]\s+(.*)$', s)
        if mn:
            return 'ol', f'{mn.group(1)}. {norm_space(mn.group(2))}'
        ml = re.match(r'^([a-z])[.)]\s+(.*)$', s)
        if ml:
            return 'ul', f'{ml.group(1)}. {norm_space(ml.group(2))}'
        mr = re.match(r'^([ivx]+)[.)]\s+(.*)$', s, re.I)
        if mr:
            return 'ul', f'{mr.group(1)}. {norm_space(mr.group(2))}'
        return None

    for raw in lines:
        s = raw.strip()
        indent = _line_indent(raw)
        if not s:
            if para:
                flush_para()
            blank_seen = True
            continue

        # label-on-own line like "No of Copies: ..." / "Look and Feel: ..."
        mlab = re.match(r'^([A-Z][A-Za-z /&.-]{1,35}):\s+(.*)$', s)
        if mlab and indent == 0:
            flush_para()
            flush_list()
            blocks.append(('p', f'**{mlab.group(1)}:** {norm_space(mlab.group(2))}'))
            blank_seen = False
            continue

        if re.match(r'^Total\s*[–-]\s*', s):
            flush_para()
            flush_list()
            blocks.append(('p', f'**{s}**'))
            blank_seen = False
            continue

        match = item_match(s)
        if match:
            kind, full = match
            flush_para()
            if active is None or active['kind'] != kind:
                flush_list()
                active = {'kind': kind, 'items': []}
            active['items'].append({'text': full})
            current_item = active['items'][-1]
            current_item_indent = indent
            blank_seen = False
            continue

        if current_item is not None and (not blank_seen or indent > current_item_indent):
            current_item['text'] = smart_join([current_item['text'], s])
            blank_seen = False
            continue

        if current_item is not None:
            flush_list()
        para.append(s)
        blank_seen = False

    flush_para()
    flush_list()

    out = []
    for kind, content in blocks:
        if kind == 'p':
            out.append(content)
        else:
            out.append('\n'.join(content))
    return out


# ---------------------------------------------------------------------------
# Special lab tables (Statistics I / Statistics II)
# ---------------------------------------------------------------------------
TABLE_10 = """| S. No. | Title of the practical problems | No. of practical problems |
| ------ | ------------------------------- | ------------------------- |
| 1 | Computation of measures of central tendency (ungrouped and grouped data) Use of an appropriate measure and interpretation of results and computation of partition Values | 1 |
| 2 | Computation measures of dispersion (ungrouped and grouped data) and computation of coefficient of variation. | 1 |
| 3 | Measures of skewness and kurtosis using method of moments, Measures of Skewness using Box and whisker plot. | 2 |
| 4 | Scatter diagram, correlation coefficient (ungrouped data) and interpretation. Compute manually and check with computer output. | 1 |
| 5 | Fitting of lines of regression (Results to be verified with computer output) | 1 |
| 6 | Fitting of lines of regression and computation of correlation coefficient, Mean residual sum of squares, residual plot. | 1 |
| 7 | Conditional probability and Bayes theorem | 3 |
| 8 | Obtaining descriptive statistics of probability distributions | 2 |
| 9 | Fitting probability distributions in real data (Binomial, Poisson and Normal) | 3 |
| **Total** | Total number of practical problems | **15** |"""

TABLE_15 = """| S. No. | Practical problems | No. of practical problems |
| ------ | ------------------ | ------------------------- |
| 1 | Sampling distribution, random number generation, and computation of sample size | 1 |
| 2 | Methods of estimation (including interval estimation) | 1 |
| 3 | Parametric tests (covering most of the tests) | 3 |
| 4 | Non-parametric test(covering most of the tests) | 3 |
| 5 | Partial correlation | 1 |
| 6 | Multiple regression | 1 |
| 7 | Design of Experiments | 3 |
| | Stochastic process | 2 |
| **Total** | Total number of practical problems | **15** |"""


def format_lab(idx, lines):
    if idx in (10, 15):
        # split out S. No. table
        start = end = None
        for i, l in enumerate(lines):
            if l.strip().startswith('S. No.'):
                start = i
            if start is not None and 'Total number of practical problems' in l:
                end = i
                break
        if start is not None and end is not None:
            before = lines[:start]
            table = TABLE_10 if idx == 10 else TABLE_15
            label_idx = None
            for i, l in enumerate(before):
                if re.fullmatch(r'Practical problems\s*:?', l.strip(), re.I):
                    label_idx = i
                    break
            if label_idx is not None:
                return format_flow(before[:label_idx]) + ['**Practical problems**', table]
            return format_flow(before) + [table]
    return format_flow(lines)


# ---------------------------------------------------------------------------
# Syllabus Markdown generation
# ---------------------------------------------------------------------------

def section_label_books(label):
    low = label.lower()
    if 'recommended' in low:
        return 'Recommended Books'
    if 'reference' in low:
        return 'Reference Books'
    if 'text' in low:
        return 'Text Books'
    return label.strip()


def section_label_lab(label):
    low = label.lower()
    if '/ project work' in low:
        return 'Laboratory / Project Work'
    if '/ case study' in low:
        return 'Laboratory Work / Case Study'
    return 'Laboratory Works'


def generate_syllabus(idx):
    apply_source_fixes()
    cfg = BY_IDX[idx]
    meta, sections = ps.parse_sections(idx)

    # extract prerequisites out of the books sections
    prerequisites = []
    for s in sections:
        if s['kind'] == 'books':
            keep = []
            for l in s['lines']:
                m = re.match(r'^Prerequisite\s*:\s*(.*)$', l.strip(), re.I)
                if m:
                    prerequisites.append(norm_space(m.group(1)))
                else:
                    keep.append(l)
            s['lines'] = keep

    title = meta['title'] or ''
    code = meta['code'] or ''
    credit = meta['credit']
    nature = meta['nature'] or ''
    full_marks = norm_space(re.sub(r'\s*\+\s*', ' + ', meta['full_marks'] or ''))
    pass_marks = norm_space(re.sub(r'\s*\+\s*', ' + ', meta['pass_marks'] or ''))
    sem_num = cfg['semester']
    semester_roman = ROMAN[sem_num]

    folder = cfg['folder']
    sem_folder = SEM_FOLDER[sem_num]
    hub_stem = cfg['hub']
    subject_link = f'[[{sem_folder}/{hub_stem}|{hub_stem}]]'

    front = {
        'Course': '[[BSc.CSIT]]',
        'Subject': subject_link,
        'Topic': 'Syllabus',
        'Year': '2079',
        'tags': ['exam', 'syllabus', folder.lower()],
        'Semester': sem_num,
        'dg-publish': True,
    }

    body = [f'# {title} Syllabus', '']
    meta_lines = [
        f'**Course Code:** {code}',
        f'**Credit Hours:** {credit}',
        f'**Nature of the Course:** {nature}',
        f'**Full Marks:** {full_marks}',
        f'**Pass Marks:** {pass_marks}',
        f'**Semester:** {semester_roman}',
    ]
    if prerequisites:
        meta_lines.append('**Prerequisite:** ' + '; '.join(prerequisites))
    body.append('  \n'.join(meta_lines))
    body.append('')

    # Keep a consistent Description -> Objectives -> rest order.
    desc = [s for s in sections if s['kind'] == 'description']
    objs = [s for s in sections if s['kind'] == 'objectives']
    others = [s for s in sections if s['kind'] not in ('description', 'objectives')]
    sections = desc + objs + others

    for sec in sections:
        kind = sec['kind']
        label = sec['label']
        lines = sec['lines']
        if kind == 'description':
            paras = format_prose_paragraphs(lines)
            if not any(p.strip() for p in paras):
                continue
            body.append('## Course Description')
            body.append('')
            for p in paras:
                body.append(p)
                body.append('')
        elif kind == 'objectives':
            vals = format_objectives(lines)
            if not any(v.strip() for v in vals):
                continue
            body.append('## Course Objectives')
            body.append('')
            for v in vals:
                body.append(v)
                body.append('')
        elif kind == 'contents':
            body.append('## Course Contents')
            body.append('')
            if idx in (51, 56):
                units_out = format_inline_units(idx, lines)
            else:
                pre, units = ps.split_units(lines)
                units_out = []
                for u in units:
                    num, utitle, hours = parse_unit_heading(u['heading'])
                    if utitle:
                        h = f'## Unit {num}. {utitle}'
                    else:
                        h = f'## Unit {num}'
                    if hours is not None:
                        h += f' ({hours} Hrs.)'
                    units_out.append((h, format_unit_body(u['lines'])))
                if pre and any(l.strip() for l in pre):
                    # put any preface before units
                    pre_paras = format_prose_paragraphs(pre)
                    for p in pre_paras:
                        body.append(p)
                        body.append('')
            for h, unit_body in units_out:
                body.append(h)
                body.append('')
                for b in unit_body:
                    body.append(b)
                    body.append('')
        elif kind == 'lab':
            vals = format_lab(idx, lines)
            if not any(v.strip() for v in vals):
                continue
            body.append(f'## {section_label_lab(label)}')
            body.append('')
            for v in vals:
                body.append(v)
                body.append('')
        elif kind == 'projectwork':
            vals = format_prose_paragraphs(lines)
            body.append('## Project Work')
            body.append('')
            for v in vals:
                body.append(v)
                body.append('')
        elif kind == 'details':
            body.append('## Course Details')
            body.append('')
            for b in format_details(lines, idx):
                body.append(b)
                body.append('')
        elif kind == 'books':
            items = format_books(lines)
            if not any(i.strip() for i in items):
                continue
            body.append(f'## {section_label_books(label)}')
            body.append('')
            for it in items:
                body.append(it)
            body.append('')

    # remove trailing extra blank lines and collapse >1 blank
    clean = []
    for i, line in enumerate(body):
        if line == '' and clean and clean[-1] == '':
            continue
        clean.append(line)
    while clean and clean[-1] == '':
        clean.pop()
    props = front
    md = md_frontmatter(props) + '\n\n' + '\n'.join(clean) + '\n'
    md = fix_text(md)
    return md, meta, cfg


def format_inline_units(idx, lines):
    """Format units whose heading line also contains the first content line."""
    _, units = ps.split_units(lines)
    out = []
    for u in units:
        raw = u['heading']
        s = norm_space(raw)
        m = re.match(r'^Unit\s*([0-9]+|[IVXLC]+)\s*[:.]?\s*(.*)$', s, re.I)
        if not m:
            raise ValueError(f'bad inline unit heading: {raw!r}')
        tok, rest = m.group(1), m.group(2)
        num = int(tok) if tok.isdigit() else roman_to_int(tok)
        # hours at end
        mh = re.search(r'(\d+)\s*(?:Hrs?\.?|Hours?|hrs?)\s*$', rest, re.I)
        if not mh:
            raise ValueError(f'no hours in inline heading: {raw!r}')
        hours = int(mh.group(1))
        text = rest[:mh.start()].strip()
        text = norm_space(text)
        if idx == 56:
            if ':' not in text:
                raise ValueError(f'expected colon: {raw!r}')
            title, first = text.split(':', 1)
            title = title.strip()
            first = first.strip()
        else:  # 51
            if ':' in text:
                title, first = text.split(':', 1)
                title, first = title.strip(), first.strip()
            elif ',' in text:
                title, first = text.split(',', 1)
                title, first = title.strip(), first.strip()
            else:
                title, first = text.strip(), ''
        title = re.sub(r'\s*-\s*', '-', title) if title.lower().startswith('quine') else title
        title = norm_space(title)
        parts = []
        if first:
            parts.append(first)
        parts.extend(u['lines'])
        body = format_unit_body(parts)
        out.append((f'## Unit {num}. {title} ({hours} Hrs.)', body))
    return out


# ---------------------------------------------------------------------------
# Hubs / semester hubs
# ---------------------------------------------------------------------------

ORDINAL = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 5: '5th', 6: '6th', 7: '7th', 8: '8th'}


def generate_subject_hub(idx, syllabus_meta):
    apply_source_fixes()
    cfg = BY_IDX[idx]
    meta, _ = ps.parse_sections(idx)
    title = meta['title']
    sem_num = cfg['semester']
    sem_folder = SEM_FOLDER[sem_num]
    folder = cfg['folder']
    code = meta['code']
    credit = meta['credit']
    category = cfg['category']
    props = {
        'Course': '[[BSc.CSIT]]',
        'Semester': sem_num,
        'dg-publish': True,
    }
    lines = [
        f'# {title}',
        '',
        f'**Course Code:** {code} · **Type:** {category} · **Credit Hours:** {credit}',
        '',
        '**Quick links**',
        f'- [[{sem_folder}/{folder}/Syllabus|Syllabus]]',
        '',
        f'← Back to [[{sem_folder}/{sem_folder}|{ORDINAL[sem_num]} Semester]]',
    ]
    return md_frontmatter(props) + '\n\n' + '\n'.join(lines) + '\n'


def generate_semester_hub(sem_num):
    apply_source_fixes()
    sem_folder = SEM_FOLDER[sem_num]
    rows = []
    for row in COURSES:
        idx, sem, folder, hub, category = row
        if sem != sem_num:
            continue
        meta, _ = ps.parse_sections(idx)
        title = meta['title']
        code = meta['code']
        rows.append(
            f'| {title} | {code} | {category} | [[{sem_folder}/{hub}\\|{folder}]] | [[{sem_folder}/{folder}/Syllabus\\|Syllabus]] |'
        )
    props = {
        'Course': '[[BSc.CSIT]]',
        'Semester': sem_num,
        'dg-publish': True,
    }
    lines = [
        f'# {ORDINAL[sem_num]} Semester — BSc.CSIT',
        '',
        '**Tribhuvan University (TU), Nepal · 2079 Curriculum**',
        '',
        '> [!note] Syllabus available',
        '> Official 2079 syllabus extracted for all subjects. Notes, past papers, and exam analysis will be added as they are compiled.',
        '',
        '## Subjects',
        '',
        '| Subject | Code | Type | Hub | Syllabus |',
        '| ------- | ---- | ---- | --- | -------- |',
    ] + rows + [
        '',
        '← Back to [[BSc.CSIT|BSc.CSIT Hub]]',
    ]
    return md_frontmatter(props) + '\n\n' + '\n'.join(lines) + '\n'


def output_paths(cfg):
    sem_folder = SEM_FOLDER[cfg['semester']]
    return {
        'syllabus': pathlib.Path(sem_folder) / cfg['folder'] / 'Syllabus.md',
        'hub': pathlib.Path(sem_folder) / f"{cfg['hub']}.md",
    }


def build_all(fmt='vault'):
    """Return dict relpath -> content (relative to vault root)."""
    out = {}
    for row in COURSES:
        idx = row[0]
        cfg = BY_IDX[idx]
        md, meta, _ = generate_syllabus(idx)
        paths = output_paths(cfg)
        if fmt == 'vault':
            out[str(paths['syllabus'])] = md
            out[str(paths['hub'])] = generate_subject_hub(idx, meta)
        else:
            raise ValueError(fmt)
    for sem in (1, 2, 3, 4, 5, 7, 8):
        out[f'{SEM_FOLDER[sem]}/{SEM_FOLDER[sem]}.md'] = generate_semester_hub(sem)
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        # preview one or more indices
        for arg in sys.argv[2:]:
            idx = int(arg)
            md, meta, cfg = generate_syllabus(idx)
            print(md)
    else:
        outdir = pathlib.Path(os.environ.get('CSIT_SYLLABUS_GENERATED_DIR', 'generated_vault'))
        if outdir.exists():
            import shutil
            shutil.rmtree(outdir)
        files = build_all()
        for rel, content in files.items():
            p = outdir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding='utf-8')
        print(f'wrote {len(files)} files to {outdir}')
