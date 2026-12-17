"""Builds memo.pdf and data_note.pdf from the results in data_clean.csv / test_results.csv."""
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

AUTHOR = "Nuray Kumisbek"
ss = getSampleStyleSheet()
H = ParagraphStyle("H", parent=ss["Title"], fontSize=15, leading=18, spaceAfter=2, alignment=0)
sub = ParagraphStyle("sub", parent=ss["Normal"], fontSize=8.5, textColor=colors.grey, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=ss["Heading3"], fontSize=10, leading=12, spaceBefore=5, spaceAfter=2)
p = ParagraphStyle("p", parent=ss["Normal"], fontSize=8.6, leading=11)
small = ParagraphStyle("small", parent=p, fontSize=7.4, leading=9.2)
cell = ParagraphStyle("cell", parent=p, fontSize=7.6, leading=9.4)

c = pd.read_csv("data_clean.csv")
otp = c.on_time_15.mean()
d = c.dropna(subset=["inbound_late"])
late_in = 1 - d[d.inbound_late == 1].on_time_15.mean(); late_ok = 1 - d[d.inbound_late == 0].on_time_15.mean()
react = (c.on_time_15 == 0) & c.delay_cause.str.startswith("reactionary")
react_share = react.sum() / (c.on_time_15 == 0).sum()

SRC = [
    ("Bizmedia.kz, 10 Sep 2026 – FlyArystan OTP 84% in Jun–Aug 2026 vs 73% a year earlier",
     "https://bizmedia.kz/2026-09-10-kazahstanu-est-chem-gorditsya-flyarystan-prevzoshel-srednij-pokazatel-punktualnosti-evropejskih-aviakompanij/"),
    ("BES.media – OTP 81% Jan–Aug 2026 vs 76%; OTP = departure ≤15 min after schedule",
     "https://bes.media/news/flyarystan-prevzoshel-v-punktualnosti-evropeyskie-aviakompanii/"),
    ("Kapital.kz – FlyArystan fined 3.6 mln tenge (1,000 MCI) after a delay",
     "https://kapital.kz/gosudarstvo/128470/flyarystan-vyplatit-shtraf-v-razmere-3-6-mln-tenge.html"),
    ("Kazpravda – fine for not giving hotel/transfer to passengers during a delay",
     "https://kazpravda.kz/n/flyarystan-privlechena-k-otvetstvennosti-za-nerazmeshchenie-passazhirov-v-gostinitse-pri-zaderzhke-reysa/"),
    ("Air Astana Group FY2025 results – fleet 62 aircraft, mostly A320 family; route growth",
     "https://ir.airastana.com/media/8de80cf11108b40/air-astana-fy2025-results_eng_1103.pdf"),
    ("FlightGlobal – FlyArystan fleet 23 aircraft at end-2024",
     "https://www.flightglobal.com/airlines/air-astana-progresses-with-fleet-simplification-and-aims-for-84-aircraft-this-decade/162217.article"),
    ("Forbes.kz – why flight delays are becoming the new normal (knock-on delays)",
     "https://forbes.kz/articles/pochemu-zaderzhki-reysov-stanovyatsya-novoy-realnostyu-mirovoy-aviatsii-08f456"),
]

def tbl(data, widths, head=True):
    t = Table(data, colWidths=widths)
    st = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
          ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f2efe6")))
    t.setStyle(TableStyle(st)); return t

doc_args = dict(pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=10 * mm)

# =================================================================== MEMO
r = pd.read_csv("test_results.csv")
def eff(i): return r.effect[i].split(", n=")[0]
memo = [Paragraph("FlyArystan: late aircraft turnarounds drive departure delays", H),
        Paragraph(f"Memo · {AUTHOR} · Data Analytics Project 2, Task 2 · December 2026 · "
                  "repo: data_raw.csv → analysis.ipynb → data_clean.csv", sub)]
