#!/usr/bin/env python3
"""Step 1. Parse the saved ngcc.dev candidate pages (data/ngccdev/*.html, snapshot
of 2026-12-14) into one table, analysis/out/record.csv. Written independently of
data/all_ngcc_entries.json so that check.py can compare the two."""
import re, html, csv, glob, os, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Page(HTMLParser):
    """Collect, per <h2 class="issue-heading">, the heading text and the first
    meta table that follows it, as {th: td-text}."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.entries, self.cur = [], None
        self.in_h2 = self.in_meta = False
        self.cell = None; self.buf = []; self.th = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'h2' and 'issue-heading' in (a.get('class') or ''):
            self.cur = {'_head': '', '_meta_done': False}; self.entries.append(self.cur)
            self.in_h2 = True; self.buf = []
        elif tag == 'table' and self.cur is not None and not self.cur['_meta_done'] \
                and 'issue-meta' in (a.get('class') or ''):
            self.in_meta = True
        elif self.in_meta and tag in ('th', 'td'):
            self.cell = tag; self.buf = []
    def handle_endtag(self, tag):
        if tag == 'h2' and self.in_h2:
            self.cur['_head'] = ' '.join(''.join(self.buf).split()); self.in_h2 = False
        elif self.in_meta and tag == 'th':
            self.th = ' '.join(''.join(self.buf).split()); self.cell = None
        elif self.in_meta and tag == 'td':
            self.cur[self.th] = ' '.join(''.join(self.buf).split()); self.cell = None
        elif tag == 'table' and self.in_meta:
            self.in_meta = False; self.cur['_meta_done'] = True
    def handle_data(self, data):
        if self.in_h2 or (self.in_meta and self.cell):
            self.buf.append(data)

rows = []
for path in sorted(glob.glob(os.path.join(ROOT, 'data', 'ngccdev', '*.html'))):
    cand = os.path.basename(path)[:-5]
    if not re.fullmatch(r'(hash|kem|kex|sign)-\d+', cand):
        continue
    p = Page(); p.feed(open(path, encoding='utf-8').read())
    for e in p.entries:
        m = re.match(r'((?:hash|kem|kex|sign)-\d+-\d+):\s*(.*)', e['_head'])
        if not m:
            print('unparsed heading', cand, e['_head'][:60], file=sys.stderr); continue
        rows.append(dict(id=m.group(1), cand=cand, family=cand.split('-')[0],
                         title=m.group(2), severity=e.get('Severity', ''),
                         scope=e.get('Scope', ''), status=e.get('Status', ''),
                         discovery=e.get('Discovery', ''), date=e.get('Date', ''),
                         credit=e.get('Credit', '')))
out = os.path.join(ROOT, 'analysis', 'out', 'record.csv')
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'entries from', len({r['cand'] for r in rows}), 'candidate pages ->', out)
