# Aplicatia web: GNSS Interference & PNT Resilience Monitor (citeste doar folderul publicare/)
# Trei straturi separate, alese din bara laterala: ADS-B PRII v1 (referinta), ADS-B PRII v2 (experimental), AIS maritim (pilot).
# Apelat de: manual sau sarcina Windows (vezi docs/HARTA_SCRIPTURI.md)
import os, glob, json, pandas as pd, streamlit as st, pydeck as pdk

PUB = os.environ.get("PUBLICARE", os.path.join(os.path.dirname(__file__), "..", "publicare"))
st.set_page_config(page_title="GNSS Interference & PNT Resilience Monitor", layout="wide")


def idx(sub):
    p = os.path.join(PUB, sub, "index_zile.json")
    return json.load(open(p)) if os.path.exists(p) else []  # citit la fiecare afisare


@st.cache_data(ttl=3600)
def _par(p, mt):
    return pd.read_parquet(p)


@st.cache_data(ttl=3600)
def _js(p, mt):
    return json.load(open(p, encoding="utf-8"))


def par(p):
    return _par(p, os.path.getmtime(p))  # cache reinnoit cand fisierul se schimba


def js(p):
    return _js(p, os.path.getmtime(p))


def zi_prii(sub, z):
    b = os.path.join(PUB, sub, "zile")
    return par(os.path.join(b, f"{z}.parquet")), js(os.path.join(b, f"{z}_sumar.json"))


def harta(m, tip, lat=45, lon=20, zoom=2.5):
    st.pydeck_chart(
        pdk.Deck(
            layers=[
                pdk.Layer(
                    "H3HexagonLayer", m, get_hexagon="hex", get_fill_color="[r,g,40,170]", pickable=True, extruded=False
                )
            ],
            initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom),
            tooltip={"text": tip},
            map_style=None,
        )
    )


STRAT = [
    "ADS-B · PRII v1 (reference)",
    "ADS-B · PRII v2 (experimental)",
    "AIS · maritime pilot (Denmark)",
    "Satellite vessel detections · GFW (by continent)",
    "Research log · findings over time",
    "Ground stations · EPN and IGS pilot (T1)",
]
st.title("GNSS Interference & PNT Resilience Monitor")
st.markdown(
    '*Research study conducted at the "Constantin Brâncuși" University of Târgu Jiu, Romania. Non-commercial academic research; not an official position of the University or of any other institution.*'
)
DOM = {
    "✈️ Aerial": [STRAT[0], STRAT[1]],
    "🚢 Maritime": [STRAT[2], STRAT[3]],
    "🌍 Terrestrial": [STRAT[5]],
    "📒 Methods and research log": [STRAT[4]],
}
DKEY = {"✈️ Aerial": "aerial", "🚢 Maritime": "maritime", "🌍 Terrestrial": "terrestrial"}
MODEL = {
    "aerial": "Autoencoder on 10-minute ADS-B features, input monitor and input-conditioned activation check; retrained daily on clean bins only (from 24 Dec 2026).",
    "maritime": "Isolation forest on AIS cell-hour aggregates (at least 3 vessels), retrained daily on all earlier days and tested on the latest day; threshold at 1% false alarms. Few days so far: exploratory.",
    "terrestrial": "Sidereal C/N0 baseline per station and satellite, plus an isolation forest on station-day indicators retrained daily; known event days never enter training. Threshold at 1% false alarms.",
}
COL = {
    "gray": ("#8a8f98", "no recent data / baseline building"),
    "green": ("#2e9d57", "normal"),
    "yellow": ("#e0a800", "one indicator unusual"),
    "red": ("#d62d20", "two independent sources agree"),
}
pa = os.path.join(PUB, "alarme.json")
ALR = js(pa) if os.path.exists(pa) else None
if ALR:
    st.markdown(
        """<style>.lamp{display:inline-block;width:16px;height:16px;border-radius:50%;margin-right:6px;vertical-align:middle}
.lamp.red{animation:blink 1s steps(2,start) infinite;box-shadow:0 0 10px #d62d20}
@keyframes blink{to{visibility:hidden}} @media (prefers-reduced-motion:reduce){.lamp.red{animation:none}}</style>""",
        unsafe_allow_html=True,
    )
    cs = st.columns(3)
    for c, (lab, k) in zip(cs, DKEY.items()):
        d = ALR["domains"][k]
        col, txt = COL[d["level"]]
        c.markdown(
            f"<span class='lamp {d['level']}' style='background:{col}' role='img' aria-label='{d['level']}'></span>**{lab}** · {d['level'].upper()} ({txt})",
            unsafe_allow_html=True,
        )
        c.caption(f"{d['reason']} Data day: {d['data_day'] or 'n/a'}.")
    st.caption(f"Alarm status computed {ALR['generated']}. {ALR['note']}")
ps = os.path.join(PUB, "sanatate.json")
if os.path.exists(ps):
    SN = js(ps)
    bad = [c["name"] for c in SN["checks"] if not c["ok"]]
    with st.expander(
        f"⚙️ System · {SN['level'].upper()} · daily self-check {SN['generated']}"
        + (f" · problems: {', '.join(bad)}" if bad else " · all automatic runs worked")
    ):
        st.caption(SN["note"])
        st.dataframe(pd.DataFrame(SN["checks"]), hide_index=True)