rows = [
    ["Problem", f"Passengers wait and the airline pays: FlyArystan was fined 3.6 mln tenge after a delay (Kapital.kz, Kazpravda). "
                "OTP was 73 % in summer 2025 and 84 % in Jun–Aug 2026 (Bizmedia): even now about 1 flight in 6 leaves >15 min late."],
    ["Bottleneck", "The turnaround between two flights of the same A320. A low-cost plane flies 4–6 legs a day with 35–45 min turns, "
                   "so a late arrival has no buffer and the delay is carried to every next flight of the day."],
    ["H1", "Departures are late more often when the inbound aircraft arrived late; tight turns and later legs of the day carry more delay."],
    ["H0 (tested)", "1) Late-departure share is the same for late and on-time inbound aircraft (chi-square). "
                    "2) Mean delay is the same for turns ≤40 min and ≥45 min (Welch t). "
                    "3) Mean delay is the same in the morning and in the evening (Welch t). "
                    "4) Other reason: late share is the same for A320ceo and A320neo (chi-square)."],
    ["Result", f"<b>H0 rejected</b> for 1–3 (7,350 flights, Jun–Aug 2026, simulated). 1) late inbound: {late_in:.0%} of departures late vs "
               f"{late_ok:.0%} (p &lt; 0.001). 2) tight turns: {eff(1)} (p &lt; 0.001). 3) evening: {eff(2)} (p &lt; 0.001). "
               f"4) H0 also rejected but small: ceo 17.8 % vs neo 15.6 % late (p = 0.02), likely route mix. "
               f"Knock-on delays are {react_share:.0%} of all late departures."],
    ["Advice", "<b>Exploit:</b> plan ≥45 min turns after the 2nd leg and for ALA evening waves (no new planes needed). "
               "<b>Subordinate:</b> ground crews serve aircraft with a late inbound first. <b>Elevate:</b> one standby A320 in Almaty for the evening wave. "
               f"Removing knock-on delay would lift OTP from {otp:.0%} to ~93 %. <b>Next:</b> A/B test buffered vs normal schedule days, H0: same OTP."],
]
memo.append(tbl([[Paragraph(f"<b>{a}</b>", p), Paragraph(b, p)] for a, b in rows], [27 * mm, 153 * mm], head=False))
memo.append(Spacer(1, 5))
memo.append(Image("fig_bottleneck.png", width=180 * mm, height=180 * mm * 3.6 / 11))
memo.append(Paragraph("Process map (one aircraft, one day): check-in → boarding → <b>leg 1</b> → arrival → <b>[turnaround 35–45 min: "
                      "deboard, clean, fuel, cater, board]</b> → leg 2 → … → leg 6. Delay piles up at the turnaround box.", p))
memo.append(Paragraph("Possible reasons the turnaround gets stuck: (1) late inbound aircraft + no buffer — tested first, supported; "
                      "(2) airport / ATC congestion; (3) technical / aircraft type — weak effect; (4) ground handling speed.", p))
memo.append(Spacer(1, 3))
memo.append(Paragraph("<b>Limits:</b> the flight log is simulated and calibrated to the public 84 % OTP, so the sizes of effects show the mechanism, "
                      "not FlyArystan's real figures; the direction should be confirmed on the airline's real flight log. Sources: see data_note.pdf.", small))
SimpleDocTemplate("memo.pdf", **doc_args).build(memo)

# =================================================================== DATA NOTE
note = [Paragraph("Data note: FlyArystan summer 2026 flight log (simulated, anchored to public figures)", H),
        Paragraph(f"{AUTHOR} · files: data_raw.csv (7,580 rows × 16 cols) → analysis.ipynb → data_clean.csv (7,350 rows × 24 cols) · "
                  "generator: simulate_data.py, random seed 42 · sources accessed 17 Dec 2026", sub),
        Paragraph("1. Where the data comes from", h2),
        Paragraph("FlyArystan does not publish a flight-by-flight log, so the log is <b>simulated</b> on a real base. Real numbers taken: "
                  "OTP 84 % (Jun–Aug 2026) and its definition (departure ≤15 min late); ~23 A320-family aircraft (16 in the sample); "
                  "real domestic routes from Almaty (ALA) and Astana (NQZ) with approximate block times; 180/188 seats; load factor ~88 %. "
                  "Generated: 2–3 round trips per aircraft per day from 06:00–07:30; scheduled turns 35–75 min (most 35–45); "
                  "own (primary) delays with a probability rising with the hour and higher at ALA, size ~Gamma(1.6, 18) min, causes ATC / weather / "
                  "ground handling / technical / passengers; 8 % of days bad weather at ALA or NQZ; knock-on delay = inbound arrival delay minus the turn buffer "
                  "(minimum physical turn 32 min + Gamma noise). The result was checked against the anchor: 83.7 % on time vs 84 % public. "
                  "Then the raw file was made dirty on purpose like a real export (see 3).", p),
        Paragraph("Public sources (proof the problem is real and numbers for the base):", p)]
for t_, u in SRC:
    note.append(Paragraph(f"• {t_}: <font color='#1a5fb4'>{u}</font>", small))
