# Current method: signal layer (as of 23 December 2026)

This page describes what the platform does now and what it has found. All results are working assessments, not conclusions.

## Pipeline (runs daily)

1. **Air indicator (PRII).** The share of aircraft with NACp < 8 per cell and per day, from adsb.lol archives. Only cells with at least 10 aircraft are published.
2. **Ground control, independent of aircraft.** 32 EPN and IGS stations, RINEX observations at 30 s. Two indicators:
   - a **C/N0 drop**, compared with the same sidereal time in a reference week (leave-one-out);
   - **loss of GPS L1 tracking**: fewer than 4 satellites tracked on L1 C/A while at least 4 GPS satellites are still tracked on other signals. This indicator was added after Haifa, where the C/N0 method saw only 65 minutes of an event that lasted about 9 hours.
3. **Frequency signature.** A drop on L1/E1 only, with L2C and L5 normal, points to interference in the L1 band. A drop on all frequencies is ambiguous: local obstruction, weather or equipment.
4. **Air–ground minute test.** Compares the ground-flagged window with the rest of the day, within 0–300 km of the station. The p-value comes from 2,000 circular shifts of the ground mask. Control days use the same UTC hours.
5. **Additional checks, added after Haifa:**
   - position gaps (consecutive reports 120–1,800 s apart);
   - traffic synchrony (aircraft with positions per minute, compared with ground L1 satellite count);
   - spatial distribution of degraded aircraft by direction. This is not a source location.

## Main lesson so far

In deep events, the most affected aircraft **stop reporting positions**. Indicators built on the NACp of aircraft that still report (PRII, GPSJam) therefore see few aircraft and understate the event. Any simulation must include aircraft dropout, not only lower NACp.

## Reference events

| Event | Ground | Air, 0–300 km | Status |
|---|---|---|---|
| Haifa, 10 Dec | ~9 h without GPS L1; L5 and Galileo normal | 30.1% vs 3.0% degraded; p < 0.0005; 327 aircraft | Single event; mask extended post hoc |
| Constanța, 20 Dec | L1/E1-only drop, 163 epochs (reference max 5) | Excess mainly to S, SW, W | Moderate |
| Quiet-area controls (ALIC, YELL, HRAO) | No drops | — | Negative control |

See research log entries F23–F25.
