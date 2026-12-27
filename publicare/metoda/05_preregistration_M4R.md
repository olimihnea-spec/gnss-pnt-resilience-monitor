# Pre-registration: replication of the confirmatory test of the two-layer integrity method (M4R)

**Date of registration:** 27 December 2026. Deposited on **OSF Registries** (template "OSF Preregistration") at 11:05 local time (09:05 UTC; "Date registered" on OSF): https://osf.io/kwcdb. The six frozen code files and this document are archived in that registration. License CC BY 4.0. Registration DOI: [10.17605/OSF.IO/KWCDB](https://doi.org/10.17605/OSF.IO/KWCDB). Written before any replication data exist: the replication data are aircraft and ground-station data from **28 December 2026 to 31 March 2027**.
**Author:** Oliviu-Mihnea Gămulescu, "Constantin Brâncuși" University of Târgu Jiu, Romania.
**Original registration:** M4, OSF Registries, 23 December 2026, https://osf.io/ky67d, DOI [10.17605/OSF.IO/KY67D](https://doi.org/10.17605/OSF.IO/KY67D). This file is version-controlled in the platform's public GitHub repository.

## 1. Why a replication, and what is already known
The M4 confirmatory analysis ran automatically, once, on 27 December 2026 at 09:46 local time. Its stopping minimum (100 event bins, 10 event station-days, 3 stations) was reached after three data days (24–26 December 2026). The run used 13 event station-days from 6 stations. Its result file was written and published automatically on the platform repository. **At the time of this registration the authors have not opened or read the M4 result.** We plan to open it on 16 January 2027.

The minimum was reached quickly, so the M4 test rests on a short period. The replication tests the same hypotheses with the same frozen code, on new and disjoint data covering a longer period with varied traffic: the end-of-year holidays and the first quarter of 2027. It also uses a stopping rule that cannot depend on the data: a fixed date.

The hypotheses come from exploratory work (log entries F27–F33) and are the same as in M4. The exploratory values that generated them are listed in the M4 registration.

## 2. Hypotheses (unchanged from M4)
- **H1:** On real interference, the activation-based supervised detector (Geissler-type, our reimplementation) reports a model fault in **at least 30%** of cases.
- **H2:** ICAC reports a model fault on real interference in **at most 10%** of cases **and** detects **at least 50%** of output-corrupting weight faults.
- **H3:** The input monitor plus canary is correct on the four classes (neither / signal / model / both) in **at least 75%** of cases.

Every outcome will be reported, whatever it is.

## 3. Data and units (unchanged from M4)
Same sources, stations, ground mask, 10-minute bins, labels and fault model as in M4 (section 3 of the M4 registration):
- ADS-B positions from the adsb.lol daily archive within 300 km of the 32 EPN/IGS stations (script m05), kept locally and pseudonymised;
- RINEX observations from the stations;
- labels set by the ground mask (masca_sol) before any model sees the data.

**Disjoint from M4:** the replication uses only data days from **28 December 2026** onwards, the first day after the deposit. The M4 data days (24–26 December 2026) and 27 December 2026, the day of the deposit, are not used.

## 4. Sampling plan and stopping rule
- **Data:** data days from 28 December 2026 to 31 March 2027 inclusive, collected automatically every day.
- **Fixed stopping date:** the analysis runs once, automatically, at the first daily run after 31 March 2027 (planned 1 April 2027). It does not run earlier, whatever the counts.
- **Adequacy:** the result is labelled *adequately powered* if the counts reach at least 100 event bins, **30 event station-days** and **10 stations**; otherwise it is labelled *underpowered* and no confirmatory claim is made. The minima for stations and station-days are raised from 3 and 10 (M4) to 10 and 30 before any replication data exist, because the M4 minimum was reached after only three data days and a wider spread over stations makes the result less dependent on a few local conditions.
- **No peeking:** until then, only counts are computed and published (publicare/model/replicare/m4_confirmare_stare.json). The code refuses to run the analysis a second time.

## 5. Analysis plan (unchanged from M4)
The replication runs the frozen M4 script `md13_confirmare_m4.py`, byte-identical (same SHA-256), through a short wrapper `md14_replicare_m4.py`. The wrapper sets only four things:
- the data start (28 December 2026);
- a separate output folder;
- an unreachable event minimum, so that only the fixed date triggers the run;
- the adequacy label of section 4 (minimum 100 / 30 / 10), written to putere.json (the "underpowered" field written by md13 is not used, because it is always true under the unreachable minimum).

The rest is as in section 5 of the M4 registration:
- per-station normalisation;
- station-day split;
- the same fixed random seeds;
- 95% confidence intervals by bootstrap over station-days (2,000 resamples);
- the same verdict rule (*supported*, *not supported* or *inconclusive*).

## 6. Exploratory work during collection
The platform keeps running its daily exploratory analyses (aerial, ground and maritime anomalies, alarm lamps). None of them computes the H1–H3 quantities: the daily aerial report (md10) computes nothing on event bins (M4 amendment 6a). Exploratory findings in this period are reported as exploratory.

## 7. Deviations and reporting
- When the M4 result is opened (16 January 2027), the authors may find a code defect. A defect is a programming error, not an unwelcome result. In that case:
  - it is recorded on OSF as a dated amendment before 31 March 2027, before any replication outcome exists;
  - the replication runs both the corrected code and the frozen code, and both results are reported.
- No change will be made to the hypotheses, thresholds, data window or stopping date.
- Any other change is recorded as a dated deviation with its reason, and the pre-registered analysis is also reported.
- The M4 and M4R results are reported side by side, in the manuscript and on the platform, whether supported, not supported or inconclusive.

## 8. Frozen code (SHA-256)

| SHA-256 | File |
|---|---|
| af6eb230fb148fba7eb80bf12f660c77a355ce19c3ae17c30aa3b90c14f35c4d | `studiu_model/md13_confirmare_m4.py` |
| 12770ac79ac424dd9df4598686ce1d8c87be717d1802cffb17d29a940facabd4 | `studiu_model/md14_replicare_m4.py` |
| 8c050954838e1d76baa2e0efce0f67912163afe6de31546610b40f1b5ac752b1 | `studiu_model/md10_invatare_zilnica.py` |
| b3587a67e3004fa3dbe948d51c47a72abe7b51462b36fb974de57e0db1191c30 | `studiu_model/md01_caracteristici.py` |
| a5e5882a00e4a16f564bb04d9eb6d2d4ef68742ede2e2da9c5736e869e2b2baf | `studiu_teren/scripturi/masca_sol.py` |
| 2560e1fd5a5ee15bf8d28969fde2f61547ae0be4164c024d1b2db814e936732c | `studiu_teren/scripturi/m05_puncte_statii.py` |
