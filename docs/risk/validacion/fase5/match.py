import csv,re,sys,unicodedata,collections,datetime as dt
csv.field_size_limit(10**8)
F5=sys.argv[1]
def norm(s): return re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',(s or '').upper()).encode('ascii','ignore').decode())
def words(s): 
    s=unicodedata.normalize('NFKD',(s or '').lower()).encode('ascii','ignore').decode()
    return {w for w in re.findall(r'[a-z0-9]{4,}',s) if w not in {'contrato','menor','servicio','servicios','suministro','para','destino','ayuntamiento','municipal','2023','2022'}}
def num(s):
    s=(s or '').strip()
    if not s: return None
    if ',' in s: s=s.replace('.','').replace(',','.')
    return float(s)
D=[x for x in csv.DictReader(open(F5+'/muni.tsv'),delimiter='\t')]
for x in D:
    x['muni']=x['body'].split('Ayuntamiento de ')[-1].strip()
    x['codes']={norm(x['folder_id'])}|{norm(c) for c in (x['cn'] or '').split(' | ') if c}
    x['codes'].discard('')
    x['date']=x['adj'] or x['cid'] or x['fp']
    a=num(x['pay']); e=num(x['amt'])
    x['iva_cands']=[a] if a else ([e*f for f in (1.21,1.10,1.04,1.0)] if e else [])
    x['w']=words(x['title'])
    x['nifd']=re.sub(r'\D','',x['nif'] or '')
BY=collections.defaultdict(list)
for x in D: BY[x['muni']].append(x)
def amt_ok(x,v,tol):
    return v is not None and any(abs(c-v)<=tol*v+0.01 for c in x['iva_cands'])
def date_ok(x,d):
    if not d or not x['date']: return None
    a=dt.datetime.strptime(d,'%d/%m/%Y').date(); b=dt.date.fromisoformat(x['date'][:10])
    return abs((a-b).days)<=31
def obj_ok(x,w): 
    return len(x['w']&w)>=max(1,min(2,len(w)//3))
def nif_ok(x,m):
    d=re.sub(r'\D','',m or '')
    return bool(d) and d in x['nifd']
def match(muni,code,obj,date,iva,nifm):
    C=BY.get(muni,[]); nc=norm(code); w=words(obj); v=iva
    ex=[x for x in C if nc in x['codes']]
    res=[]
    for x in ex:
        ev=dict(codigo=True,importe=amt_ok(x,v,0.01),objeto=obj_ok(x,w),fecha=date_ok(x,date),nif=nif_ok(x,nifm))
        res.append((x,ev))
    exact=[(x,e) for x,e in res if e['importe'] or e['objeto']]
    if len(exact)==1: return 'exacta',exact
    if len(exact)>1: return 'ambigua',exact
    # no code match: object + amount
    cand=[]
    for x in C:
        ev=dict(codigo=False,importe=amt_ok(x,v,0.01),objeto=obj_ok(x,w),fecha=date_ok(x,date),nif=nif_ok(x,nifm))
        if ev['objeto'] and ev['importe'] and ev['fecha'] is not False: cand.append((x,ev))
    if len(cand)==1: return 'muy_probable',cand
    if len(cand)>1: return 'ambigua',cand
    if res: return 'posible',res  # code matches but neither amount nor object
    cand=[]
    for x in C:
        ev=dict(codigo=False,importe=amt_ok(x,v,0.05),objeto=obj_ok(x,w),fecha=date_ok(x,date),nif=nif_ok(x,nifm))
        if sum(bool(ev[k]) for k in ('importe','objeto','fecha','nif'))>=2 and ev['objeto']: cand.append((x,ev))
    if len(cand)==1: return 'posible',cand
    if len(cand)>1: return 'ambigua',cand
    return 'no_localizada',[]
