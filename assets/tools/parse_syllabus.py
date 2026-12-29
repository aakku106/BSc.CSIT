import os, re, pathlib, json, sys

RAW = ''
ALL_LINES = []
STARTS = []
blocks = None
TITLES = []

def raw_title(block):
    line = block[0].strip()
    m = re.match(r'Course Title\s*:\s*(.*?)(?:\s{2,}Full Marks|\s*Full Marks\s*:|\s*$)', line, re.I)
    return m.group(1).strip() if m else line

def load_text(path=None):
    global RAW, ALL_LINES, STARTS, blocks, TITLES
    if path is None:
        path = os.environ.get('CSIT_SYLLABUS_TEXT')
    if not path:
        path = pathlib.Path(__file__).with_name('csit-syllabus.txt')
    p = pathlib.Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f'Syllabus text not found: {p}. Run extract_syllabus.py first '
            '(or set CSIT_SYLLABUS_TEXT to pdftotext -layout output).'
        )
    RAW = p.read_text(encoding='utf-8', errors='replace').replace('\x0c', '\n')
    ALL_LINES = RAW.splitlines()
    STARTS = [i for i, l in enumerate(ALL_LINES) if l.strip().startswith('Course Title:')]
    blocks = []
    for n, s in enumerate(STARTS, 1):
        e = STARTS[n] if n < len(STARTS) else len(ALL_LINES)
        blocks.append(ALL_LINES[s:e])
    TITLES = [raw_title(b) for b in blocks]

def ensure_loaded():
    if blocks is None:
        load_text()

def clean_block(idx):
    # idx 1-based
    lines = list(blocks[idx-1])
    # strip trailing next course centered title & page numbers
    next_title = TITLES[idx] if idx < len(TITLES) else None
    # remove page footer numeric lines
    out = []
    for l in lines:
        s = l.strip()
        if re.fullmatch(r'\d{1,3}', s):
            continue
        out.append(l.rstrip())
    # trim trailing blank lines, then remove next title line if present
    while out and not out[-1].strip():
        out.pop()
    if next_title and out and out[-1].strip().lower() == next_title.strip().lower():
        out.pop()
        while out and not out[-1].strip():
            out.pop()
    # normalise bullets and ligatures
    norm = []
    for l in out:
        l = l.replace('\uf0b7', '•').replace('\uf0d8', '•').replace('▪', '•')
        l = l.replace('ﬁ', 'fi').replace('ﬀ', 'ff').replace('ﬂ', 'fl').replace('ﬃ', 'ffi')
        l = l.replace('\u00a0', ' ')
        norm.append(l)
    return norm

SECTION_PATTERNS = [
    ('description', re.compile(r'^Course Description\s*:\s*(.*)$', re.I)),
    ('objectives', re.compile(r'^(?:Course objectives?|Objectives?)\s*:\s*(.*)$', re.I)),
    ('contents', re.compile(r'^(?:Course Contents?|Contents)\s*:\s*(.*)$', re.I)),
    ('details', re.compile(r'^Course Details?\s*:\s*(.*)$', re.I)),
    ('lab', re.compile(r'^(?:Laboratory(?:\s*Works?)?(?:\s*/\s*(?:Project\s*|Case Study\s*)?Works?)?(?:\s*/\s*Case Study)?|Lab\s*Works?)\s*:\s*(.*)$', re.I)),
    ('projectwork', re.compile(r'^Project Work\s*:\s*(.*)$', re.I)),
]
BOOK_RE = re.compile(
    r'^(Text\s*/\s*Reference\s*[Bb]ooks?|Text\s+Books?\s*/\s*Reference\s+[Bb]ooks?|Text\s+Books?|Text\s+Book|Reference\s+Books?|References\s+Books?|References|Recommended\s+Books?|Reference\s+Book)\s*:?[ \t]*(.*)$'
)
UNIT_RE = re.compile(r'^Unit\s*(?:[0-9]+|[IVXLC]+)(?![A-Za-z0-9])', re.I)

