# Comprobación de equivalencia por contenido (independiente del orden accidental de claves o filas).
# Uso: python3 verifica_contenido.py <fichero_a> [<fichero_b>]
#   - JSON: forma canónica = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).
#           Las listas conservan su orden (en estos materiales son listas ordenadas por diseño).
#   - TSV/CSV/TXT: cabecera + multiconjunto de filas restantes ordenadas.
# Con un fichero imprime su SHA-256 canónica; con dos, ambas e indica si son equivalentes.
import hashlib,json,sys
def canon(p):
    if p.endswith('.json'):
        return json.dumps(json.load(open(p,encoding='utf-8')),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    L=open(p,encoding='utf-8').read().splitlines()
    return '\n'.join(L[:1]+sorted(L[1:])).encode('utf-8')
h=[hashlib.sha256(canon(p)).hexdigest() for p in sys.argv[1:]]
for p,x in zip(sys.argv[1:],h): print(f'{x}  {p}  (canónica)')
if len(h)==2:
    print('EQUIVALENTES por contenido' if h[0]==h[1] else 'DISTINTOS por contenido'); sys.exit(0 if h[0]==h[1] else 1)
