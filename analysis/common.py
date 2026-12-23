"""Shared loading and credit parsing for the analysis scripts."""
import csv, re, os, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'analysis', 'out')
DAY0 = dt.date(2026, 9, 20)          # candidates published; 21 Sep is day 1
WIN = (dt.date(2026, 12, 5), dt.date(2026, 12, 12))   # our window, by entry date

# Searcher groups, matched on the credit text. Order matters (first hit wins).
GROUPS = [
    ('Das',        r'Bhabani Sankar Das|007bsd'),
    ('Saarinen',   r'Saarinen'),
    ('LK-Hunter',  r'LK-PQC-Hunter|LKQ PQC Hunter'),
    ('Xiong-Wang', r'Zhenyu Xiong'),
    ('Kr0emer-Peng', r'Kr0emer|Chen Peng'),
    ('MechCrypto', r'MechCrypto|Zhengyang Wang'),
    ('CryptVerify', r'CryptVerify|Zhiqiang Yang'),
    ('Feussner',   r'Feussner'),
    ('Sun',        r'Sun Shuzhou'),
    ('ShanghaiAI', r'Shanghai AI Lab|Hao Yan'),
    ('PQC-X',      r'Louiso|Jintai Ding|PQC-X'),
]
def group_of(text):
    """Group of the party named first in the text (earliest match wins)."""
    best = None
    for g, pat in GROUPS:
        m = re.search(pat, text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), g)
    return best[1] if best else 'Other'

def parts(credit):
    """Split a Credit field into (group, relation) pairs. relation is one of
    primary / independent / extension / other, read from the tracker's wording."""
    out = []
    for i, p in enumerate([x.strip() for x in credit.split(';') if x.strip()]):
        if i == 0:
            rel = 'primary'
        elif re.search(r'independent|concurrent|rediscover', p, re.I):
            rel = 'independent'
        elif re.search(r'exten', p, re.I):
            rel = 'extension'
        else:
            rel = 'other'
        out.append((group_of(p), rel))
    return out

def load(active_only=True):
    R = list(csv.DictReader(open(os.path.join(OUT, 'record.csv'), encoding='utf-8')))
    for r in R:
        r['d'] = dt.date.fromisoformat(r['date'])
        r['day'] = (r['d'] - DAY0).days
        r['parts'] = parts(r['credit'])
        r['primary'] = r['parts'][0][0]
        r['groups'] = {g for g, _ in r['parts']}
        if re.search(GROUPS[0][1], r['credit']):      # credited anywhere in the field, even after another name
            r['groups'].add('Das')
        r['indep'] = {g for g, rel in r['parts'] if rel in ('primary', 'independent')}
    if active_only:
        R = [r for r in R if r['status'] != 'Withdrawn']
    return R
