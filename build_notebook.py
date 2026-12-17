"""Helper: writes analysis.ipynb (cleaning + hypothesis tests). Run once, then execute the notebook."""
import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: cells.append(nbf.v4.new_code_cell(s))

md("""# Project 2 · FlyArystan: aircraft turnaround as the bottleneck of on-time departures

**Problem:** FlyArystan passengers face delays; the regulator fined the airline 3.6 mln tenge for not caring for passengers during a delay, and summer on-time performance (OTP) was only 73 % in 2025 (84 % in Jun–Aug 2026).
**Bottleneck:** the turnaround between two flights of the same aircraft. A low-cost airline flies each A320 4–6 times a day with 35–45 min turns, so one late plane makes the next flights late (reactionary delay).

This notebook: **(1)** turns `data_raw.csv` into `data_clean.csv` step by step, **(2)** tests 4 pre-registered H0/H1 pairs.
Hypotheses were written before looking at the results. α = 0.05. Run top-to-bottom → same file and same numbers.""")

code("""import pandas as pd, numpy as np
from scipy import stats
import matplotlib.pyplot as plt
pd.set_option('display.width', 160)
raw = pd.read_csv('data_raw.csv', dtype=str, keep_default_na=False)
print(raw.shape); raw.head()""")

md("## Part 1 · Cleaning\n### Step 1 – duplicates\nThe export has a new `record_id` for every row, so a double-exported flight is a duplicate on **all other columns**.")
code("""before = len(raw)
df = raw.drop_duplicates(subset=[c for c in raw.columns if c != 'record_id']).copy()
print(f'removed {before-len(df)} duplicate rows -> {len(df)} rows')""")

md("### Step 2 – missing-value codes\n`''`, `N/A`, `-`, `нет данных` all mean *missing* → one code: `NaN`.")
code("""MISSING = ['', 'N/A', '-', 'нет данных']
df = df.replace(MISSING, np.nan)
df.isna().sum()[lambda s: s > 0]""")

md("### Step 3 – dates (4 formats → one `datetime`)")
code("""def parse_date(s):
    for f in ('%Y-%m-%d', '%d.%m.%Y', '%m/%d/%Y', '%d %B %Y'):
        try: return pd.to_datetime(s, format=f)
        except (ValueError, TypeError): pass
    return pd.NaT
df['flight_date'] = df['flight_date'].map(parse_date)
print('unparsed dates:', df.flight_date.isna().sum(), '| range:', df.flight_date.min().date(), '→', df.flight_date.max().date())""")

md("### Step 4 – airports (IATA / English / Russian / lower case → IATA code)")
code("""AIRPORT = {'almaty':'ALA','алматы':'ALA','ala':'ALA','astana':'NQZ','астана':'NQZ','nur-sultan':'NQZ','nqz':'NQZ',
 'shymkent':'CIT','шымкент':'CIT','cit':'CIT','karaganda':'KGF','караганда':'KGF','kgf':'KGF',
 'oskemen':'UKK','усть-каменогорск':'UKK','ukk':'UKK','aktobe':'AKX','актобе':'AKX','akx':'AKX',
 'atyrau':'GUW','атырау':'GUW','guw':'GUW','aktau':'SCO','актау':'SCO','sco':'SCO',
 'uralsk':'URA','уральск':'URA','ura':'URA','semey':'PLX','семей':'PLX','plx':'PLX',
 'kyzylorda':'KZO','кызылорда':'KZO','kzo':'KZO','pavlodar':'PWQ','павлодар':'PWQ','pwq':'PWQ'}
for c in ['origin', 'destination']:
    df[c] = df[c].str.strip().str.lower().map(AIRPORT)
print('unmapped airports:', df[['origin','destination']].isna().sum().sum()); df.origin.value_counts()""")

md("### Step 5 – aircraft type\nSpelling variants → `A320neo` / `A320ceo`. A missing type is filled from the same `aircraft_id` (one tail always has one type) — no guessing.")
code("""t = df['aircraft_type'].str.lower().str.replace('-', '').str.replace(' ', '')
df['aircraft_type'] = np.select([t.str.contains('neo') | t.eq('a320n'), t.notna()], ['A320neo', 'A320ceo'], None)
df.loc[df.aircraft_type.isna(), 'aircraft_type'] = np.nan
type_by_ac = df.dropna(subset=['aircraft_type']).groupby('aircraft_id').aircraft_type.agg(lambda s: s.mode()[0])
df['aircraft_type'] = df['aircraft_type'].fillna(df['aircraft_id'].map(type_by_ac))
print(df.aircraft_type.value_counts(dropna=False))""")