def parse_meta(lines):
    meta = {'title': None, 'code': None, 'full_marks': None, 'pass_marks': None,
            'nature': None, 'credit': None, 'semester': None}
    for l in lines[:8]:
        s = l.strip()
        if not s: continue
        if s.lower().startswith('course title'):
            m = re.match(r'Course Title\s*:\s*(.*?)(?:\s{2,}Full Marks\s*:|Full Marks\s*:)\s*(.*)$', s, re.I)
            if m:
                meta['title'] = m.group(1).strip()
                meta['full_marks'] = m.group(2).strip()
            else:
                meta['title'] = re.sub(r'^Course Title\s*:\s*', '', s, flags=re.I).strip()
        elif re.match(r'Course\s*[Nn]o\.?', s, re.I):
            m = re.search(r'([A-Z]{3})\s*(\d{3})', s)
            if m: meta['code'] = m.group(1) + m.group(2)
            m = re.search(r'Pass Marks\s*:\s*(.*)$', s, re.I)
            if m: meta['pass_marks'] = m.group(1).strip()
        elif s.lower().startswith('nature of'):
            m = re.match(r'Nature of (?:the )?[Cc]ourse\s*:\s*(.*?)(?:\s{2,}Credit|\s*$)', s)
            if m: meta['nature'] = m.group(1).strip()
            m = re.search(r'Credit\s*(?:Hrs?\.?|Hours?)\s*:?\s*(\d+)', s, re.I)
            if m: meta['credit'] = int(m.group(1))
        elif re.match(r'Semester\s*:', s, re.I):
            m = re.search(r'Semester\s*:\s*([IVX]+)', s, re.I)
            if m: meta['semester'] = m.group(1).upper()
    return meta

def parse_sections(idx):
    ensure_loaded()
    lines = clean_block(idx)
    meta = parse_meta(lines)
    # find first section heading start
    start = None
    for i, l in enumerate(lines):
        s = l.strip()
        if i < 4:  # metadata lines
            continue
        if any(rx.match(s) for _, rx in SECTION_PATTERNS) or BOOK_RE.match(s) or UNIT_RE.match(s):
            start = i
            break
    if start is None:
        raise ValueError(f'no start block {idx}')
    sections = []
    cur = None
    for l in lines[start:]:
        s = l.strip()
        matched = False
        if UNIT_RE.match(s):
            # unit heading starts contents
            if cur is None or cur['kind'] != 'contents':
                cur = {'kind': 'contents', 'label': 'Course Contents', 'lines': []}
                sections.append(cur)
            cur['lines'].append(l)
            continue
        for kind, rx in SECTION_PATTERNS:
            m = rx.match(s)
            if m:
                label = s.split(':')[0].strip() if ':' in s else kind.title()
                cur = {'kind': kind, 'label': label, 'lines': []}
                rest = m.group(1).strip()
                if rest:
                    cur['lines'].append(rest)
                sections.append(cur)
                matched = True
                break
        if matched: continue
        m = BOOK_RE.match(s)
        if m:
            label = m.group(1).strip()
            raw = s[:len(s)-len(m.group(2))].strip()
            # canonical label from source text before colon
            label_clean = re.sub(r'\s*:\s*$', '', s[:len(s)-len(m.group(2))].rstrip())
            cur = {'kind': 'books', 'label': label_clean, 'lines': []}
            rest = m.group(2).strip()
            if rest:
                cur['lines'].append(rest)
            sections.append(cur)
            continue
        if cur is None:
            cur = {'kind': 'misc', 'label': 'Misc', 'lines': []}
            sections.append(cur)
        cur['lines'].append(l)
    return meta, sections

def split_units(lines):
    units = []
    cur = None
    pre = []
    for l in lines:
        s = l.strip()
        if UNIT_RE.match(s):
            if cur is not None:
                units.append(cur)
            cur = {'heading': s, 'lines': []}
        else:
            if cur is None: pre.append(l)
            else: cur['lines'].append(l)
    if cur is not None: units.append(cur)
    return pre, units

if __name__ == '__main__':
    ensure_loaded()
    for idx in range(1, len(blocks) + 1):
        meta, sections = parse_sections(idx)
        if idx in range(32,43):
            continue
        kinds = [s['kind'] for s in sections]
        desc = f"{idx:02d} {meta['code']} {meta['title']} | {kinds}"
        warnings = []
        if meta['title'] is None: warnings.append('NO TITLE')
        if meta['code'] is None: warnings.append('NO CODE')
        if meta['credit'] is None: warnings.append('NO CREDIT')
        if meta['semester'] is None: warnings.append('NO SEM')
        contents = [s for s in sections if s['kind']=='contents']
        if contents:
            pre, units = split_units(contents[-1]['lines'])
            if pre and any(x.strip() for x in pre): warnings.append(f'CONTENTS PRE: {pre[:2]}')
            if not units: warnings.append('NO UNITS')
            # count weird unit headings
            for u in units:
                if 'Hrs' not in u['heading'] and 'hr' not in u['heading'].lower(): warnings.append('UNIT NO HRS: '+u['heading'])
        else:
            warnings.append('NO CONTENTS')
        print(desc + (' !! '+'; '.join(warnings) if warnings else ''))
