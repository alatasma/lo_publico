import pickle,json,hashlib,collections,csv,re,sys,unicodedata
SEED='lp-irc-val-2026-12-09'
U=pickle.load(open('univ.pkl','rb')); D=json.load(open('pos.json'))
EX=set(D['excl'])
# Koldo stratum (O5): 2020 procedures of SCS / IB-Salut bodies, Interior 20V019
KB=('Servicio Canario de la Salud','Illes Balears','Servei de Salut')
# body names not in univ; approximate by folder ids + exclude 2020 rows of known body keys
KOLDO_BODIES={'body:name:placsp_menores:5768b80f504977cd','body:placsp:20992950143055','body:name:placsp_licitaciones:5768b80f504977cd','body:placsp:21058580149618','body:name:placsp_licitaciones:3a60e9725e70b081','body:name:placsp_menores:3a60e9725e70b081','body:name:placsp_agregacion:9daa650fb56aafdb','body:name:placsp_agregacion:10281fc52c0d19f5','body:placsp:21742550218015','body:name:placsp_agregacion:02c416b4478ecc45','body:placsp:71641070207867'}
FOLD_EX={'E/019/20','2.20/04110.0055','20V019','25CON/2013','S20142'}
def excluded(pid,u):
    return pid in EX or u[11] in FOLD_EX or (u[1] in KOLDO_BODIES and u[9]==2020)
# fields: 0 src,1 body,2 lev,3 ctype,4 proc,5 urg,6 minor,7 cpv2,8 amt,9 yr,10 ofs,11 folder,12 title,13 deleted
md5=lambda p: hashlib.md5((p+SEED).encode()).hexdigest()
B=collections.defaultdict(list)
for pid,u in U.items(): B[(u[0],u[3],u[9])].append(pid)
for k in B: B[k].sort(key=md5)
# audited bodies (O7): every C table process id (covid + ordinary), any class
V="/Users/andres/Documents/lo publico/docs/risk/validacion/"
AUD=set()
for f in ['cohorte_c_ordinarias_fase3.tsv','cohorte_c_control_covid2020.tsv']:
    for x in csv.DictReader(open(V+f),delimiter='\t'):
        if x['process_id'] in U: AUD.add(U[x['process_id']][1])
# local size quintiles (O8)
cnt=collections.Counter((u[0],u[1],u[9]) for u in U.values() if u[2]=='L')
Q={}
by=collections.defaultdict(list)
for (s,b,y),c in cnt.items(): by[(s,y)].append(c)
for k,v in by.items():
    v.sort(); n=len(v); by[k]=v
def quint(s,b,y):
    c=cnt.get((s,b,y),0); v=by.get((s,y),[])
    if not v: return None
    import bisect
    return min(4,int(5*bisect.bisect_left(v,c)/len(v)))
PERIOD={'TCu1333':(2015,2017),'TCu1331':(2016,2016),'TCu1337':(2017,2017),'CCYL_AGI':(2021,2021),'CCYL_DIP':(2021,2021)}
REPORT_LEV={'TCu1333':'E','TCu1337':'E'}
KW={'S0013_19':'conserv','S0016_21':'aliment'}
def band(a,b,L):
    if a is None: return True  # positive without amount: not applicable (O2)
    if b is None: return False
    lo,hi=((1/3,3) if L<2 else (0.1,10))
    return lo*a<=b<=hi*a
def cands(p,grp,L):
    u=U[p['pid']]; src,body,lev,ct,pr,urg,mn,cpv,amt,yr=u[:10]
    lev=lev or REPORT_LEV.get(p['case'])
    if grp in('C1',):
        y0,y1=PERIOD[p['case']]; yrs=range(y0-(L>=1),y1+(L>=1)+1)
    else:
        yrs=[yr] if L==0 else [yr-1,yr,yr+1]
    import heapq
    it=heapq.merge(*[B.get((src,ct,y),[]) for y in yrs],key=md5)
    for c in it:
        if c==p['pid']: continue
        v=U[c]
        if excluded(c,v): continue
        if L<3 and v[4]!=pr: continue
        if not band(amt,v[8],L): continue
        if grp in('C1','B1'):
            if v[1]!=body: continue
        else:
            if v[1]==body or v[2] is None or lev is None or v[2]!=lev: continue
            if grp=='C2':
                if v[1] in AUD: continue
                if lev=='L' and quint(src,v[1],v[9])!=quint(src,body,yr): continue
            if grp=='B2':
                if cpv:
                    if v[7]!=cpv: continue
                elif KW[p['case']] not in (v[12] or ''): continue
        yield c
def select(p,grp,limit=5):
    for L in range(4):
        got=[]
        for c in cands(p,grp,L):
            got.append(c)
            if len(got)>=limit: break
        if len(got)>=3: return L,got
    return None,got
if __name__=='__main__':
    out=[]
    for p in D['pos']:
        if p['pid'] not in U: out.append(dict(p=p,miss=True)); continue
        groups=['C1','C2'] if p['cohort']=='C' else ['B1','B2']
        rec=dict(pid=p['pid'],h=p['h'],case=p['case'],groups={})
        for g in groups:
            lim=5 if g!='B2' else 60   # B2 pool; sanction filter applied after supplier lookup
            L,got=select(p,g,lim)
            rec['groups'][g]=dict(L=L,ids=got)
        out.append(rec)
    json.dump(out,open('sel_stage1.json','w'))
    print(collections.Counter((r.get('h'),g,v['L']) for r in out if 'groups' in r for g,v in r['groups'].items()))