note += [
    Paragraph("2. What is in it", h2),
    Paragraph("One row = one scheduled departure of one aircraft, 1 Jun – 31 Aug 2026, 12 airports, 16 aircraft. "
              "Numeric: delays, turn, block time, seats, passengers. Categorical: airports, aircraft type, period, cause. "
              "Date/time: flight_date, sched_dep_dt. Target for H0: <b>on_time_15</b> (chi-square) and <b>dep_delay_min</b> (t-test). "
              "Full data dictionary on page 2. No personal data: no passenger names, phones, IIN; aircraft are coded AC01–AC16.", p),
    Paragraph("3. How raw became clean (all steps in analysis.ipynb)", h2),
    Paragraph("112 duplicate rows removed (same flight exported twice); missing codes '', N/A, -, 'net dannykh' (Russian 'no data') → NaN; 4 date formats → ISO date; "
              "airport names in Russian/English/lower case → IATA; aircraft type spellings unified, 74 missing types filled from the same tail; "
              "delays in 'min', 'min' in Russian, H:MM and hours → minutes; 29 impossible delays (9999, −400, −999) → NaN; 44 passenger counts above seats → NaN; "
              "long but possible delays (up to ~3 h) kept because they are real passenger pain; 118 rows without departure delay (the target) dropped; "
              "missing cause → 'none' if on time, else 'unknown'; inbound delay built from the previous leg of the same aircraft.", p),
    Paragraph("4. What is missing — bias check", h2),
    Paragraph("Only summer (Jun–Aug), the peak season with the airline's best OTP: winter fog and snow delays at Astana are missing, so the share of "
              "own (weather) delays is likely understated and the knock-on share may look bigger than in winter. Only domestic routes: international "
              "flights with longer turns and slot rules are missing. Cancelled flights are not in the log (a cancelled flight has no delay), which hides the worst days. "
              "The cause label is assigned by the model, not by a dispatcher. Most important: because the data are simulated, the knock-on mechanism is "
              "built in from aviation logic; the tests show the method and the expected size, and must be re-run on the real log before any money is spent.", p),
    Paragraph("5. What it must not be used for", h2),
    Paragraph("Not for statements about FlyArystan's real delay figures, single flights or single aircraft; not for blaming crews, airports or ground handlers; "
              "not for passenger compensation claims; not as a source of real flight numbers (KC7xxx numbers are placeholders).", p),
    PageBreak(),
    Paragraph("Data dictionary — data_clean.csv", H),
    Paragraph("Missing-value code in data_clean.csv: empty cell (NaN). In data_raw.csv missing appeared as '', N/A, - or 'net dannykh' (Russian 'no data').", sub),
]
DICT = [
    ("flight_id", "Row ID after cleaning", "text", "–", "F00001–F07350", "never missing"),
    ("flight_date", "Date of the flight (local)", "date", "YYYY-MM-DD", "2026-06-01 … 2026-08-31", "never missing"),
    ("month", "Month of the flight", "category", "YYYY-MM", "2026-06, 07, 08", "never missing"),
    ("flight_no", "Flight number (placeholder)", "text", "–", "KC7000–KC7899", "never missing"),
    ("aircraft_id", "Anonymous aircraft code", "category", "–", "AC01–AC16", "never missing"),
    ("aircraft_type", "Aircraft model", "category", "–", "A320neo, A320ceo", "never missing (filled by tail)"),
    ("seats", "Seats on the aircraft", "integer", "seats", "180, 188", "never missing"),
    ("origin", "Departure airport", "category", "IATA code", "ALA, NQZ, CIT, KGF, UKK, AKX, GUW, SCO, URA, PLX, KZO, PWQ", "never missing"),
    ("destination", "Arrival airport", "category", "IATA code", "same list", "never missing"),
    ("sched_dep_dt", "Scheduled departure", "datetime", "local time", "06:00–01:59 next day", "never missing"),
    ("dep_hour", "Hour of scheduled departure", "integer", "hour", "0–23 (0–1 = after midnight)", "never missing"),
    ("dep_period", "Part of day", "category", "–", "morning 05–12, afternoon 12–18, evening 18–05", "never missing"),
    ("leg_of_day", "Order of the flight in the aircraft's day", "integer", "leg", "1–6", "never missing"),
    ("sched_turn_min", "Planned ground time before this flight", "number", "minutes", "35–75", "NaN = leg 1 (no previous flight)"),
    ("tight_turn", "1 if planned turn ≤40 min", "binary", "0/1", "0, 1", "NaN = leg 1"),
    ("block_time_min", "Planned flight time", "integer", "minutes", "70–190", "never missing"),
    ("inbound_arr_delay_min", "Arrival delay of the same aircraft's previous flight", "number", "minutes", "−30 … 1440", "NaN = leg 1 or previous arrival unknown"),
    ("inbound_late", "1 if inbound arrived >15 min late", "binary", "0/1", "0, 1", "NaN = as above"),
    ("dep_delay_min", "Departure delay vs schedule (target)", "number", "minutes", "−30 … 1440", "never missing (rows dropped)"),
    ("arr_delay_min", "Arrival delay vs schedule", "number", "minutes", "−30 … 1440", "NaN = not recorded"),
    ("on_time_15", "1 if departed ≤15 min late (OTP, target for H0)", "binary", "0/1", "0, 1", "never missing"),
    ("pax_booked", "Passengers booked", "number", "people", "0 … seats", "NaN = missing or impossible"),
    ("load_factor", "pax_booked / seats", "number", "share", "0–1", "NaN if pax_booked NaN"),
    ("delay_cause", "Main cause if >15 min late", "category", "–", "none, reactionary, ATC, weather, ground handling, technical, passengers, unknown", "never missing"),
]
data = [[Paragraph(f"<b>{h}</b>", cell) for h in ["Column", "Meaning", "Type", "Unit", "Allowed range / values", "Missing"]]]
data += [[Paragraph(str(x), cell) for x in row] for row in DICT]
note.append(tbl(data, [33 * mm, 45 * mm, 15 * mm, 17 * mm, 42 * mm, 28 * mm]))
SimpleDocTemplate("data_note.pdf", **doc_args).build(note)
print("memo.pdf and data_note.pdf written")
