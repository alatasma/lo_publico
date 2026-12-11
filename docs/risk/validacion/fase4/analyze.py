import json,csv,pickle,statistics as st,collections,math,sys
csv.field_size_limit(10**8)
U=pickle.load(open('univ.pkl','rb'))
P={p['pid']:p for p in json.load(open('pos.json'))['pos']}
SEL=json.load(open('sel_final.json'))
SC={x['process_id']:x for x in csv.DictReader(open('scores.tsv'),delimiter='\t')}
SG=collections.defaultdict(dict)
for x in csv.DictReader(open('signals.tsv'),delimiter='\t'): SG[x['process_id']][x['indicator']]=x
IND=['R001','R002','R003','R004','R005','R006','R007','R008','R009','R010']
def irc(p):
    s=SC.get(p); 
    if not s or s['calculable']!='t' or s['irc']=='': return None
    return float(s['irc'])
def q(v,f):
    v=sorted(v); n=len(v)
    if not n: return None
    k=(n-1)*f; a=math.floor(k); b=math.ceil(k); return v[a]+(v[b]-v[a])*(k-a)
def desc(ids,label):
    v=[irc(i) for i in ids]; calc=[x for x in v if x is not None]
    n=len(ids); m=len(calc)
    if not m: return f"{label}: n={n}, calculables=0"
    fe=[int(SC[i]['families_evaluable']) for i in ids if i in SC and SC[i]['families_evaluable']]
    ne=[int(SC[i]['signals_not_evaluable']) for i in ids if i in SC and SC[i]['signals_not_evaluable']]
    return (f"{label}: n={n} calc={m} med={q(calc,.5):.1f} media={st.mean(calc):.1f} IQR=[{q(calc,.25):.1f},{q(calc,.75):.1f}] max={max(calc):.1f} >0={sum(1 for x in calc if x>0)}/{m} ({100*sum(1 for x in calc if x>0)/m:.0f}%) "
            f"fam_eval med={st.median(fe) if fe else '-'} (dist {dict(sorted(collections.Counter(fe).items()))}) no_eval/10 media={st.mean(ne):.1f}")
def ind(ids,label,inds=IND):
    out=[]
    for r in inds:
        a=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='activada')
        ne=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='no_evaluable')
        out.append(f"{r}:act {a}/{len(ids)} ne {ne}")
    return label+": "+" | ".join(out)
def ofs(ids):
    v=[U[i][10] for i in ids if i in U and U[i][10] is not None]
    return f"ofertas med={st.median(v) if v else '-'} IQR=[{q(v,.25)},{q(v,.75)}] n={len(v)} unica={sum(1 for x in v if x==1)}" if v else "ofertas: sin datos"
def deleted(ids): return f"eliminados_feed={sum(1 for i in ids if i in U and U[i][13])}/{len(ids)}"
def block(h,case=None,filt=None,label=''):
    rows=[r for r in SEL if r['h']==h and (case is None or r['case']==case) and (filt is None or filt(r))]
    pos=[r['pid'] for r in rows]
    print(f"\n### {h} {case or ''} {label} — positivos {len(pos)}")
    print(desc(pos,'  POS')); print('  ',ofs(pos),deleted(pos))
    print(ind(pos,'  POS'))
    groups=sorted({g for r in rows for g in r['groups']})
    for g in groups:
        ids=[c for r in rows for c in r['groups'][g]['ids']]
        uniq=sorted(set(ids))
        sin=sum(1 for r in rows if not r['groups'][g]['ids'])
        lv=collections.Counter(r['groups'][g]['L'] for r in rows)
        print(f"  [{g}] controles {len(ids)} (únicos {len(uniq)}), positivos sin controles {sin}, niveles {dict(lv)}")
        print(desc(uniq,f'  {g}')); print('  ',ofs(uniq),deleted(uniq))
        print(ind(uniq,f'  {g}'))
        # matched comparison
        d=[];gt=lt=eq=0
        for r in rows:
            c=[irc(x) for x in r['groups'][g]['ids']]; c=[x for x in c if x is not None]; p=irc(r['pid'])
            if p is None or not c: continue
            mc=st.median(c); d.append(p-mc); gt+=p>mc; lt+=p<mc; eq+=p==mc
        if d: print(f"  [{g}] pareado: n={len(d)} dif.mediana(pos-med.ctrl) med={st.median(d):.1f} media={st.mean(d):.1f}; pos>ctrl {gt}, =, {eq}, < {lt}")
        # match diffs
        ar=[];yd=[];pd=0;bd=0;n=0
        for r in rows:
            pu=U.get(r['pid'])
            for c in r['groups'][g]['ids']:
                cu=U[c]; n+=1
                if pu[8] and cu[8]: ar.append(cu[8]/pu[8])
                yd.append(abs(cu[9]-pu[9])); pd+=cu[4]!=pu[4]; bd+=cu[1]!=pu[1]
        if n: print(f"  [{g}] emparejamiento: ratio importe ctrl/pos med={st.median(ar):.2f} IQR=[{q(ar,.25):.2f},{q(ar,.75):.2f}]; |Δaño| {dict(collections.Counter(yd))}; proc distinto {pd}/{n}; órgano distinto {bd}/{n}")
    return rows
if __name__=='__main__':
    for args in eval(sys.argv[1]): block(*args)
