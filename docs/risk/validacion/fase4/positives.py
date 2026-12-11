import csv,sys,json
V="/Users/andres/Documents/lo publico/docs/risk/validacion/"
REL={'exacta_expediente_organo','muy_probable','muy_probable_variante','muy_probable_sin_expediente'}
pos=[]
def add(h,case,cohort,x,cls,extra):
    pos.append(dict(h=h,case=case,cohort=cohort,pid=x['process_id'],exp=x['expediente'],cls=cls,**extra))
for x in csv.DictReader(open(V+'cohorte_c_ordinarias_fase3.tsv'),delimiter='\t'):
    if not x['process_id'] or x['clase'] not in REL: continue
    d=x['documento']; cats=x['categorias']
    if '1.333' in d and 'fraccionamiento' in cats and x['hallazgo_especifico']=='True':
        add('H1','TCu1333','C',x,x['clase'],dict(cats=cats,spec=x['hallazgo_especifico']))
    for tag,case in [('1.331','TCu1331'),('1.337','TCu1337'),('CCYL_AGI','CCYL_AGI'),('CCYL_DIP','CCYL_DIP')]:
        if tag in d: add('H2',case,'C',x,x['clase'],dict(cats=cats,spec=x['hallazgo_especifico']))
for x in csv.DictReader(open(V+'cohorte_b_cnmc_fase3.tsv'),delimiter='\t'):
    if x['process_id'] and x['clase'] in REL and 'S/0016/21' in x['documento'] and x['process_id'].startswith('placsp_menores'):
        add('H1b','S0016_21','B',x,x['clase'],dict(cats='reparto_menores',spec='True'))
for x in csv.DictReader(open(V+'cohorte_b_cnmc_s0013_19.tsv'),delimiter='\t'):
    if x['process_id'] and x['referencia_documental'].startswith('Anexo 1 n') and x['clase'] in REL:
        add('H3','S0013_19','B',x,x['clase'],dict(cats=x['grupo'],spec='True'))
# exclusion set: every process id in any validation table (all classes) + alternates
excl=set()
import re,glob
for f in glob.glob(V+'*.tsv'):
    for x in csv.DictReader(open(f),delimiter='\t'):
        for k,v in x.items():
            if v: excl.update(re.findall(r'[a-z_]+:[0-9a-f]{12,}',v))
json.dump(dict(pos=pos,excl=sorted(excl)),open(sys.argv[1],'w'))
from collections import Counter
print(Counter((p['h'],p['case'],p['cls']) for p in pos)); print('excl',len(excl))
