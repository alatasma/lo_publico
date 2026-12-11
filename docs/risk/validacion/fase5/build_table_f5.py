# Tablas anonimizadas de la fase 5 (solo ids internos, sin NIF, proveedores ni títulos). Uso: python3 build_table_f5.py <dir_f5> <dir_salida>
import csv,json,sys,collections
csv.field_size_limit(10**8)
F5,OUT=sys.argv[1],sys.argv[2]
d=json.load(open(F5+'/sel_f5.json')); SEL=d['sel']
SC={x['process_id']:x for x in csv.DictReader(open(F5+'/scores_f5.tsv'),delimiter='\t')}
SG=collections.defaultdict(dict)
for x in csv.DictReader(open(F5+'/signals_f5.tsv'),delimiter='\t'): SG[x['process_id']][x['indicator']]=x['status']
IND=['R001','R002','R003','R004','R005','R006','R007','R008','R009','R010']
ANX={x['process_id'] for x in csv.DictReader(open(F5+'/match_anexo1.tsv'),delimiter='\t') if x['clase']=='exacta'}
role=collections.defaultdict(set); info={}
for r in SEL:
    role[r['pid']].add('F'); info[r['pid']]=(r['cadena'],r['ayto'],r['codigo'])
    for g in ('M1','M2'):
        for c in r['groups'][g]['ids']: role[c].add(f"{g}[{r['cadena']}/L{r['groups'][g]['L']}]")
for b,ids in d['base'].items():
    for c in ids: role[c].add('base')
for c in ANX:
    if 'F' not in role[c]: role[c].add('anexo1')
with open(OUT+'/fase5_positivos_controles.tsv','w',newline='') as f:
    w=csv.writer(f,delimiter='\t')
    w.writerow(['process_id','roles','cadena_F','ayuntamiento_F','codigo_F','calculable','irc','families_evaluable','signals_not_evaluable']+IND)
    for p in sorted(role):
        s=SC.get(p,{}); ci=info.get(p,('','',''))
        w.writerow([p,' '.join(sorted(role[p])),*ci,s.get('calculable',''),s.get('irc',''),s.get('families_evaluable',''),s.get('signals_not_evaluable','')]+[SG[p].get(i,'') for i in IND])
keep=['cadena','codigo','ayuntamiento','clase','n_cand','process_id','source','folder_id','fecha_db','amt_sin_iva','pagado','ev_codigo','ev_importe','ev_objeto','ev_fecha','ev_nif','is_deleted']
with open(OUT+'/fase5_correspondencia_cuadro27.tsv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=keep,delimiter='\t',extrasaction='ignore'); w.writeheader()
    for x in csv.DictReader(open(F5+'/match_c27.tsv'),delimiter='\t'): w.writerow(x)
k2=['ayuntamiento','n_auditoria','referencia','tipo','fecha','importe_iva','objeto']
with open(OUT+'/anexo1_sin_nif.tsv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=k2,delimiter='\t',extrasaction='ignore'); w.writeheader()
    for x in csv.DictReader(open(F5+'/anexo1.tsv'),delimiter='\t'): w.writerow(x)
print('ok',len(role))