with st.sidebar:
    dom = st.radio(
        "Domain",
        list(DOM),
        help="Each domain is a tree of data layers. Layers are computed and shown separately; they are not merged.",
    )
    strat = st.radio("Branch", DOM[dom]) if len(DOM[dom]) > 1 else DOM[dom][0]
    if dom in DKEY:
        st.caption(f"**Training model ({DKEY[dom]}).** {MODEL[DKEY[dom]]}")
    if dom in DKEY:
        pm = os.path.join(
            PUB,
            "model",
            {
                "aerial": "invatare_zilnica_ultima.json",
                "maritime": "maritim_ultima.json",
                "terrestrial": "terestru_ultima.json",
            }[DKEY[dom]],
        )
        if os.path.exists(pm):
            with st.expander("Training model · latest run"):
                st.json(js(pm))
        pv = os.path.join(PUB, "teren", "candidati_verificati.csv")
        if DKEY[dom] == "terrestrial" and os.path.exists(pv):
            with st.expander("Model candidates checked by hand"):
                st.dataframe(pd.read_csv(pv), hide_index=True)
LEGAL = """**Institutional framework.** This platform is a research study carried out at the "Constantin Brâncuși" University of Târgu Jiu, Romania. It is non-commercial academic research. Results and interpretations belong to the author and are not an official position of the University or of any other institution.

**No endorsement.** The platform is not affiliated with or endorsed by adsb.lol, GPSJAM, the Danish Maritime Authority, EASA, EUROCONTROL or ICAO; their names are used only to cite data and sources.

**No attribution, no operational use.** Results show *possible* GNSS interference inferred from broadcast quality indicators. The platform does not locate or identify interference sources and does not attribute them to any state, organisation or person. It must not be used for navigation, flight or voyage planning, or security decisions.

**Personal data (GDPR – Regulation (EU) 2016/679).** Published files contain no aircraft identifiers (ICAO 24-bit address, call sign, registration) and no vessel identifiers (MMSI, name, call sign, IMO number). Only aggregated indicators per H3 cell are published: ADS-B cells with at least 10 aircraft and AIS cell-hours with at least 3 vessels. Raw ADS-B archives are deleted after daily processing. AIS position data are kept locally only for the duration of the study, with pseudonymised vessel identifiers, and are not shared. Processing follows the principles of data minimisation (Art. 5(1)(c)) and the safeguards for scientific research (Art. 89).

**Visitors.** The app has no forms, user accounts, analytics or cookies of its own and does not collect visitor data. It is hosted on Streamlit Community Cloud and GitHub, which apply their own privacy policies.

**Corrections.** Requests for correction or removal can be sent to the author through the "Constantin Brâncuși" University of Târgu Jiu."""


def autor():
    with st.sidebar:
        st.divider()
        st.markdown(
            '**Author**  \nOliviu Mihnea Gămulescu, PhD  \nAdjunct Professor, "Constantin Brâncuși" University of Târgu Jiu, Romania  \n'
            "ORCID [0009-0002-3019-3790](https://orcid.org/0009-0002-3019-3790) · Web of Science ResearcherID RRY-8528-2026"
        )
        with st.expander("Related publications"):
            st.markdown(
                "- Șchiopu, E.-C., Gămulescu, O.-M., Grofu, F., Popa, R.-G., Pecingină, I.-R., Runceanu, A. (2026). GNSS Metadata Integrity in Consumer Smartphones During Commercial Flights: GPS Spoofing Artifacts, JPEG Tampering Detection, and Implications for UAV Precision Agriculture. *Geomatics*, 6(5), 94. [doi:10.3390/geomatics6050094](https://doi.org/10.3390/geomatics6050094)\n"
                "- Gămulescu, O.-M. (2026). Agricultural Risk Assessment Using UAV Imagery and Deep Learning: A Case Study of the AgroVision Application in Gorj County, Romania. *Scientific Papers Series Management, Economic Engineering in Agriculture and Rural Development*, 26(3), 351–356. [PDF](https://managementjournal.usamv.ro/pdf/vol.26_3/volume_26_3_2026.pdf)\n"
                "- Gămulescu, O.-M. (2026). GNSS Behaviour Under Extreme Altitude Conditions: From +11,439 m (Commercial Aviation) to −30 m (Tourist Submarine, Atlantic Ocean) – Implications for Data Integrity in High-Risk AI Systems Under GDPR and Regulation (EU) 2024/1689. Preprint, *Zenodo*. [doi:10.5281/zenodo.19829463](https://doi.org/10.5281/zenodo.19829463) · [Zenodo record](https://zenodo.org/records/19829463)"
            )
        with st.expander("About · data protection · disclaimer"):
            st.markdown(LEGAL)
        st.caption(
            "Licences: derived ADS-B data – ODbL 1.0 (as required by adsb.lol); reports, texts and figures – CC BY 4.0. AIS layer: aggregated indicators only, contains data from the Danish Maritime Authority. Satellite layer: Powered by Global Fishing Watch, CC BY-NC 4.0."
        )


