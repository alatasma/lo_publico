# Sensibilidad de R009 (fase 5), fuera del IRC. Uso: python3 sens_r009.py <dir_f5>
# Entradas: sens_aw.tsv / sens_proc.tsv (q_sens.sql, solo lectura), sel_f5.json, match_anexo1.tsv. Plan: plan_sens_f5.md
import csv,json,sys,re,collections,itertools,datetime as dt
csv.field_size_limit(10**8)
F5=sys.argv[1]
TYPES={'Obras':40000.0,'Servicios':15000.0,'Suministros':15000.0}
D0=dt.date(2018,3,9)
def trg(s):
    out=set()
    # Igual que lp_public.similarity en esta base: solo [A-Za-z0-9] forman palabra (las letras acentuadas actúan como separador;
    # comprobado contra PostgreSQL en 111 pares, diferencia 0)
    for w in re.findall(r'[A-Za-z0-9]+',(s or '').lower()):
        w='  '+w+' '
        for i in range(len(w)-2): out.add(w[i:i+3])
    return frozenset(out)
def sim(a,b):
    if not a or not b: return 0.0
    i=len(a&b); return i/(len(a)+len(b)-i)
# --- m (DISTINCT ON process_id ORDER BY result_id) con y sin exigencia de proveedor
rows=collections.defaultdict(list)
for x in csv.DictReader(open(F5+'/sens_aw.tsv'),delimiter='\t'): rows[x['process_id']].append(x)
T=lambda v: v=='t'
M_sup={}; M_any={}
for pid,rs in rows.items():
    for keep,M in ((True,M_sup),(False,M_any)):
        c=[r for r in rs if not T(r['coarse']) and T(r['is_minor']) and (T(r['supplier_identified']) or not keep) and T(r['amount_ok'])
           and r['amount'] and float(r['amount'])>0 and T(r['date_ok']) and r['body_key'] and r['contract_type'] in TYPES and r['ref_date']]
        c=[r for r in c if dt.date.fromisoformat(r['ref_date'])>=D0]
        if c:
            r=min(c,key=lambda r:r['result_id'])
            M[pid]=dict(pid=pid,body=r['body_key'],sup=r['supplier_key'] if T(r['supplier_identified']) else None,
                        typ=r['contract_type'],d=dt.date.fromisoformat(r['ref_date']),amt=float(r['amount']),tr=trg(r['title']),U=TYPES[r['contract_type']])
idx=collections.defaultdict(list)
for v in M_any.values(): idx[(v['body'],v['typ'])].append(v)
# --- Paso 0: reproducción de la regla original sobre todos los procesos extraídos
def cands(a,M,same_sup,maxdays):
    out=[]
    for b in idx[(a['body'],a['typ'])]:
        if b['pid']==a['pid'] or b['pid'] not in M: continue
        if same_sup and (a['sup'] is None or b['sup']!=a['sup']): continue
        dd=abs((b['d']-a['d']).days)
        if dd>maxdays and b['d'].year!=a['d'].year: continue
        out.append((b,dd,sim(a['tr'],b['tr'])))
    return out
stored={x['process_id']:x['r009'] for x in csv.DictReader(open(F5+'/sens_proc.tsv'),delimiter='\t')}
bysup=collections.defaultdict(list)
for v in M_sup.values(): bysup[(v['body'],v['typ'],v['sup'])].append(v)
mism=collections.Counter(); ok=0
for pid,st0 in stored.items():
    a=M_sup.get(pid)
    if a is None: st='no_evaluable'
    else:
        g=[b for b in bysup[(a['body'],a['typ'],a['sup'])] if b['pid']!=pid and abs((b['d']-a['d']).days)<=45 and sim(a['tr'],b['tr'])>=0.4]
        s=a['amt']+sum(b['amt'] for b in g)
        st='activada' if len(g)>=2 and s>=a['U'] and a['amt']<a['U'] else 'no_activada'
    if st==st0: ok+=1
    else: mism[(st0,st)]+=1
print(f'Paso 0: {ok}/{len(stored)} coinciden; discrepancias {dict(mism)}')
# --- grupos
d=json.load(open(F5+'/sel_f5.json')); SEL=d['sel']
F=[r['pid'] for r in SEL]; CH={r['pid']:r['cadena'] for r in SEL}; AY={r['pid']:r['ayto'] for r in SEL}
G=dict(F=F,M1=sorted({c for r in SEL for c in r['groups']['M1']['ids']}),M1m=sorted({c for r in SEL for c in r['groups']['M1']['en_muestra']}),
       M2=sorted({c for r in SEL for c in r['groups']['M2']['ids']}),base=sorted({c for v in d['base'].values() for c in v}))
