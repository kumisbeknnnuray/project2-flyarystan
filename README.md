# Project 2 · FlyArystan: the aircraft turnaround bottleneck

**Data Analytics, Project 2, Task 2 · Nuray Kumisbek · December 2026**

| Step | Answer |
|---|---|
| **Problem** | FlyArystan flights leave late: summer OTP was 73 % in 2025 and 84 % in Jun–Aug 2026, and the regulator fined the airline 3.6 mln tenge after a delay. |
| **Bottleneck** | The **turnaround** between two flights of the same A320: 4–6 legs a day with 35–45 min turns leave no buffer, so one late arrival makes every next flight late. |
| **H1** | Departures are late more often when the inbound aircraft arrived late; tight turns and evening flights carry more delay. |
| **H0** | No difference (4 pre-registered pairs, see below). |
| **Result** | H0 rejected: a late inbound aircraft means **76 %** late departures vs **9 %**; tight turns **+4.5 min**; evening **+6.4 min** vs morning. Knock-on delays are **55 %** of all late departures. |
| **Advice** | Plan ≥45 min turns after the 2nd leg and in the Almaty evening wave, serve late-inbound aircraft first, keep one standby A320 in Almaty; then A/B test buffered schedule days. |

## Files

| File | What it is |
|---|---|
| `memo.pdf` | 1-page memo: problem → bottleneck → H1 → H0 → result → advice |
| `data_note.pdf` | Data note: sources, how the data was built, cleaning, bias check, what not to use it for + data dictionary |
| `data_raw.csv` | Raw flight log (7,580 rows × 16 columns), dirty on purpose: mixed formats, RU/EN names, duplicates, missing values, impossible numbers |
| `data_clean.csv` | Clean flight log (7,350 rows × 24 columns) |
| `analysis.ipynb` | Every cleaning step (raw → clean) and all hypothesis tests, with outputs |
| `simulate_data.py` | Generator of `data_raw.csv` (random seed 42) |
| `test_results.csv`, `fig_bottleneck.png` | Test results table and the chart used in the memo |
| `build_notebook.py`, `make_pdfs.py` | Helpers that write the notebook and the two PDFs |

## Hypotheses (written before testing, α = 0.05)

| # | H0 | Test | Result |
|---|---|---|---|
| 1 | Late-departure share is the same when the inbound aircraft was late (>15 min) and when it was on time | chi-square | 76.0 % vs 9.0 %, p < 0.001 → **H0 rejected** |
| 2 | Mean departure delay is the same for planned turns ≤40 min and ≥45 min | Welch t-test (+ Mann–Whitney) | 11.7 vs 7.2 min, +4.5 [3.6…5.4], p < 0.001 → **H0 rejected** |
| 3 | Mean departure delay is the same in the morning and in the evening | Welch t-test (+ Mann–Whitney) | 12.2 vs 5.8 min, +6.4 [5.1…7.6], p < 0.001 → **H0 rejected** |
| 4 | Late-departure share is the same for A320ceo and A320neo (another possible reason) | chi-square | 17.8 % vs 15.6 %, p = 0.02 → **H0 rejected**, but a small effect, probably route mix |

## Data

The flight log is **simulated** on a real base, because FlyArystan does not publish flight-level data. It is calibrated to the public OTP (84 % on-time in Jun–Aug 2026, simulated: 83.7 %), with real routes, fleet type and seat counts. Sources, assumptions and limits are in `data_note.pdf`. No personal data.

## Reproduce

```bash
pip install -r requirements.txt
python simulate_data.py                                  # -> data_raw.csv
jupyter nbconvert --to notebook --execute analysis.ipynb # -> data_clean.csv, test_results.csv, fig_bottleneck.png
python make_pdfs.py                                      # -> memo.pdf, data_note.pdf
```
