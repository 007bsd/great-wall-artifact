#!/usr/bin/env python3
"""Fetch the 119 ngcc.dev candidate pages listed in data/pages.txt into
data/ngccdev/. The pages are not redistributed here. ngcc.dev is revised
continuously, so pages fetched today differ from the snapshot of 14 December
2026 used in the paper; analysis/out/MANIFEST.md5 lists the MD5 sums of that
snapshot and analysis/out/record.csv is the table parsed from it."""
import os, time, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
dst = os.path.join(here, 'ngccdev'); os.makedirs(dst, exist_ok=True)
for name in open(os.path.join(here, 'pages.txt')).read().split():
    req = urllib.request.Request('https://ngcc.dev/reports/' + name, headers={'User-Agent': 'great-wall-artifact'})
    open(os.path.join(dst, name), 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    print(name); time.sleep(1)