md("### Step 6 – delays to one unit (minutes)\nValues came as `25`, `25 min`, `25 мин`, `0:25` (H:MM) and `0.42 h` (hours). All → integer minutes.")
code("""def to_minutes(v):
    if pd.isna(v): return np.nan
    s = str(v).strip().lower().replace('мин', '').replace('min', '').strip()
    if s.endswith('h'): return round(float(s[:-1]) * 60)
    if ':' in s:
        h, m = s.split(':'); return int(h) * 60 + int(m)
    return float(s)
for c in ['dep_delay_min', 'arr_delay_min']:
    df[c] = df[c].map(to_minutes)
df[['dep_delay_min', 'arr_delay_min']].describe()""")

md("""### Step 7 – impossible numbers and outliers
* `9999`, `-400`, `-999` are system codes / typos: an A320 can't leave 7 hours early and 9999 min ≈ a week. Rule: delay < −30 min or > 1440 min (24 h) → `NaN`.
* Long but **possible** delays (2–6 h) are **kept**: they are exactly the passengers the regulator fined the airline for.
* `pax_booked > seats` is impossible (extra-digit typo) → `NaN`.""")
code("""for c in ['dep_delay_min', 'arr_delay_min']:
    bad = (df[c] < -30) | (df[c] > 1440)
    print(c, 'impossible ->NaN:', bad.sum()); df.loc[bad, c] = np.nan
for c in ['seats', 'pax_booked', 'leg_of_day', 'block_time_min', 'sched_turn_min']:
    df[c] = pd.to_numeric(df[c])
bad_pax = df.pax_booked > df.seats
print('pax > seats ->NaN:', bad_pax.sum()); df.loc[bad_pax, 'pax_booked'] = np.nan
q1, q3 = df.dep_delay_min.quantile([.25, .75]); upper = q3 + 3 * (q3 - q1)
print(f'IQR check: {(df.dep_delay_min > upper).sum()} flights above {upper:.0f} min — kept (real long delays)')""")

md("### Step 8 – scheduled time (`17.25` → `17:25`) and a full datetime")
code("""df['sched_dep_local'] = df['sched_dep_local'].str.replace('.', ':', regex=False)
df['sched_dep_dt'] = pd.to_datetime(df.flight_date.dt.strftime('%Y-%m-%d') + ' ' + df.sched_dep_local, format='%Y-%m-%d %H:%M')
# last legs of a long day leave after midnight: the time belongs to the next calendar day, and to the evening wave
after_midnight = (df.sched_dep_dt.dt.hour < 5) & (df.leg_of_day > 1)
df.loc[after_midnight, 'sched_dep_dt'] += pd.Timedelta(days=1)
print('departures after midnight moved to next day:', after_midnight.sum())
df['dep_hour'] = df.sched_dep_dt.dt.hour""")

md("""### Step 9 – the inbound flight (key variable for the bottleneck)
For every leg we look up the **previous leg of the same aircraft on the same day** and take its arrival delay.
This is done *before* dropping rows, so a leg whose own departure delay is missing still tells us how late the next flight's aircraft arrived.
Leg 1 of the day has no inbound flight (aircraft stood overnight) → `NaN`, by design.""")
code("""prev = df[['aircraft_id', 'flight_date', 'leg_of_day', 'arr_delay_min']].copy()
prev['leg_of_day'] += 1
prev = prev.rename(columns={'arr_delay_min': 'inbound_arr_delay_min'})
df = df.merge(prev, on=['aircraft_id', 'flight_date', 'leg_of_day'], how='left')
print('legs with known inbound delay:', df.inbound_arr_delay_min.notna().sum())""")

md("""### Step 10 – missing target and missing cause
* `dep_delay_min` is the **target** for H0. It can't be invented → rows with no departure delay are dropped (≈1–2 %, spread randomly over routes and hours, so no group is hit harder).
* `arr_delay_min` missing → kept (only the next leg's inbound value becomes `NaN`).
* `pax_booked` missing → kept as `NaN`; not used in any test, so no imputation needed.
* `delay_cause` missing → `none` if the flight was on time (≤15 min), else `unknown`.""")
code("""n0 = len(df); df = df.dropna(subset=['dep_delay_min']); print('dropped (no target):', n0 - len(df))
late = df.dep_delay_min > 15
df.loc[df.delay_cause.isna() & ~late, 'delay_cause'] = 'none'
df.loc[df.delay_cause.isna() & late, 'delay_cause'] = 'unknown'""")