# ---------------- ADS-B (v1 sau v2) ----------------
if strat in STRAT[:2]:
    v2 = strat == STRAT[1]
    sub = "v2" if v2 else ""
    Z = idx(sub)
    st.caption(
        "Research prototype. Daily analysis of crowdsourced ADS-B data (adsb.lol, ODbL) with the PNT Recovery and Integrity Index (PRII: 1 = no degradation). Events are possible GNSS interference, not confirmed jamming or spoofing. Not for operational use."
    )
    if v2:
        st.info(
            "PRII v2 (experimental, computed separately from v1): aircraft degraded for ≥90% of the day are excluded as likely equipment faults; recovery R is computed only from corroborated episodes (≥3 per cell), otherwise PRII = (I·T)^½; confirmation levels 0–3; false-alarm rate on GPSJAM-green cells."
        )
    with st.sidebar:
        z = st.selectbox("Day (UTC)", Z[::-1])
        d, s = zi_prii(sub, z)
        cont = st.multiselect("Continent", sorted(d.continent.unique()), default=sorted(d.continent.unique()))
        banda = st.multiselect("Altitude band", sorted(d.banda.unique()), default=sorted(d.banda.unique()))
        doar = st.checkbox("Only corroborated episodes", value=True)
        if v2:
            niv = st.multiselect(
                "Confirmation level",
                [0, 1, 2, 3],
                default=[2, 3],
                format_func=lambda k: {
                    0: "0 – no episode",
                    1: "1 – single-aircraft episode",
                    2: "2 – corroborated",
                    3: "3 – persistent (≥3 h)",
                }[k],
            )
    f = d[d.continent.isin(cont) & d.banda.isin(banda)]
    if doar:
        f = f[f.episoade_coroborate > 0]
    if v2:
        f = f[f.nivel_confirmare.isin(niv)]
    c = st.columns(6 if v2 else 5)
    c[0].metric("Cells with PRII", f"{s['hex_banda_cu_PRII']:,}")
    c[1].metric("Degradation episodes", f"{s['episoade']:,}")
    c[2].metric("Corroborated", f"{s['episoade_coroborate']:,}")
    c[3].metric("Median recovery (s)", s["refacere_mediana_s"])
    c[4].metric("AUC vs GPSJAM", s["AUC_PRII_vs_GPSJam"])
    if v2:
        c[5].metric("False alarms (clean cells)", f"{100*s['alarma_falsa_zone_curate']:.2f}%")
    tabs = st.tabs(["Map", "Daily report", "Time series", "Data export"] + (["v1 vs v2"] if v2 else []))
    col = ["hex", "continent", "banda", "avioane", "PRII", "I", "T", "R", "episoade_coroborate"] + (
        ["nivel_confirmare"] if v2 else ["alerta"]
    )
    with tabs[0]:
        m = f.dropna(subset=["PRII"]).copy()
        m["r"] = (255 * (1 - m.PRII)).clip(60, 255).astype(int)
        m["g"] = (180 * m.PRII).astype(int)
        harta(
            m,
            "PRII {PRII}\nI {I}  T {T}  R {R}\n{continent}, {banda}\naircraft {avioane}, corroborated episodes {episoade_coroborate}"
            + ("\nconfirmation level {nivel_confirmare}" if v2 else ""),
        )
        st.dataframe(m.sort_values("PRII")[col].head(50), width="stretch")
    with tabs[1]:
        p = os.path.join(PUB, "rapoarte", f"{z}_en.md")
        if v2:
            st.markdown("Daily reports are written for the reference layer (v1) only.")
        st.markdown(open(p, encoding="utf-8").read() if os.path.exists(p) else "No report for this day.")
    with tabs[2]:
        rows = []
        for x in Z:
            _, sx = zi_prii(sub, x)
            rows.append(
                {
                    "day": x,
                    "corroborated episodes": sx["episoade_coroborate"],
                    "AUC vs GPSJAM": sx["AUC_PRII_vs_GPSJam"],
                    "cells PRII<0.9": sum(k["celule_PRII_sub_0_9"] for k in sx["continente"]),
                }
            )
        ts = pd.DataFrame(rows).set_index("day")
        st.line_chart(ts[["corroborated episodes", "cells PRII<0.9"]])
        st.dataframe(ts, width="stretch")
    with tabs[3]:
        st.download_button(
            "Cells of the day (CSV)", f.to_csv(index=False).encode(), f"prii{'_v2' if v2 else ''}_{z}.csv", "text/csv"
        )
        st.download_button(
            "Daily summary (JSON)",
            json.dumps(s, indent=1).encode(),
            f"summary{'_v2' if v2 else ''}_{z}.json",
            "application/json",
        )
        st.caption(
            "Data: adsb.lol (ODbL 1.0) – derived database under the same licence. GPSJAM used only as an independent reference; its data are not redistributed."
        )
    if v2:
        with tabs[4]:
            p = os.path.join(PUB, "v2", "comparatie_v1_v2.csv")
            if os.path.exists(p):
                cm = pd.read_csv(p)
                st.markdown(
                    "AUC against GPSJAM by two independent methods (rank statistic and trapezoidal ROC) and false alarms on GPSJAM-green cells (PRII < 0.9)."
                )
                st.dataframe(cm, width="stretch")
                st.line_chart(cm.pivot(index="zi", columns="versiune", values="AUC_ranguri"))
