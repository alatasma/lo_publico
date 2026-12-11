import csv,sys,collections
sys.path.insert(0,sys.argv[1]); from match import *
out=csv.writer(open(F5+'/match_anexo1.tsv','w'),delimiter='\t',lineterminator='\n')
out.writerow(['ayuntamiento','n_auditoria','referencia','clase','n_cand','process_id'])
cnt=collections.Counter()
for x in csv.DictReader(open(F5+'/anexo1.tsv'),delimiter='\t'):
    v=num(x['importe_iva'])
    cl,c=match(x['ayuntamiento'],x['referencia'],x['objeto'],x['fecha'],v,'')
    cnt[(x['ayuntamiento'],cl)]+=1
    if not c: out.writerow([x['ayuntamiento'],x['n_auditoria'],x['referencia'],cl,0,'']); continue
    for y,e in c: out.writerow([x['ayuntamiento'],x['n_auditoria'],x['referencia'],cl,len(c),y['process_id']])
for k,v in sorted(cnt.items()): print(v,k)