md("### Step 11 – derived columns and save")
code("""df['month'] = df.flight_date.dt.strftime('%Y-%m')
df['on_time_15'] = (df.dep_delay_min <= 15).astype(int)              # OTP definition used by FlyArystan
df['inbound_late'] = np.where(df.inbound_arr_delay_min.isna(), np.nan, (df.inbound_arr_delay_min > 15).astype(float))
df['tight_turn'] = np.where(df.sched_turn_min.isna(), np.nan, (df.sched_turn_min <= 40).astype(float))
df['dep_period'] = pd.cut(df.dep_hour.where(df.dep_hour >= 5, df.dep_hour + 24), [5, 12, 18, 29], right=False, labels=['morning', 'afternoon', 'evening'])   # 00:00–04:59 = end of the evening wave
df['load_factor'] = (df.pax_booked / df.seats).round(3)
cols = ['flight_date','month','flight_no','aircraft_id','aircraft_type','seats','origin','destination','sched_dep_dt','dep_hour',
        'dep_period','leg_of_day','sched_turn_min','tight_turn','block_time_min','inbound_arr_delay_min','inbound_late',
        'dep_delay_min','arr_delay_min','on_time_15','pax_booked','load_factor','delay_cause']
clean = df[cols].sort_values(['flight_date','aircraft_id','leg_of_day']).reset_index(drop=True)
clean.insert(0, 'flight_id', [f'F{i:05d}' for i in range(1, len(clean)+1)])
clean['flight_date'] = clean.flight_date.dt.date
clean.to_csv('data_clean.csv', index=False)
assert clean.drop(columns='flight_id').duplicated().sum() == 0
print(clean.shape); print(clean.dtypes)""")

md("### Quick look: overall OTP and where delays come from")
code("""print(f"On-time departures (≤15 min): {clean.on_time_15.mean():.1%}   (public anchor: 84 % Jun–Aug 2026)")
print(clean[clean.on_time_15 == 0].delay_cause.value_counts(normalize=True).round(3))
clean.groupby('leg_of_day').on_time_15.mean().round(3)""")
code("""fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
s = clean.groupby('leg_of_day').dep_delay_min.mean()
ax[0].bar(s.index, s.values, color='#c8a400'); ax[0].set(title='Average departure delay by leg of the day', xlabel='leg of the day (same aircraft)', ylabel='minutes')
l = clean.dropna(subset=['inbound_late']).groupby('inbound_late').on_time_15.apply(lambda x: 1 - x.mean())
ax[1].bar(['inbound on time', 'inbound late >15 min'], l.values * 100, color=['#7a7a7a', '#b3261e'])
ax[1].set(title='Share of departures >15 min late', ylabel='%')
for i, v in enumerate(l.values): ax[1].text(i, v*100 + 1, f'{v:.0%}', ha='center')
plt.tight_layout(); plt.savefig('fig_bottleneck.png', dpi=160); plt.show()""")

md("""## Part 2 · Hypotheses (written before the tests)
Possible reasons the turnaround step gets stuck (no overlap, together they cover the step):
1. **Late inbound aircraft + too little buffer** in the scheduled turn (knock-on delay) ← most likely, tested first (H1, H2, H3)
2. Congestion at the airport / ATC
3. Technical problems of the aircraft (fleet type) (H4)
4. Ground handling / boarding speed

| # | H1 (my guess) | H0 (tested) | Test |
|---|---|---|---|
| 1 | Departures are late more often when the inbound aircraft arrived >15 min late | Late-departure share is the same for late and on-time inbound aircraft | chi-square |
| 2 | Tight scheduled turns (≤40 min) give longer departure delays than turns ≥45 min | Mean departure delay is the same for tight and buffered turns | Welch t-test (+ Mann–Whitney) |
| 3 | Delay builds up during the day: evening departures are later than morning ones | Mean departure delay is the same in the morning (05–12) and evening (≥18:00, incl. after midnight) | Welch t-test (+ Mann–Whitney) |
| 4 | A320ceo (older) are late more often than A320neo | Late-departure share is the same for both types | chi-square |""")

