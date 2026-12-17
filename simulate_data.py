"""
simulate_data.py — builds data_raw.csv for Project 2 (FlyArystan, aircraft turnaround bottleneck).

The flight log is SIMULATED, anchored to public numbers (see data_note.pdf):
  * FlyArystan on-time performance (OTP, departure <= 15 min late) Jun–Aug 2026 = 84 %
    (Bizmedia / BES.media, Sep 2026) -> the simulation is calibrated to give ~84 % on-time departures.
  * Low-cost model: tight scheduled turnarounds (35–45 min on A320), several legs per aircraft per day.
  * Fleet: A320ceo / A320neo, 180–188 seats; fleet ~23 aircraft at end-2024 (FlightGlobal).
  * Real domestic routes from the Almaty (ALA) and Astana (NQZ) bases with approximate block times.
  * High load factor (~88 %), in line with Air Astana Group results.

After generating a clean log, the script makes it "dirty" on purpose (mixed formats, RU/EN names,
missing values, duplicates, impossible numbers) to mimic a real operational export.
Run:  python simulate_data.py   ->  data_raw.csv   (random seed 42, same file every time)
"""
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- real anchors
DATES = pd.date_range("2026-06-01", "2026-08-31", freq="D")          # summer 2026, 92 days
ROUTES = {  # base -> list of (destination, scheduled block time in minutes)
    "ALA": [("NQZ", 110), ("CIT", 80), ("KGF", 100), ("UKK", 85), ("AKX", 160),
            ("GUW", 180), ("SCO", 185), ("URA", 190), ("PLX", 95), ("KZO", 110)],
    "NQZ": [("CIT", 120), ("AKX", 120), ("GUW", 150), ("SCO", 170), ("UKK", 90),
            ("KZO", 120), ("PWQ", 70)],
}
FLEET = [(f"AC{i:02d}", "ALA" if i <= 10 else "NQZ",
          "A320neo" if i % 3 else "A320ceo") for i in range(1, 17)]       # 16 aircraft in the sample
SEATS = {"A320neo": 188, "A320ceo": 180}
TURN_CHOICES = np.array([35, 40, 45, 50, 60, 75])                        # scheduled turnaround, min
TURN_P = np.array([0.24, 0.26, 0.20, 0.12, 0.10, 0.08])
MIN_TURN = 32                                                            # physical minimum on A320
CAUSES = ["ATC/airport congestion", "weather", "ground handling", "technical", "passengers/boarding"]
CAUSE_P = [0.30, 0.12, 0.28, 0.15, 0.15]

rows = []
flight_counter = 7000
for day in DATES:
    bad_weather_airport = rng.choice(["ALA", "NQZ", "none"], p=[0.04, 0.04, 0.92])
    for ac, base, actype in FLEET:
        n_round_trips = rng.choice([2, 3], p=[0.45, 0.55])
        t = pd.Timestamp(day) + pd.Timedelta(minutes=int(rng.choice([360, 380, 400, 420, 450])))
        prev_arr_delay = None
        leg = 0
        dests = rng.choice(len(ROUTES[base]), size=n_round_trips, replace=False)
        for d in dests:
            dest, block = ROUTES[base][d]
            for orig, dst in [(base, dest), (dest, base)]:
                leg += 1
                sched_turn = None
                if leg > 1:
                    sched_turn = int(rng.choice(TURN_CHOICES, p=TURN_P))
                    t = t + pd.Timedelta(minutes=sched_turn)
                hour = t.hour
                # primary (own) delay: more likely later in the day, at the busy ALA hub, in bad weather
                p_primary = 0.07 + 0.004 * max(0, hour - 8) + (0.03 if orig == "ALA" else 0)
                if orig == bad_weather_airport:
                    p_primary += 0.35
                primary, cause = 0.0, "none"
                if rng.random() < p_primary:
                    cause = rng.choice(CAUSES, p=CAUSE_P)
                    if orig == bad_weather_airport and rng.random() < 0.6:
                        cause = "weather"
                    primary = float(rng.gamma(1.6, 18))
                # reactionary (knock-on) delay from the inbound aircraft
                propagated = 0.0
                if leg > 1:
                    actual_turn_need = MIN_TURN + rng.gamma(2.0, 2.5)
                    slack = sched_turn - actual_turn_need
                    propagated = max(0.0, prev_arr_delay - slack)
                noise = rng.normal(1.0, 3.0)
                dep_delay = max(-8.0, propagated + primary + noise)
                if dep_delay > 15:
                    cause = "reactionary (late inbound aircraft)" if propagated >= primary else cause
                arr_delay = dep_delay + rng.normal(-3.0, 6.0)
                seats = SEATS[actype]
                pax = int(min(seats, round(seats * rng.beta(14, 2))))
                flight_counter += 1
                rows.append(dict(
                    flight_date=day.date(), flight_no=f"KC{7000 + (flight_counter % 900)}",
                    aircraft_id=ac, aircraft_type=actype, seats=seats, origin=orig, destination=dst,
                    sched_dep_local=t.strftime("%H:%M"), sched_turn_min=sched_turn, leg_of_day=leg,
                    block_time_min=block, dep_delay_min=round(dep_delay), arr_delay_min=round(arr_delay),
                    pax_booked=pax, delay_cause=cause if dep_delay > 15 else "none"))
                prev_arr_delay = arr_delay
                t = t + pd.Timedelta(minutes=block)

