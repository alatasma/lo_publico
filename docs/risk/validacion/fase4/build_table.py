# Construye la tabla de positivos y controles de la fase 4 (solo identificadores internos y puntuaciones)
import json,csv,collections,sys
csv.field_size_limit(10**8)
P={p['pid']:p for p in json.load(open('pos.json'))['pos']}
SEL=json.load(open('sel_final.json'))
SC={x['process_id']:x for x in csv.DictReader(open('scores.tsv'),delimiter='\t')}
SG=collections.defaultdict(dict)
for x in csv.DictReader(open('signals.tsv'),delimiter='\t'): SG[x['process_id']][x['indicator']]=x['status']
SUP={x['process_id'] for x in csv.DictReader(open('b2_sup.tsv'),delimiter='\t') if x['names'].strip(' |')}
IND=['R001','R002','R003','R004','R005','R006','R007','R008','R009','R010']
w=csv.writer(open(sys.argv[1],'w'),delimiter='\t',lineterminator='\n')
w.writerow(['hipotesis','caso','rol','grupo','positivo_ref','process_id','nivel_relajacion','orden_control','clase_correspondencia','categorias','hallazgo_especifico','b2_adjudicatario_registrado','calculable','irc','families_evaluable','signals_activated','signals_not_evaluable','coverage']+IND)
def sc(pid):
    s=SC.get(pid)
    if not s: return ['sin_puntuacion','','','','','']
    return [s['calculable'],s['irc'],s['families_evaluable'],s['signals_activated'],s['signals_not_evaluable'],s['coverage']]
for r in SEL:
    p=P[r['pid']]
    w.writerow([r['h'],r['case'],'positivo','',r['pid'],r['pid'],'','',p['cls'],p['cats'],p['spec'],'']+sc(r['pid'])+[SG[r['pid']].get(i,'') for i in IND])
    for g,v in sorted(r['groups'].items()):
        if not v['ids']:
            w.writerow([r['h'],r['case'],'sin_controles',g,r['pid'],'',v['L'] if v['L'] is not None else 'ninguno','','','','',''] + ['']*6 + ['']*10)
        for k,c in enumerate(v['ids'],1):
            w.writerow([r['h'],r['case'],'control',g,r['pid'],c,v['L'],k,'','','',('si' if c in SUP else 'no') if g=='B2' else '']+sc(c)+[SG[c].get(i,'') for i in IND])