# ---------------- AIS ----------------
elif strat == STRAT[2]:
    Z = idx("ais")
    st.caption(
        "Maritime pilot, separate from the aviation layers. Behavioural indicators from AIS vessel reports (Danish waters), aggregated to H3 cells (resolution 4) per UTC hour; vessel positions are not published. Preliminary definition (v0): impossible jump = implied speed > max(3·SOG, 60 kn) over > 1 NM; disappearance = gap > 15 min for a vessel under way (may also be coverage loss or AIS switched off). Not evidence of GNSS interference on its own. Contains data from the Danish Maritime Authority."
    )
    if not Z:
        st.warning("No AIS days published yet.")
        st.stop()
    with st.sidebar:
        z = st.selectbox("Day (UTC)", Z[::-1])
        g = par(os.path.join(PUB, "ais", f"ais_hex_ora_{z}.parquet"))
        s = js(os.path.join(PUB, "ais", f"ais_sumar_{z}.json"))
        ore = st.slider("Hours (UTC)", 0, 23, (0, 23))
        minv = st.slider("Minimum vessels in cell-hour", 1, 50, 5)
        coro = st.checkbox("Only cell-hours with jumps from ≥2 vessels", value=False)
    f = g[g.ora.between(*ore) & (g.nave >= minv)]
    if coro:
        f = f[f.nave_cu_salt >= 2]
    c = st.columns(5)
    c[0].metric("Vessels", f"{s['nave']:,}")
    c[1].metric("Position reports", f"{s['pozitii']:,}")
    c[2].metric("Impossible jumps", f"{s['salturi']:,}")
    c[3].metric("Vessels with jumps", s["nave_cu_salt"])
    c[4].metric("Cell-hours, jumps ≥2 vessels", s["hex_ora_cu_salt_coroborat"])
    t1, t2, t3 = st.tabs(["Map", "Time series", "Data export"])
    with t1:
        m = (
            f.groupby("hex")
            .agg(
                nave=("nave", "max"),
                salturi=("salturi", "sum"),
                nave_cu_salt=("nave_cu_salt", "max"),
                disparitii=("disparitii", "sum"),
            )
            .reset_index()
        )
        m["scor"] = (m.nave_cu_salt / m.nave.clip(lower=1)).clip(0, 1)
        m["r"] = (60 + 195 * (m.scor * 5).clip(0, 1)).astype(int)
        m["g"] = (180 * (1 - (m.scor * 5).clip(0, 1))).astype(int)
        harta(
            m,
            "vessels (max per hour) {nave}\nimpossible jumps {salturi}, vessels with jumps {nave_cu_salt}\ndisappearances {disparitii}",
            lat=56,
            lon=10.5,
            zoom=5,
        )
        st.dataframe(f.sort_values(["nave_cu_salt", "salturi"], ascending=False).head(50), width="stretch")
    with t2:
        ts = pd.DataFrame([js(os.path.join(PUB, "ais", f"ais_sumar_{x}.json")) for x in Z]).set_index("zi")
        st.line_chart(ts[["salturi", "disparitii"]])
        st.dataframe(ts, width="stretch")
    with t3:
        st.download_button("Cell-hours of the day (CSV)", f.to_csv(index=False).encode(), f"ais_{z}.csv", "text/csv")
        st.caption(
            "Aggregated indicators only. Source: Danish Maritime Authority AIS data (aisdata.ais.dk) – contains data from the Danish Maritime Authority."
        )

