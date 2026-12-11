import json,csv,collections,statistics as st,math,sys
csv.field_size_limit(10**8)
F5=sys.argv[1]
d=json.load(open(F5+'/sel_f5.json')); SEL=d['sel']
SC={x['process_id']:x for x in csv.DictReader(open(F5+'/scores_f5.tsv'),delimiter='\t')}
SG=collections.defaultdict(dict)
for x in csv.DictReader(open(F5+'/signals_f5.tsv'),delimiter='\t'): SG[x['process_id']][x['indicator']]=x
MU={x['process_id']:x for x in csv.DictReader(open(F5+'/muni.tsv'),delimiter='\t')}
IND=['R001','R002','R003','R004','R005','R006','R007','R008','R009','R010']
def irc(p):
    s=SC.get(p)
    return float(s['irc']) if s and s['calculable']=='t' and s['irc'] else None
def q(v,f):
    v=sorted(v); n=len(v); k=(n-1)*f; a=math.floor(k); b=math.ceil(k); return v[a]+(v[b]-v[a])*(k-a)
def st_(ids,r):
    a=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='activada'); ne=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='no_evaluable')
    return a,len(ids)-ne,ne
def desc(ids,label):
    ids=list(ids); v=[x for x in (irc(i) for i in ids) if x is not None]
    fe=collections.Counter(SC[i]['families_evaluable'] for i in ids if i in SC)
    ne=[int(SC[i]['signals_not_evaluable']) for i in ids if i in SC]
    r9=st_(ids,'R009'); r4=st_(ids,'R004')
    s=f"{label}: n={len(ids)} calc={len(v)}"
    if v: s+=f" IRC>0 {sum(x>0 for x in v)}/{len(v)} ({100*sum(x>0 for x in v)/len(v):.0f}%) med={q(v,.5):.1f} media={st.mean(v):.1f} IQR=[{q(v,.25):.1f},{q(v,.75):.1f}] max={max(v):.1f}"
    s+=f" | R009 act {r9[0]}/{r9[1]} eval (ne {r9[2]}) | R004 act {r4[0]}/{r4[1]} eval (ne {r4[2]}) | no_eval media={st.mean(ne):.1f} | fam_eval {dict(sorted(fe.items()))}"
    return s
pos=[r['pid'] for r in SEL]
m1=sorted({c for r in SEL for c in r['groups']['M1']['ids']}); m2=sorted({c for r in SEL for c in r['groups']['M2']['ids']})
m1s=sorted({c for r in SEL for c in r['groups']['M1']['en_muestra']})
base=sorted({c for v in d['base'].values() for c in v})
Fset=set(pos)
anx=sorted(set(d['m1_muestra_total'])-Fset)
print(desc(pos,'F positivos')); print(desc(m1,'M1')); print(desc(m1s,'M1-muestra')); print(desc(m2,'M2')); print(desc(base,'Base órganos (todos menores 2023 no F)')); print(desc(anx,'Anexo1 exactos no F'))
print('\n# por ayuntamiento (F | M1 | base)')
by=collections.defaultdict(list)
for r in SEL: by[r['ayto']].append(r)
for a,rs in by.items():
    p=[r['pid'] for r in rs]; c1=sorted({c for r in rs for c in r['groups']['M1']['ids']}); c2=sorted({c for r in rs for c in r['groups']['M2']['ids']})
    b=sorted({c for r in rs for c in d['base'].get(MU[r['pid']]['body_key'],[])})
    print('##',a); print(' ',desc(p,'F')); print(' ',desc(c1,'M1')); print(' ',desc(c2,'M2')); print(' ',desc(b,'base'))
print('\n# por cadena')
ch=collections.defaultdict(list)
for r in SEL: ch[r['cadena']].append(r)
for c,rs in ch.items():
    p=[r['pid'] for r in rs]
    st9=[SG[i].get('R009',{}).get('status','-')[:6] for i in p]; st4=[SG[i].get('R004',{}).get('status','-')[:6] for i in p]
    print(c,len(p),'IRC',[irc(i) for i in p],'R009',collections.Counter(st9),'R004',collections.Counter(st4),'M1 R009',st_(sorted({x for r in rs for x in r['groups']['M1']['ids']}),'R009'))
print('\n# pareado')
for g in ('M1','M2'):
    gt=eq=lt=0
    for r in SEL:
        c=[x for x in (irc(i) for i in r['groups'][g]['ids']) if x is not None]; p=irc(r['pid'])
        if p is None or not c: continue
        m=st.median(c); gt+=p>m; eq+=p==m; lt+=p<m
    print(g,'pos>ctrl',gt,'=',eq,'<',lt)
    # chain-level: chain any R009 vs controls any
print('\n# indicadores no evaluables (F, M1, M2, base)')
for r in IND: print(r,[st_(x,r) for x in (pos,m1,m2,base)])
