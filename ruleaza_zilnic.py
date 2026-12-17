# Orchestrator zilnic: s01 descarcare -> GPSJam -> s02 -> s03 -> s04 -> s05 -> s06 -> s07 (raport Claude)
# Utilizare: python -P ruleaza_zilnic.py [AAAA-LL-ZZ] [--pastreaza-arhiva] [--fara-raport] [--publica]
# Implicit: ziua de ieri (UTC). Jurnal: jurnal/AAAA-LL-ZZ.log
import sys,os,subprocess,datetime as dt,time
R=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(R,'scripturi'); PY=[sys.executable,'-P']
arg=[a for a in sys.argv[1:] if not a.startswith('--')]
zi=arg[0] if arg else (dt.datetime.now(dt.timezone.utc).date()-dt.timedelta(days=1)).isoformat()
brut=os.path.join(R,'date_brute_adsblol',zi); rez=os.path.join(R,'rezultate',zi); gj=os.path.join(R,'date_brute_gpsjam',f'{zi}-h3_4.csv'); pub=os.path.join(R,'publicare')
os.makedirs(os.path.join(R,'jurnal'),exist_ok=True); log=open(os.path.join(R,'jurnal',f'{zi}.log'),'a',encoding='utf-8')
def pas(nume,cmd):
    t=time.time(); log.write(f'== {nume} {dt.datetime.now():%H:%M:%S}\n'); log.flush()
    r=subprocess.run(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT)
    log.write(f'-- {nume} cod {r.returncode} in {round(time.time()-t)} s\n'); log.flush()
    if r.returncode: print('EROARE la',nume,'- vezi jurnal/'+zi+'.log'); sys.exit(1)
    print('ok',nume,round(time.time()-t),'s',flush=True)
pas('s01 descarcare adsb.lol',PY+[os.path.join(S,'s01_descarca_paralel.py'),zi,brut,'16'])
os.makedirs(os.path.dirname(gj),exist_ok=True)
pas('GPSJam',['curl','-s','--compressed','--retry','5','-f','-o',gj,f'https://gpsjam.org/data/{zi}-h3_4.csv'])
pas('s02 extragere',PY+[os.path.join(S,'s02_extrage_puncte.py'),brut,rez,'8'])
pas('s03 GPSJam',PY+[os.path.join(S,'s03_hex_gpsjam.py'),rez,gj,os.path.join(rez,'s03')])
pas('s04 PRII',PY+[os.path.join(S,'s04_prii.py'),rez,os.path.join(rez,'s03'),os.path.join(R,'date_referinta','ne_110m_admin_0_countries.geojson'),os.path.join(rez,'s04')])
pas('s05 serie si alerte',PY+[os.path.join(S,'s05_serie_alerte.py'),zi,os.path.join(rez,'s04'),os.path.join(R,'serie_istorica')])
pas('s06 export',PY+[os.path.join(S,'s06_export_publicare.py'),zi,rez,pub]+([] if '--pastreaza-arhiva' in sys.argv else [brut]))
if '--fara-raport' not in sys.argv: pas('s07 raport',PY+[os.path.join(S,'s07_raport_claude.py'),zi,pub,'en'])
if '--publica' in sys.argv:
    pas('git add',['git','add','publicare'])
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=R).returncode:
        pas('git commit',['git','commit','-m',f'Daily export {zi}'])
        pas('git push',['git','push'])
print('GATA',zi)