# ---------------- Jurnal de constatari (datat, completat pe parcursul celor 30 de zile) ----------------
elif strat == STRAT[4]:
    pj = os.path.join(PUB, "jurnal", "constatari.json")
    if not os.path.exists(pj):
        st.warning("The research log is not published yet.")
        st.stop()
    J = js(pj)
    E = pd.DataFrame(J["entries"])
    st.info(
        f"**Findings identified up to {pd.Timestamp(J['updated']):%d %B %Y}.** {J['note']} Study period started on {pd.Timestamp(J['period_start']):%d %B %Y}; planned review: {pd.Timestamp(J['planned_review']):%d %B %Y}."
    )
    st.caption(
        "“Measured” = computed on this platform; “Literature” = read in published papers or preprints (preprints are not peer-reviewed); “Context” = blogs, news, vendor or policy documents, kept for background only. “Design” = a method fixed before its experiments are run (pre-registered by its commit date; see the Methods and design tab). Statuses are working assessments, not conclusions."
    )
    with st.sidebar:
        dom = st.multiselect("Domain", sorted(E.domain.unique()), default=sorted(E.domain.unique()))
        kd = st.multiselect("Kind", sorted(E.kind.unique()), default=sorted(E.kind.unique()))
    f = E[E.domain.isin(dom) & E.kind.isin(kd)]
    c = st.columns(3)
    c[0].metric("Findings", len(f))
    c[1].metric("Measured on the platform", int((f.kind == "Measured").sum()))
    c[2].metric("To test", int(f.status.str.startswith("To test").sum()))
    t1, t2, t3 = st.tabs(["Timeline", "Table", "Methods and design"])
    with t3:
        dm = os.path.join(PUB, "metoda")
        fm = sorted(x for x in os.listdir(dm) if x.endswith(".md")) if os.path.isdir(dm) else []
        if not fm:
            st.caption("No method documents published yet.")
        pz = os.path.join(PUB, "model", "invatare_zilnica_ultima.json")
        if os.path.exists(pz):
            Zl = js(pz)
            st.markdown(f"**Daily learning (model layer, local).** Last run {Zl['run_date']}: {Zl['status']}")
            st.caption(
                "Rolling retraining on clean 10-minute bins older than the test window; events never enter training, so they stay available for the confirmatory test. The canary checks the weights stored the day before (it should always pass on an ordinary PC)."
            )
            st.json({k: v for k, v in Zl.items() if k not in ("status", "by_station")}, expanded=False)
        for x in fm:
            with st.expander(x[3:-3].replace("_", " ").capitalize(), expanded=x == fm[0]):
                st.markdown(open(os.path.join(dm, x), encoding="utf-8").read())
                for im in sorted(glob.glob(os.path.join(dm, x[:3] + "*.png"))):
                    st.image(im, width="stretch")
    with t1:
        for d in sorted(f.date.unique(), reverse=True):
            st.subheader(f"{pd.Timestamp(d):%d %B %Y}")
            for _, r in f[f.date == d].iterrows():
                with st.expander(f"{r.id} · {r.domain} · {r.title}  —  {r.status}"):
                    st.markdown(f"{r.finding}\n\n**Source:** {r.source}  \n**Next step:** {r.next}")
    with t2:
        st.dataframe(f[["id", "date", "domain", "kind", "title", "status", "next"]], width="stretch", hide_index=True)
        st.download_button(
            "Research log (JSON)",
            json.dumps(J, ensure_ascii=False, indent=1).encode("utf-8"),
            "research_log.json",
            "application/json",
        )

