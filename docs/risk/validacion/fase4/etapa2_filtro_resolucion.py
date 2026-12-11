# Código literal ejecutado en línea durante la fase 4 (2026-12-09 21:49:27 UTC; requiere sanction.py, b2_sup.tsv y sel_stage1.json), recuperado del registro de la sesión el 2026-12-10.
# No estaba guardado como script; se conserva sin cambios para documentar la reproducción. Ejecutar en el directorio de trabajo.
import json,collections
from sanction import *
s=json.load(open('sel_stage1.json'))
st=collections.Counter(); low=[]
for r in s:
  if 'groups' not in r or 'B2' not in r['groups']: continue
  g=r['groups']['B2']; ok=[c for c in g['ids'] if not sanctioned(r['case'],c)]
  nos=[c for c in g['ids'] if c not in SUP]
  st[(r['case'],len(g['ids']),len(ok)>=3)]+=1
  g['ids_ok']=ok[:5]; g['n_pool']=len(g['ids']); g['n_sanc']=len(g['ids'])-len(ok); g['n_nosup_sel']=sum(1 for c in ok[:5] if c not in SUP)
  if len(ok)<3: low.append(r['pid'])
print(st); print('low',low)
print(collections.Counter((r['case'],r['groups']['B2']['n_sanc']) for r in s if 'groups' in r and 'B2' in r['groups']).most_common(10))
print(sum(r['groups']['B2']['n_nosup_sel'] for r in s if 'groups' in r and 'B2' in r['groups']))
json.dump(s,open('sel_stage2.json','w'))
