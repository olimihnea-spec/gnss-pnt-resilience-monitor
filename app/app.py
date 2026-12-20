# Aplicatia web: GNSS Interference & PNT Resilience Monitor (citeste doar folderul publicare/)
import os,json,pandas as pd,streamlit as st,pydeck as pdk
PUB=os.environ.get('PUBLICARE',os.path.join(os.path.dirname(__file__),'..','publicare'))
st.set_page_config(page_title='GNSS Interference & PNT Resilience Monitor',layout='wide')
def zile(): return json.load(open(os.path.join(PUB,'index_zile.json')))   # mic: citit la fiecare afisare, ca zilele noi sa apara imediat
@st.cache_data(ttl=3600)
def _zi_date(z,mt): return pd.read_parquet(os.path.join(PUB,'zile',f'{z}.parquet')),json.load(open(os.path.join(PUB,'zile',f'{z}_sumar.json'),encoding='utf-8'))
def zi_date(z): return _zi_date(z,os.path.getmtime(os.path.join(PUB,'zile',f'{z}_sumar.json')))   # cache reinnoit cand fisierul se schimba
Z=zile()
st.title('GNSS Interference & PNT Resilience Monitor')
st.caption('Research prototype. Daily analysis of crowdsourced ADS-B data (adsb.lol, ODbL) with the PNT Recovery and Integrity Index (PRII: 1 = no degradation). Events are possible GNSS interference, not confirmed jamming or spoofing. Not for operational use.')
with st.sidebar:
    z=st.selectbox('Day (UTC)',Z[::-1]); d,s=zi_date(z)
    cont=st.multiselect('Continent',sorted(d.continent.unique()),default=sorted(d.continent.unique()))
    banda=st.multiselect('Altitude band',sorted(d.banda.unique()),default=sorted(d.banda.unique()))
    doar=st.checkbox('Only corroborated episodes',value=True)
f=d[d.continent.isin(cont)&d.banda.isin(banda)]
if doar: f=f[f.episoade_coroborate>0]
c=st.columns(5)
c[0].metric('Cells with PRII',f"{s['hex_banda_cu_PRII']:,}"); c[1].metric('Degradation episodes',f"{s['episoade']:,}")
c[2].metric('Corroborated',f"{s['episoade_coroborate']:,}"); c[3].metric('Median recovery (s)',s['refacere_mediana_s']); c[4].metric('AUC vs GPSJAM',s['AUC_PRII_vs_GPSJam'])
t1,t2,t3,t4=st.tabs(['Map','Daily report','Time series','Data export'])
with t1:
    m=f.dropna(subset=['PRII']).copy(); m['r']=(255*(1-m.PRII)).clip(60,255).astype(int); m['g']=(180*m.PRII).astype(int)
    st.pydeck_chart(pdk.Deck(layers=[pdk.Layer('H3HexagonLayer',m,get_hexagon='hex',get_fill_color='[r,g,40,170]',pickable=True,extruded=False)],
        initial_view_state=pdk.ViewState(latitude=45,longitude=20,zoom=2.5),tooltip={'text':'PRII {PRII}\nI {I}  T {T}  R {R}\n{continent}, {banda}\naircraft {avioane}, corroborated episodes {episoade_coroborate}'},map_style=None))
    st.dataframe(m.sort_values('PRII')[['hex','continent','banda','avioane','PRII','I','T','R','episoade_coroborate','alerta']].head(50),width='stretch')
with t2:
    p=os.path.join(PUB,'rapoarte',f'{z}_en.md')
    st.markdown(open(p,encoding='utf-8').read() if os.path.exists(p) else 'No report for this day.')
with t3:
    rows=[]
    for x in Z:
        _,sx=zi_date(x); rows.append({'day':x,'corroborated episodes':sx['episoade_coroborate'],'AUC vs GPSJAM':sx['AUC_PRII_vs_GPSJam'],'cells PRII<0.9':sum(k['celule_PRII_sub_0_9'] for k in sx['continente'])})
    ts=pd.DataFrame(rows).set_index('day'); st.line_chart(ts[['corroborated episodes','cells PRII<0.9']]); st.dataframe(ts,width='stretch')
with t4:
    st.download_button('Cells of the day (CSV)',f.to_csv(index=False).encode(),f'prii_{z}.csv','text/csv')
    st.download_button('Daily summary (JSON)',json.dumps(s,indent=1).encode(),f'summary_{z}.json','application/json')
    st.caption('Data: adsb.lol (ODbL 1.0) – derived database under the same licence. GPSJAM used only as an independent reference; its data are not redistributed.')