ANX={x['process_id'] for x in csv.DictReader(open(F5+'/match_anexo1.tsv'),delimiter='\t') if x['clase']=='exacta'}
G['anx']=sorted(ANX-set(F))
BODY={x['process_id']:x['body_key'] for x in csv.DictReader(open(F5+'/sens_proc.tsv'),delimiter='\t')}
targets=sorted({p for v in G.values() for p in v})
C={p:cands(M_any[p],M_any,False,366) for p in targets if p in M_any}
# --- variantes
V=list(itertools.product((3,2),(45,90,365,'año'),('mismo','cualquiera'),(0.3,0.4,0.5),(False,True)))
def status(p,n,w,sp,s,disc):
    a=(M_sup if sp=='mismo' else M_any).get(p)
    if a is None: return 'no_evaluable',[]
    cs=[(b,dd,si) for b,dd,si in C[p] if si>=s and (sp=='cualquiera' or (b['sup'] is not None and b['sup']==a['sup']))]
    g=[b for b,dd,si in cs if (b['d'].year==a['d'].year if w=='año' else dd<=w)]
    tot=a['amt']+sum(b['amt'] for b in g)
    if not (len(g)>=n-1 and tot>=a['U'] and a['amt']<a['U']): return 'no_activada',g
    if disc:
        months={(a['d'].year,a['d'].month)}|{(b['d'].year,b['d'].month) for b,dd,si in cs if dd<=365}
        if len(months)>=6: return 'descontada',g
    return 'activada',g
name=lambda v: f"n≥{v[0]}|{v[1]}{'d' if v[1]!='año' else ''}|prov:{v[2]}|sim≥{v[3]}|rec:{'desc' if v[4] else 'no'}"
REF=(3,45,'mismo',0.4,False)
out=[]; chains=[]; bodies=[]; fdet=[]
Fset=set(F)
for v in V:
    S={p:status(p,*v) for p in targets}
    row=dict(variante=name(v),original='sí' if v==REF else '')
    for k,ids in G.items():
        a=sum(S[p][0]=='activada' for p in ids); ne=sum(S[p][0]=='no_evaluable' for p in ids); dsc=sum(S[p][0]=='descontada' for p in ids)
        row[f'{k}_act']=a; row[f'{k}_eval']=len(ids)-ne; row[f'{k}_desc']=dsc
    # cadenas
    cc=collections.defaultdict(list)
    for p in F: cc[CH[p]].append(p)
    act_ch=[c for c,ps in cc.items() if any(S[p][0]=='activada' for p in ps)]
    ev_ch=[c for c,ps in cc.items() if any(S[p][0]!='no_evaluable' for p in ps)]
    conc=[c for c in act_ch if any(S[p][0]=='activada' and any(b['pid'] in cc[c] for b in S[p][1]) for p in cc[c])]
    row['cadenas_act']=len(act_ch); row['cadenas_eval']=len(ev_ch); row['cadenas_concordantes']=len(conc)
    row['aytos_F_act']=len({AY[p] for p in F if S[p][0]=='activada'})
    nosup=[p for p in F if p not in M_sup]
    row['F_act_sin_proveedor']=sum(S[p][0]=='activada' for p in nosup)
    # órganos base
    bb=collections.defaultdict(list)
    for p in G['base']: bb[BODY[p]].append(p)
    row['organos_base_con_act']=sum(any(S[p][0]=='activada' for p in ps) for ps in bb.values())
    out.append(row)
    for c,ps in cc.items():
        chains.append(dict(variante=name(v),cadena=c,n=len(ps),activados=sum(S[p][0]=='activada' for p in ps),
            evaluables=sum(S[p][0]!='no_evaluable' for p in ps),concordante='sí' if c in conc else ''))
    for b,ps in bb.items():
        e=[p for p in ps if S[p][0]!='no_evaluable']
        bodies.append(dict(variante=name(v),organo=b,base_n=len(ps),base_eval=len(e),base_act=sum(S[p][0]=='activada' for p in ps),
            F_act=sum(S[p][0]=='activada' for p in F if BODY.get(p)==b),F_n=sum(BODY.get(p)==b for p in F)))
    for p in F:
        st,g=S[p]
        fdet.append(dict(variante=name(v),process_id=p,cadena=CH[p],estado=st,n_grupo=len(g)+1 if st in('activada','descontada') else '',
            ids_grupo=' '.join(sorted(b['pid'] for b in g)) if st in('activada','descontada') else '',
            grupo_en_cadena=sum(b['pid'] in cc[CH[p]] for b in g) if st in('activada','descontada') else ''))
def w(fn,rs):
    with open(F5+'/'+fn,'w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t'); wr.writeheader(); wr.writerows(rs)
w('sens_variantes.tsv',out); w('sens_cadenas.tsv',chains); w('sens_organos.tsv',bodies); w('sens_F_detalle.tsv',fdet)
print('variantes',len(out),'| objetivos',len(targets),'| con candidatos',len(C))
