# Código literal ejecutado en línea durante la fase 4 (2026-12-09 21:49:36 UTC; requiere sel_stage2.json; escribe sel_final.json y score_ids.txt), recuperado del registro de la sesión el 2026-12-10.
# No estaba guardado como script; se conserva sin cambios para documentar la reproducción. Ejecutar en el directorio de trabajo.
import json
s=json.load(open('sel_stage2.json'))
fin=[]
for r in s:
  if 'groups' not in r: continue
  G={}
  for g,v in r['groups'].items():
    ids=v.get('ids_ok',v['ids'])[:5]
    G[g]=dict(L=v['L'] if len(ids)>=3 else None,ids=ids if len(ids)>=3 else [],found=len(ids),**({k:v[k] for k in ('n_pool','n_sanc') if k in v}))
  fin.append(dict(pid=r['pid'],h=r['h'],case=r['case'],groups=G))
json.dump(fin,open('sel_final.json','w'),indent=0,sort_keys=True)
ids=sorted({r['pid'] for r in fin}|{c for r in fin for g in r['groups'].values() for c in g['ids']})
open('score_ids.txt','w').write('\n'.join(ids)); print(len(fin),len(ids))
