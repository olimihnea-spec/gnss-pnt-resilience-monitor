# GNSS Interference & PNT Resilience Monitor

Research prototype: daily monitoring of possible GNSS radio-frequency interference affecting civil aviation, computed from crowdsourced ADS-B data, with the **PNT Recovery and Integrity Index (PRII)** and an LLM-drafted daily report.

**Live app:** https://gnss-pnt-resilience-monitor-cjeaiv4mbmpn3g7synxker.streamlit.app

**Not for operational use.** Events are *possible* GNSS interference inferred from ADS-B quality indicators (NACp/NIC); they are not confirmed jamming or spoofing, and no cause is attributed.

## Method (summary)
- Data: daily trace archive of [adsb.lol](https://adsb.lol) (ODbL 1.0).
- Cells: H3 hexagons (resolution 4) × altitude band (< 10,000 ft; 10,000–25,000 ft; > 25,000 ft), per UTC day.
- PRII = (I · T · R)^(1/3): I = share of flight time with good navigation accuracy (NACp ≥ 8); T = share of position steps without physically implausible jumps; R = exp(−median time-to-recover / 300 s). Computed for cells with ≥ 10 aircraft.
- An episode is *corroborated* when ≥ 2 other aircraft show overlapping degradation in the same or adjacent hexagon within ±10 min.
- Independent reference: [GPSJAM](https://gpsjam.org) (used for comparison only; its data are not redistributed).
- Daily report drafted by an LLM from the computed figures only; every number in the report is checked automatically against the computed facts.

## Structure
`ruleaza_zilnic.py` (daily pipeline) · `scripturi/` (steps s01–s07) · `app/app.py` (Streamlit app) · `publicare/` (daily public export and reports).

## Licences
Code: MIT. Derived data in `publicare/`: ODbL 1.0, derived from adsb.lol data (© adsb.lol contributors, ODbL 1.0).
Country boundaries: Natural Earth (public domain).

## Affiliation
"Constantin Brâncuși" University of Târgu Jiu, Romania.
