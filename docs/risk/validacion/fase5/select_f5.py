# Selección de controles de la fase 5 según prereg_f5.md (sin puntuaciones)
import csv,json,pickle,hashlib,heapq,bisect,collections,re,glob,sys
csv.field_size_limit(10**8)
F5=sys.argv[1]; F4=F5+'/../f4/'
SEED='lp-irc-val-f5-2026-12-09'
md5=lambda p: hashlib.md5((p+SEED).encode()).hexdigest()
CYL={'05','09','24','34','37','40','42','47','49'}
MU=list(csv.DictReader(open(F5+'/muni.tsv'),delimiter='\t'))
def yr(x): d=x['adj'] or x['cid'] or x['fp']; return int(d[:4]) if d else None
def amt(x):
    a=float(x['amt']) if x['amt'] else None
    if a is None or a<=1: a=float(x['bud']) if x['bud'] else None
    return a
MUI={x['process_id']:x for x in MU}
AUD={x['body_key'] for x in MU}
# exclusions
EX=set()
for x in csv.DictReader(open(F5+'/match_c27.tsv'),delimiter='\t'):
    if x['process_id']: EX.add(x['process_id'])
V="/Users/andres/Documents/lo publico/docs/risk/validacion/"
for f in glob.glob(V+'*.tsv'):
    for x in csv.DictReader(open(f),delimiter='\t'):
        for v in x.values():
            if v: EX.update(re.findall(r'[a-z_]+:[0-9a-f]{12,}',v))
EX.update(json.load(open(F4+'pos.json'))['excl'])
POS=[x for x in csv.DictReader(open(F5+'/match_c27.tsv'),delimiter='\t') if x['clase']=='exacta']
SAMPLE={x['process_id'] for x in csv.DictReader(open(F5+'/match_anexo1.tsv'),delimiter='\t') if x['clase']=='exacta'}
def band(a,b,L):
    if a is None: return True
    if b is None: return False
    lo,hi=((1/3,3) if L<2 else (0.1,10)); return lo*a<=b<=hi*a
# M1 candidates: same body
def m1(p,L):
    u=MUI[p['process_id']]; a=amt(u)
    yrs={2023} if L<3 else {2022,2023,2024}
    C=[x for x in MU if x['source_id']=='placsp_menores' and x['body_key']==u['body_key'] and x['process_id']!=u['process_id'] and x['process_id'] not in EX and yr(x) in yrs and (L>=1 or x['ctype']==u['ctype']) and band(a,amt(x),L)]
    return sorted((x['process_id'] for x in C),key=md5)
# M2 from phase-4 universe
U=pickle.load(open(F4+'univ.pkl','rb'))
PROV={x['body_key']:x['prov'] for x in csv.DictReader(open(F5+'/body_prov.tsv'),delimiter='\t')}
cnt=collections.Counter(u[1] for u in U.values() if u[0]=='placsp_menores' and u[2]=='L' and u[9]==2023)
srt=sorted(cnt.values())
def quint(b): return min(4,int(5*bisect.bisect_left(srt,cnt.get(b,0))/len(srt)))
M2POOL=sorted((pid for pid,u in U.items() if u[0]=='placsp_menores' and u[2]=='L' and u[9]==2023 and u[1] not in AUD and pid not in EX),key=md5)
def m2(p,L):
    u=MUI[p['process_id']]; a=amt(u); q=quint(u['body_key'])
    out=[]
    for c in M2POOL:
        v=U[c]
        if v[3]!=u['ctype']: continue
        if L==0 and (PROV.get(v[1]) or '')[:2] not in CYL: continue
        if not band(a,v[8],L): continue
        if L<3 and quint(v[1])!=q: continue
        out.append(c)
        if len(out)>=5: break
    return out
def select(p,fn):
    for L in range(4):
        got=fn(p,L)[:5]
        if len(got)>=3: return L,got
    return None,got
res=[]
for p in POS:
    r=dict(pid=p['process_id'],cadena=p['cadena'],codigo=p['codigo'],ayto=p['ayuntamiento'],groups={})
    for g,fn in (('M1',m1),('M2',m2)):
        L,got=select(p,fn); r['groups'][g]=dict(L=L,ids=got)
    r['groups']['M1']['en_muestra']=[c for c in r['groups']['M1']['ids'] if c in SAMPLE]
    r['quintil']=quint(MUI[p['process_id']]['body_key'])
    res.append(r)
# base del órgano
bodies={MUI[p['process_id']]['body_key'] for p in POS}
base={b:sorted(x['process_id'] for x in MU if x['source_id']=='placsp_menores' and x['body_key']==b and yr(x)==2023 and x['process_id'] not in EX) for b in bodies}
json.dump(dict(sel=res,base=base,m1_muestra_total=sorted(SAMPLE)),open(F5+'/sel_f5.json','w'),indent=0)
print(collections.Counter((g,r['groups'][g]['L']) for r in res for g in ('M1','M2')))
print('M1 únicos',len({c for r in res for c in r['groups']['M1']['ids']}),'M1 en muestra',len({c for r in res for c in r['groups']['M1']['en_muestra']}),'M2 únicos',len({c for r in res for c in r['groups']['M2']['ids']}))
print({b[-14:]:len(v) for b,v in base.items()})