clean = pd.DataFrame(rows)
print("simulated flights:", len(clean), "| on-time share (dep<=15):",
      round((clean.dep_delay_min <= 15).mean(), 3))

# ---------------------------------------------------------------- make it dirty on purpose
raw = clean.copy().astype(object)
n = len(raw)
def pick(frac):
    return rng.choice(n, size=int(n * frac), replace=False)

# 1) mixed date formats
fmts = ["%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y", "%d %B %Y"]
raw["flight_date"] = [pd.Timestamp(d).strftime(fmts[rng.choice(4, p=[0.55, 0.25, 0.1, 0.1])])
                      for d in raw["flight_date"]]
# 2) airport names: IATA / English / Russian, random case and spaces
NAMES = {"ALA": ["Almaty", "Алматы", "almaty "], "NQZ": ["Astana", "Астана", "NUR-SULTAN"],
         "CIT": ["Shymkent", "Шымкент"], "KGF": ["Karaganda", "Караганда"], "UKK": ["Oskemen", "Усть-Каменогорск"],
         "AKX": ["Aktobe", "Актобе"], "GUW": ["Atyrau", "Атырау"], "SCO": ["Aktau", "Актау"],
         "URA": ["Uralsk", "Уральск"], "PLX": ["Semey", "Семей"], "KZO": ["Kyzylorda", "Кызылорда"],
         "PWQ": ["Pavlodar", "Павлодар"]}
for col in ["origin", "destination"]:
    for i in pick(0.25):
        raw.at[i, col] = rng.choice(NAMES[clean.at[i, col]])
    for i in pick(0.05):
        raw.at[i, col] = str(raw.at[i, col]).lower()
# 3) aircraft type spelling
for i in pick(0.15):
    raw.at[i, "aircraft_type"] = rng.choice(["A320 NEO", "a320n", "A-320neo"]) if clean.at[i, "aircraft_type"] == "A320neo" \
        else rng.choice(["A320", "a320 ceo", "A-320"])
# 4) delays in mixed units / formats
for col in ["dep_delay_min", "arr_delay_min"]:
    for i in pick(0.04):
        v = clean.at[i, col]
        raw.at[i, col] = f"{v} мин" if rng.random() < 0.5 else f"{v} min"
    for i in pick(0.02):
        v = clean.at[i, col]
        if v >= 0:
            raw.at[i, col] = f"{v // 60}:{v % 60:02d}"            # H:MM
    for i in pick(0.015):
        v = clean.at[i, col]
        raw.at[i, col] = f"{v / 60:.2f} h"                         # hours
# 5) missing values with different codes
for col, frac in [("dep_delay_min", 0.012), ("arr_delay_min", 0.02), ("pax_booked", 0.03),
                  ("aircraft_type", 0.01), ("delay_cause", 0.03)]:
    for i in pick(frac):
        raw.at[i, col] = rng.choice(["", "N/A", "-", "нет данных"])
# 6) impossible numbers
for i in pick(0.004):
    raw.at[i, "dep_delay_min"] = rng.choice([9999, -400, -999])
for i in pick(0.006):
    raw.at[i, "pax_booked"] = int(clean.at[i, "pax_booked"]) * 10 + rng.integers(0, 9)   # extra digit typo
# 7) sched time with a dot instead of colon
for i in pick(0.03):
    raw.at[i, "sched_dep_local"] = str(raw.at[i, "sched_dep_local"]).replace(":", ".")
# 8) exact duplicate rows (double export)
dups = raw.iloc[pick(0.015)]
raw = pd.concat([raw, dups], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
raw.insert(0, "record_id", [f"R{100000 + i}" for i in range(len(raw))])   # export row id (differs for dups)

raw.to_csv("data_raw.csv", index=False)
print("data_raw.csv rows:", len(raw), "cols:", raw.shape[1])