# ---------------- Statii GNSS fixe EPN (pilot T1, martor terestru) ----------------
elif strat == STRAT[5]:
    b = os.path.join(PUB, "teren")
    pz = os.path.join(b, "t1_zilnic.csv")
    if not os.path.exists(pz):
        st.warning("The ground-station pilot is not published yet.")
        st.stop()
    S = pd.read_csv(os.path.join(b, "t1_statii.csv"))
    Z = pd.read_csv(pz)
    EV = pd.read_csv(os.path.join(b, "t1_evenimente.csv"))
    M = js(os.path.join(b, "t1_sumar.json"))
    st.info(
        f"**Pilot T1 — fixed GNSS stations as an independent ground witness.** Carrier-to-noise density (C/N0, GPS L1, 30 s) at {len(S)} fixed GNSS stations (EUREF Permanent GNSS Network in Europe, International GNSS Service elsewhere), each compared with its own reference week (9–15 Dec 2026) at the same satellite geometry (sidereal shift). "
        f'{(S.rol=="zona").sum()} stations lie near regions where aircraft show degraded GNSS quality (PRII), {(S.rol=="intermediar").sum()} is intermediate and {(S.rol=="martor").sum()} are controls in quiet areas. This is a physical measurement independent of the aircraft quality indicators (NIC/NACp) used by PRII and GPSJam.'
    )
    st.caption(
        "A drop is an epoch where the median C/N0 difference across satellites is −3 dB or lower. Results are preliminary and cover a short period; they are not evidence about the origin of any interference. Geodetic stations sit in open sky with antennas that attenuate signals from the horizon, so they may not see what aircraft at altitude see."
    )
    with st.sidebar:
        zile = sorted(Z.data.unique())
        zi = st.selectbox("Day", zile[::-1])
        raza = st.selectbox("Radius for PRII cells (km)", [50, 100, 150, 300], index=2)
    S["rol"] = S.rol.replace(
        {"zona": "near PRII region", "intermediar": "intermediate", "martor": "control (quiet area)"}
    )
    d = Z[Z.data == zi].merge(S, on="statie")
    c = st.columns(4)
    c[0].metric("Stations with data", len(d))
    c[1].metric("Stations with a C/N0 drop", int((d.epoci_3dB > 0).sum()))
    c[2].metric(f"PRII level-3 cells within {raza} km (sum)", int(d[f"prii_nivel3_{raza}km"].fillna(0).sum()))
    c[3].metric("Frequency-checked events (all days)", len(EV))
    d["r"] = d.epoci_3dB.map(lambda v: 200 if v >= 20 else 230 if v > 0 else 120)
    d["g"] = d.epoci_3dB.map(lambda v: 40 if v >= 20 else 150 if v > 0 else 120)
    d["bl"] = d.epoci_3dB.map(lambda v: 40 if v > 0 else 120)
    d["n3"] = d[f"prii_nivel3_{raza}km"].fillna(0).astype(int)
    st.pydeck_chart(
        pdk.Deck(
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    d,
                    get_position="[lon,lat]",
                    get_fill_color="[r,g,bl,210]",
                    get_radius=40000,
                    pickable=True,
                )
            ],
            initial_view_state=pdk.ViewState(latitude=30, longitude=20, zoom=1.3),
            map_style=None,
            tooltip={
                "text": "{statie} ({regiune}, {rol})\nC/N0 drop epochs: {epoci_3dB}\nLongest episode: {cel_mai_lung_min} min\nPRII level-3 cells nearby: {n3}"
            },
        )
    )
    st.caption("Grey = no drop; orange = short drop; red = at least 20 drop epochs (10 min).")
    t1, t2, t5, t6, t3, t4 = st.tabs(
        [
            "Stations on this day",
            "Events (frequency check)",
            "Minute analysis",
            "Automatic event studies",
            "Radius test",
            "Data and licences",
        ]
    )
    with t6:
        st.markdown(
            "Each new ground event (L1-only frequency signature, or at least 20 epochs of lost L1 tracking) is studied automatically with rules fixed in advance on 23 Dec 2026 (see Research log → Methods and design). Results are **to test**: they have not been checked by hand."
        )
        fa = sorted(glob.glob(os.path.join(b, "auto", "t1_auto_*.json")), reverse=True)
        if not fa:
            st.caption(
                "No automatic study yet. The first ones are expected once new events and two control days are available."
            )
        for pa in fa:
            A = js(pa)
            with st.expander(f"{A['station']} · {A['date']} · {A['result']}"):
                st.markdown(
                    f"Trigger: {', '.join(A['trigger'])}. Ground mask: {A['ground_mask_minutes']} min (C/N0 drop {A['cn0_drop_minutes']}, L1 lost {A['l1_loss_minutes']}); windows (UTC): {', '.join(A['windows_utc'][:8])}. Control days: {', '.join(A['control_days'])}."
                )
                if "sets" in A:
                    st.dataframe(pd.DataFrame(A["sets"]).T, width="stretch")
                    st.markdown("**Same UTC minutes on control days:**")
                    st.dataframe(pd.DataFrame(A["control_same_utc_minutes"]).T, width="stretch")
                    st.markdown("**Position gaps** (share of aircraft-minutes inside a gap):")
                    st.dataframe(pd.DataFrame(A["position_gap_test"]).T, width="stretch")
                    st.caption(
                        "Aircraft-minutes inside the mask, by day: "
                        + "; ".join(f"{k}: {v}" for k, v in A["aircraft_minutes_in_mask_by_day"].items())
                    )
                    if A["direction"]["sectors"]:
                        st.dataframe(pd.DataFrame(A["direction"]["sectors"]).T, width="stretch")
                    st.caption(A["direction"]["note"])
                st.caption(A["rules"] + " " + A["status"])
    with t5:
        for pm in sorted(glob.glob(os.path.join(b, "t1_minut_*.json"))):
            Q = js(pm)
            st.subheader(f"{Q['station']} · {Q['date']} · ground windows (UTC): {', '.join(Q['windows_utc'])}")
            if os.path.exists(pm[:-5] + ".png"):
                st.image(pm[:-5] + ".png", width="stretch")
            st.markdown(
                "Share of aircraft (with known NACp) reporting NACp < 8, inside versus outside the ground-drop windows; the p-value comes from 2,000 circular shifts of the ground-event mask."
            )
            st.dataframe(
                pd.DataFrame(Q["sets"]).T.rename(
                    columns={
                        "aircraft_minutes_in_event": "aircraft-minutes in windows",
                        "degraded_share_in_event": "degraded share in windows",
                        "degraded_share_outside": "degraded share outside",
                        "p_higher_in_event": "p (higher in windows)",
                        "p_lower_in_event": "p (lower in windows)",
                    }
                ),
                width="stretch",
            )
            st.markdown(
                "**Control days** — the same UTC windows applied to aircraft on other days (ratio of degraded share inside to outside):"
            )
            cd = {k: v for k, v in Q["control_days"].items() if k != "note"}
            st.dataframe(
                pd.DataFrame(
                    {d: {s: f"{x['ratio']:.2f} (p={x['p_higher']:.3f})" for s, x in v.items()} for d, v in cd.items()}
                ),
                width="stretch",
            )
            st.markdown("**By window** (degraded share):")
            st.dataframe(pd.DataFrame(Q["by_window_degraded_share"]).T, width="stretch")
            if "traffic_synchrony" in Q:
                T = Q["traffic_synchrony"]
                st.markdown("**Aircraft with position reports versus ground L1 tracking.** " + T["note"] + ".")
                st.dataframe(
                    pd.DataFrame(T["rows"])
                    .T.rename(
                        columns={
                            "L1_satellites": "GPS satellites on L1 C/A (ground)",
                            "aircraft_10dec": "aircraft, event day",
                            "aircraft_12dec": "aircraft, 12 Dec",
                            "aircraft_14dec": "aircraft, 14 Dec",
                        }
                    )
                    .astype(str),
                    width="stretch",
                )
                st.markdown(f"Correlation in the window: r = {T['correlation_in_window']}. " + T["reading"])
            if "position_gap_test" in Q:
                G = Q["position_gap_test"]
                st.caption(
                    G["note"] + ": " + "; ".join(f"{k}: ratio {v['ratio']}" for k, v in G.items() if k != "note")
                )
            if "ground_mask" in Q:
                st.caption("Ground mask: " + Q["ground_mask"])
            st.caption(Q["caveat"])
            pd_ = os.path.join(b, f"t1_directie_{Q['station']}_{Q['date']}.json")
            if os.path.exists(pd_):
                R = js(pd_)
                st.markdown(
                    f"**Direction of degraded aircraft** — window {R['window_utc']} UTC, control day {R['control_date']}:"
                )
                if os.path.exists(pd_[:-5] + ".png"):
                    st.image(pd_[:-5] + ".png", width="stretch")
                st.dataframe(
                    pd.DataFrame(R["sectors"]).T.rename(
                        columns={
                            "window": "degraded share in window",
                            "rest_of_day": "rest of the day",
                            "control_same_hours": "same hours, control day",
                            "aircraft_in_window": "aircraft in window",
                        }
                    ),
                    width="stretch",
                )
                st.markdown(R["reading"])
                st.caption(R["note"])
    with t1:
        st.dataframe(
            d[
                [
                    "statie",
                    "regiune",
                    "rol",
                    "epoci_3dB",
                    "epoci_6dB",
                    "cel_mai_lung_min",
                    "p05_dB",
                    "compl_jos",
                    "n3",
                    f"prii_min_{raza}km",
                ]
                + (["epoci_pierdere_L1"] if "epoci_pierdere_L1" in d else [])
            ].rename(
                columns={
                    "statie": "station",
                    "regiune": "region",
                    "rol": "role",
                    "epoci_3dB": "epochs ≤ −3 dB",
                    "epoci_6dB": "epochs ≤ −6 dB",
                    "cel_mai_lung_min": "longest episode (min)",
                    "p05_dB": "5th percentile (dB)",
                    "compl_jos": "tracking 10–20° elevation",
                    "n3": f"PRII level-3 cells ≤{raza} km",
                    f"prii_min_{raza}km": "lowest PRII nearby",
                    "epoci_pierdere_L1": "epochs with L1 tracking lost",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "L1 tracking lost = fewer than 4 GPS satellites tracked on L1 C/A while at least 4 are still tracked on other signals. This complements the C/N0 drop, which only sees satellites that are still tracked (added 22 Dec 2026 after Haifa, 10 Dec)."
        )
    with t2:
        st.markdown(
            "For every station-day with at least 20 drop epochs, the drop is measured on several GPS signals. The signature is decided on L1, the civil L2C signal and L5. The semicodeless L2 value is shown for information only: its tracking is aided by L1, so it falls whenever L1 falls. Radio interference confined to the L1 band leaves L2C and L5 untouched, whereas snow, rain or obstruction at the antenna lowers all of them. Time windows are in GPS time (UTC + 18 s)."
        )
        st.dataframe(
            EV.rename(
                columns={
                    "statie": "station",
                    "data": "date",
                    "epoci_L1": "L1 drop epochs",
                    "ferestre_GPS": "windows (GPS time)",
                    "cadere_L1_dB": "L1 C/A (dB)",
                    "cadere_L2C_dB": "L2C civil (dB)",
                    "cadere_L2W_dB": "L2 semicodeless (dB, follows L1)",
                    "cadere_L5_dB": "L5 (dB)",
                    "semnatura": "signature",
                }
            ).replace(
                {
                    "doar L1 (L2C si L5 neafectate)": "L1 only (L2C and L5 unaffected)",
                    "L1 si L2C, L5 neafectat": "L1 and L2C, L5 unaffected",
                    "L1, L5 neafectat (fara L2C)": "L1, L5 unaffected (no L2C)",
                    "toate frecventele": "all frequencies",
                    "neclar": "unclear",
                }
            ),
            width="stretch",
            hide_index=True,
        )
    with t3:
        st.markdown(
            "Share of study station-days with any ground C/N0 drop, split by whether PRII had level-3 cells within the radius. Some stations drop a little on most days, including their reference week (Istanbul, Bangkok) or on all frequencies almost daily (JPL Pasadena, a station artefact), so the test is repeated without them. These exclusions were decided after seeing the data. This simple test compares stations with each other more than days, so it is easily driven by one noisy station."
        )
        st.dataframe(
            pd.DataFrame(M["test_raza"]).rename(
                columns={
                    "raza_km": "radius (km)",
                    "set": "stations",
                    "cu_nivel3": "with level-3 cells",
                    "fara_nivel3": "without level-3 cells",
                    "fisher_p": "Fisher exact p",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        if "test_raza_ajustat" in M:
            A = M["test_raza_ajustat"]
            st.markdown("**Station-adjusted test.** " + A["definition"])
            st.dataframe(
                pd.DataFrame(A["test"]).rename(
                    columns={
                        "raza_km": "radius (km)",
                        "set": "stations",
                        "cu_nivel3": "with level-3 cells",
                        "fara_nivel3": "without level-3 cells",
                        "fisher_p": "Fisher exact p",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
            st.caption(
                "Station-days above their own reference: "
                + "; ".join(
                    f"{r['statie']} {r['data']} ({r['epoci_3dB']} epochs, reference maximum {int(r['ref_max'])})"
                    for r in A["station_days_above_reference"]
                )
            )
    with t4:
        st.markdown(f"**Source:** {M['atribuire']} Study days: {', '.join(M['zile_studiu'])}.")
        st.dataframe(
            S[["statie", "regiune", "rol", "lat", "lon", "proprietar", "licenta", "doi"]].rename(
                columns={
                    "statie": "station",
                    "regiune": "region",
                    "rol": "role",
                    "proprietar": "station owner",
                    "licenta": "licence",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "Daily station indicators (CSV)", Z.to_csv(index=False).encode("utf-8"), "t1_daily.csv", "text/csv"
        )

# ---------------- GFW: detectii de nave din satelit ----------------
else:
    st.caption(
        'Separate layer. Vessels detected in satellite imagery by Global Fishing Watch (Sentinel-1 radar and Sentinel-2 optical, deep learning; Paolo et al. 2024, Nature), aggregated to H3 cells (resolution 4) per day. "Without AIS" = detection not matched to any AIS-transmitting vessel (small vessels, coverage limits or AIS switched off); it is not evidence of GNSS interference on its own. Cells with fewer than 3 detections are not shown; no vessel identifiers are published. November 2026 = baseline period; December data will be added. Since 30 June 2026 GFW SAR detections come from Sentinel-1C/1D with a recalibrated CFAR detector, so the period shown here is internally consistent but not directly comparable with earlier years.'
    )
    st.markdown(
        "[Powered by Global Fishing Watch](https://globalfishingwatch.org). Licence: CC BY-NC 4.0 (non-commercial). Global Fishing Watch. 2024, updated daily. SAR vessel detections pipev5; Sentinel-2 vessel detections pipev5. Data sets accessed 2026-12-20."
    )
    pf = os.path.join(PUB, "gfw", "index_fisiere.json")
    F = json.load(open(pf)) if os.path.exists(pf) else []
    if not F:
        st.warning("No GFW data published yet.")
        st.stop()
    with st.sidebar:
        sursa = st.radio(
            "Satellite",
            ["sar", "s2"],
            format_func=lambda k: {
                "sar": "Sentinel-1 radar (day/night, clouds)",
                "s2": "Sentinel-2 optical (daylight, cloud-free)",
            }[k],
        )
        fs = [x for x in F if x.startswith(f"gfw_{sursa}_")]
        fis = st.selectbox("Period", fs[::-1], format_func=lambda x: x.split("_")[-1].replace(".parquet", ""))
        g = par(os.path.join(PUB, "gfw", fis))
        zile = sorted(g.zi.unique())
        zz = st.select_slider("Days", zile, value=(zile[0], zile[-1]))
        cont = st.multiselect("Continent", sorted(g.continent.unique()), default=sorted(g.continent.unique()))
        prag = st.slider("Minimum share without AIS (%)", 0, 100, 0)
    f = g[g.zi.between(*zz) & g.continent.isin(cont)]
    m = (
        f.groupby(["hex", "continent"])
        .agg(
            detectii=("detectii", "sum"), cu_ais=("cu_ais", "sum"), fara_ais=("fara_ais", "sum"), zile=("zi", "nunique")
        )
        .reset_index()
    )
    m["pct_fara_ais"] = (100 * m.fara_ais / m.detectii).round(1)
    m = m[m.pct_fara_ais >= prag]
    c = st.columns(4)
    c[0].metric("Detections", f"{int(m.detectii.sum()):,}")
    c[1].metric("Matched to AIS", f"{int(m.cu_ais.sum()):,}")
    c[2].metric("Without AIS", f"{int(m.fara_ais.sum()):,}")
    c[3].metric("Share without AIS", f"{(100*m.fara_ais.sum()/max(m.detectii.sum(),1)):.1f}%")
    t1, t2, t3 = st.tabs(["Map", "By continent", "Data export"])
    with t1:
        mm = m.copy()
        s = (mm.pct_fara_ais / 100).clip(0, 1)
        mm["r"] = (60 + 195 * s).astype(int)
        mm["g"] = (180 * (1 - s)).astype(int)
        harta(
            mm,
            "detections {detectii}\nmatched to AIS {cu_ais}, without AIS {fara_ais} ({pct_fara_ais}%)\n{continent}, days {zile}",
            lat=30,
            lon=20,
            zoom=1.5,
        )
    with t2:
        k = f.groupby("continent")[["detectii", "cu_ais", "fara_ais"]].sum()
        k["% without AIS"] = (100 * k.fara_ais / k.detectii).round(1)
        st.dataframe(k.sort_values("detectii", ascending=False), width="stretch")
        st.line_chart(f.groupby("zi")[["cu_ais", "fara_ais"]].sum())
    with t3:
        st.download_button("Cells (CSV)", m.to_csv(index=False).encode(), f"gfw_{sursa}_cells.csv", "text/csv")
        st.caption(
            "Powered by Global Fishing Watch – CC BY-NC 4.0, non-commercial use only. Attribution must be kept by downstream users."
        )
autor()
