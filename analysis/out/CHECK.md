# Independent check (check.py, 2026-12-21)

## a. Recount from the raw pages (regular expressions, no shared parser)
- active: regex 848, analysis 848 (equal)
- ours: regex 185, analysis 185 (equal)
- window_all: regex 194, analysis 194 (equal)
- ours_in_window: regex 147, analysis 147 (equal)
- first7: regex 192, analysis 192 (equal)
- cum_4dec: regex 654, analysis 654 (equal)
- ledger of 13 Dec lists 185 entries; pages credit us on 185
PASS  headline counts reproduce by a second route

## b. Estimators on synthetic data with known truth
- Goel-Okumoto, true total 450: fitted median 449 (5-95%: 412-485); 95% interval covers the held-out count in 90% of 400 runs; largest actual/predicted ratio 2.4
PASS  the fitting code recovers a true saturating process, so a miss on the real record is a property of the record
- Chapman estimate, true population 2000: independent searchers 1960; if the later searcher drops 50% / 90% / 97% of what is already public: 3346 / 13227 / 31768
PASS  estimator is right for blind searchers and inflates without bound when known findings are skipped
- 40 true classes, 185 draws: seen 31.2, Chao1 41.7 (a lower bound); Good-Turing new-class probability 0.053 against true 0.053
PASS  Good-Turing is accurate; Chao1 behaves as a lower bound

## c. Sensitivity
- H1, cut-off 14 Nov moved by -3..+3 days: best-case actual/forecast ratio stays between 3.1 and 4.8
- H1, cut-off 4 Dec moved by -3..+3 days: best-case actual/forecast ratio stays between 2.9 and 5.7
- H1, Confirmed entries only, cut 4 Dec: ratio 5.5 (175 actual, 32 forecast by Power law)
- H1, our entries removed, cut 4 Dec: ratio 1.4 (47 actual, 34 forecast by Power law)
- H1, our entries removed, cut 14 Nov: ratio 3.1 (241 actual, 79 forecast by Power law)
- H2, share of named searchers' entries inside their own busiest window: 3 days 0.44, 7 days 0.63, 14 days 0.70; if searchers shared one common timeline the 7-day share would be 0.25 (97.5% point 0.27)
- H3, share rated implementation: ours (all 185) 74%, all other entries 54%
- H3, share rated design: ours (all 185) 21%, all other entries 37%
- H3, share rated Critical: ours (all 185) 14%, all other entries 28%
- H3, share rated Low: ours (all 185) 48%, all other entries 40%
- H3, share rated Trivial: ours (all 185) 34%, all other entries 45%
- H3, share rated Moderate: ours (all 185) 62%, all other entries 45%
- H3, share rated Non-trivial or Hard: ours (all 185) 4%, all other entries 10%
- of our 185, 47 are credits on entries first credited to someone else; of those 14 are Critical, against 11 Critical among the 138 first-credited to us

## d. Bootstrap intervals (2000 resamples of entries)
- implementation share, ours in window minus first two months: 95% interval +14 to +30 points
- Critical share, same comparison: -29 to -16 points

## e. Verdict per claim
- **H1: HOLDS.** all four models, both cut-offs: actual above the 95% forecast interval; best-case ratio 3.1-4.8 (14 Nov) and 2.9-5.7 (4 Dec). With our entries removed the 4 Dec forecast is met (ratio 1.4); the 14 Nov forecast is still missed (ratio 3.1).
- **H2: HOLDS.** 63% of named searchers' entries fall in their own busiest 7 days, against 25% under a common timeline
- **H3: HOLDS, and it cuts both ways.** ours are more implementation (74% vs 54%), fewer Critical (14% vs 28%), and almost none rated Non-trivial or Hard to discover (4% vs 10%); no preference for less-examined candidates (Spearman 0.12, p 0.18)
- **H4: FAILS as a population estimate; usable as a rate for blind searchers only.** tracker-wide Chao1 gives 9177 and pairwise Chapman 1,000-33,000: section b shows this is what skipping public findings produces. What survives: a blind run had 58 of 115 results already on record by its own count, and 8 of 27 by the tracker's credits
- **H5: HOLDS.** 26 classes seen, Chao1 29, chance the next finding opens a new class 3.2%; three classes carry 51% of the 185. Class labels are ours.