code("""results = []
def report(name, p, effect):
    verdict = 'H0 rejected' if p < 0.05 else 'H0 not rejected'
    results.append(dict(test=name, p_value=p, effect=effect, verdict=verdict)); ptxt = 'p < 1e-300' if p == 0 else f'p = {p:.2e}'
    print(f'{name}: {ptxt} → {verdict} | {effect}')

# H1 – chi-square, late share by inbound status
d = clean.dropna(subset=['inbound_late'])
tab = pd.crosstab(d.inbound_late, d.on_time_15 == 0); print(tab)
chi2, p, dof, _ = stats.chi2_contingency(tab)
r = d.groupby('inbound_late').on_time_15.apply(lambda x: 1 - x.mean())
report('H1 inbound late vs on time (chi-square)', p, f'late share {r[1.0]:.1%} vs {r[0.0]:.1%} (+{(r[1.0]-r[0.0])*100:.1f} p.p.)')""")
code("""# H2 – Welch t-test, tight vs buffered turns (legs 2+)
d = clean.dropna(subset=['sched_turn_min'])
tight = d[d.sched_turn_min <= 40].dep_delay_min; buf = d[d.sched_turn_min >= 45].dep_delay_min
t, p = stats.ttest_ind(tight, buf, equal_var=False); u, p_mw = stats.mannwhitneyu(tight, buf)
diff = tight.mean() - buf.mean(); se = np.sqrt(tight.var()/len(tight) + buf.var()/len(buf))
report('H2 tight (≤40) vs buffered (≥45) turn (Welch t)', p,
       f'{tight.mean():.1f} vs {buf.mean():.1f} min, +{diff:.1f} min [95% CI {diff-1.96*se:.1f}…{diff+1.96*se:.1f}], n={len(tight)}/{len(buf)}, Mann–Whitney p={p_mw:.1e}')""")
code("""# H3 – Welch t-test, evening vs morning
m = clean[clean.dep_period == 'morning'].dep_delay_min; e = clean[clean.dep_period == 'evening'].dep_delay_min
t, p = stats.ttest_ind(e, m, equal_var=False); u, p_mw = stats.mannwhitneyu(e, m)
diff = e.mean() - m.mean(); se = np.sqrt(e.var()/len(e) + m.var()/len(m))
report('H3 evening vs morning (Welch t)', p,
       f'{e.mean():.1f} vs {m.mean():.1f} min, +{diff:.1f} min [95% CI {diff-1.96*se:.1f}…{diff+1.96*se:.1f}], n={len(e)}/{len(m)}, Mann–Whitney p={p_mw:.1e}')""")
code("""# H4 – chi-square, aircraft type
tab = pd.crosstab(clean.aircraft_type, clean.on_time_15 == 0); print(tab)
chi2, p, dof, _ = stats.chi2_contingency(tab)
r = clean.groupby('aircraft_type').on_time_15.apply(lambda x: 1 - x.mean())
report('H4 A320ceo vs A320neo (chi-square)', p, f'late share ceo {r["A320ceo"]:.1%} vs neo {r["A320neo"]:.1%}')""")
code("""res = pd.DataFrame(results); res.to_csv('test_results.csv', index=False); res""")

md("""## Part 3 · What-if: how much OTP is lost to the turnaround?
If knock-on delays were removed (flights whose delay cause is a late inbound aircraft departed on time), OTP would be:""")
code("""late = clean.on_time_15 == 0
react = clean.delay_cause.str.startswith('reactionary')
print(f'OTP now: {clean.on_time_15.mean():.1%}; reactionary share of late departures: {react[late].mean():.1%}')
print(f'OTP if reactionary delays were removed: {(clean.on_time_15.mean() + (late & react).mean()):.1%}')""")

md("""## Conclusion
* H1, H2, H3: see the table above — the turnaround step carries the delay from one flight to the next.
* H4 (another reason: aircraft type / technical) is also rejected (p ≈ 0.02), but the gap is small: 17.8 % vs 15.6 % late (+2.2 p.p.), against +67 p.p. for a late inbound aircraft. Older A320ceo tails also fly different routes and bases, so this gap may be partly a mix effect. It is reported as it came out and is a second-priority follow-up (check by tail and route), not the bottleneck.
* **Advice (Goldratt's 5 steps):** *Exploit* – protect the turn: turn buffer ≥45 min on the 2–3 legs after the first rotation and at the ALA hub after 15:00; *Subordinate* – board and load first the aircraft with a late inbound; *Elevate* – one standby A320 at ALA in the evening wave; then measure again with an A/B test (buffered vs normal days).
* **Limits:** the flight log is simulated (anchored to public OTP); effect sizes show the logic of the bottleneck, not FlyArystan's real numbers. See `data_note.pdf`.""")

nb = nbf.v4.new_notebook(); nb['cells'] = cells
nb['metadata']['kernelspec'] = {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}
nbf.write(nb, 'analysis.ipynb')
print('analysis.ipynb written')
