# After the Gold Rush: data and scripts

Data and scripts for Section 7, "Analysis of the public record", of the paper
*After the Gold Rush: Eight Days of AI-Assisted Cryptanalysis of the Chinese
NGCC Round-1 Candidates* by Bhabani Sankar Das.

The attacks of the paper are not reproduced here. Each has a public report
with its reproducer in the
[ngcc-harness issues](https://github.com/ngcc-dev/ngcc-harness/issues?q=is:issue+author:007bsd),
and the paper cites the ngcc.dev entry for each.

## What is here

| Path | Content |
|---|---|
| `analysis/out/record.csv` | The record: 853 ngcc.dev entries (848 active, 5 withdrawn) parsed from the candidate pages as saved on 14 December 2026 |
| `analysis/out/MANIFEST.md5` | MD5 sums of the saved pages |
| `data/entries.csv`, `data/ledger_2026-12-13.yaml` | The 185 findings credited to this work, as of 13 December 2026, with our defect-class labels |
| `analysis/parse.py` | Builds `record.csv` from saved pages |
| `analysis/analyze.py` | Computes every number of Section 7 into `out/results.json` |
| `analysis/check.py` | Second-route recount, estimators on simulated data with known truth, sensitivity, bootstrap; writes `out/CHECK.md` |
| `analysis/figures.py` | Draws the figures of Section 7 into `analysis/fig/` |
| `data/fetch_pages.py` | Fetches the current candidate pages from ngcc.dev |

## Run

```
pip install numpy matplotlib
python3 analysis/analyze.py
python3 analysis/check.py
python3 analysis/figures.py
```

`analyze.py` reads `record.csv` and reproduces `out/results.json` exactly.
`out/CHECK.md` gives a verdict for each claim of the section.

## The saved pages

The ngcc.dev pages are the work of the tracker and the people it credits, and
are not redistributed here. Two things follow.

- `record.csv` is the table parsed from the snapshot. E-mail addresses in the
  Credit field have been removed; names are unchanged, and the analysis does
  not use the addresses.
- Part (a) of `check.py` recounts the headline numbers from the raw pages and
  is skipped when `data/ngccdev/` is absent. The shipped `out/CHECK.md` is
  from the run with the snapshot present. `data/fetch_pages.py` fetches the
  pages as they are today; the tracker is revised continuously, so a recount
  on today's pages will not match the snapshot of 14 December.

## Licence

Code is under the MIT License. Our data and text are under CC BY 4.0. The
entries in `record.csv` are quoted from ngcc.dev; cite each finding by its
identifier with the people named in its Credit field, as ngcc.dev asks.
