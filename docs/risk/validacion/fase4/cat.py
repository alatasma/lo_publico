from analyze import *
CATS=['concurrencia','publicidad','criterios_adjudicacion','ejecucion','justificacion_procedimiento','modificaciones','control_interno','pagos/otros']
def rate(ids,r):
    a=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='activada'); ne=sum(1 for i in ids if SG[i].get(r,{}).get('status')=='no_evaluable')
    ev=len(ids)-ne; return f"{a}/{ev}"
def gt0(ids):
    v=[irc(i) for i in ids]; v=[x for x in v if x is not None]; return f"{sum(1 for x in v if x>0)}/{len(v)}", (f"{st.median(v):.1f}" if v else '-'), (f"{st.mean(v):.1f}" if v else '-')
print("cat | casos | nPos | IRC>0 pos | C1 | C2 | R001 act/eval pos | C1 | C2 | R008 pos|C1|C2 | R006 pos|C1|C2")
for c in CATS:
    rows=[r for r in SEL if r['h']=='H2' and c in P[r['pid']]['cats'].split(',') and P[r['pid']]['spec']=='True']
    pos=[r['pid'] for r in rows]; c1=sorted({x for r in rows for x in r['groups']['C1']['ids']}); c2=sorted({x for r in rows for x in r['groups']['C2']['ids']})
    cases=collections.Counter(r['case'] for r in rows)
    print(c,'|',dict(cases),'|',len(pos),'|',gt0(pos)[0],'|',gt0(c1)[0],'|',gt0(c2)[0],'|',rate(pos,'R001'),'|',rate(c1,'R001'),'|',rate(c2,'R001'),'|',rate(pos,'R008'),rate(c1,'R008'),rate(c2,'R008'),'|',rate(pos,'R006'),rate(c1,'R006'),rate(c2,'R006'))
gen=[r for r in SEL if r['h']=='H2' and P[r['pid']]['spec']!='True']
for r in gen: print('GENERAL',r['case'],P[r['pid']]['exp'],P[r['pid']]['cats'],irc(r['pid']),[irc(x) for x in r['groups']['C1']['ids']],[irc(x) for x in r['groups']['C2']['ids']])
# per-case R001/R008 rates among evaluable
for case in ['TCu1331','TCu1337','CCYL_AGI','CCYL_DIP']:
    rows=[r for r in SEL if r['h']=='H2' and r['case']==case]
    pos=[r['pid'] for r in rows]; c1=sorted({x for r in rows for x in r['groups']['C1']['ids']}); c2=sorted({x for r in rows for x in r['groups']['C2']['ids']})
    print(case,'R001',rate(pos,'R001'),rate(c1,'R001'),rate(c2,'R001'),'R008',rate(pos,'R008'),rate(c1,'R008'),rate(c2,'R008'),'R006',rate(pos,'R006'),rate(c1,'R006'),rate(c2,'R006'))
