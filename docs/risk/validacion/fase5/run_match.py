import csv,sys
sys.path.insert(0,sys.argv[1]); from match import *
NIF={}  # masked NIF per row from raw text (scratch only)
out=csv.writer(open(F5+'/match_c27.tsv','w'),delimiter='\t',lineterminator='\n')
out.writerow(['cadena','codigo','ayuntamiento','clase','n_cand','process_id','source','folder_id','title','fecha_db','amt_sin_iva','pagado','ev_codigo','ev_importe','ev_objeto','ev_fecha','ev_nif','is_deleted','supplier_key'])
for x in csv.DictReader(open(F5+'/cuadro27.tsv'),delimiter='\t'):
    cl,c=match(x['ayuntamiento'],x['codigo'],x['objeto'],x['fecha'],float(x['importe_iva']),x.get('nif_mask'))
    if not c: out.writerow([x['cadena'],x['codigo'],x['ayuntamiento'],cl,0]+['']*14); continue
    for y,e in c:
        out.writerow([x['cadena'],x['codigo'],x['ayuntamiento'],cl,len(c),y['process_id'],y['source_id'],y['folder_id'],y['title'][:90],y['date'],y['amt'],y['pay'],e['codigo'],e['importe'],e['objeto'],e['fecha'],e['nif'],y['is_deleted'],y['sk']])
