import re,sys,csv
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
start=[i for i,l in enumerate(L) if l.startswith('Anexo 1. Contratos Fiscalizados') ][-1]
end=[i for i,l in enumerate(L) if i>start and re.match(r'^\s*(ALEGACIONES|o Art[ií]culo 99)',l)]
end=end[0] if end else len(L)
skip=re.compile(r'^(Cód\. Validación|Verificación:|Documento firmado|CONSEJO DE CUENTAS|Fiscalización de los contratos|=====PAGE|\s*\d+\s*$|N\.” N|\s*$)')
ayto=None; rows=[]; cur=None
for l in L[start:end]:
    m=re.match(r'^Anexo n\.º 1\.(\d+)\.\s+(.*?)\s*$',l)
    if m: 
        if cur: rows.append(cur); cur=None
        ayto=m.group(2); continue
    if skip.match(l): continue
    m=re.match(r'^(\d{1,3}) (\S+)\s*(.*)$',l)
    if m and ayto and (cur is None or cur['ayto']!=ayto or (cur['n']<int(m.group(1))<=cur['n']+5 and re.search(r'\d',m.group(2)))):
        if cur: rows.append(cur)
        cur=dict(ayto=ayto,n=int(m.group(1)),ref=m.group(2),txt=m.group(3)); continue
    if cur: cur['txt']+=' '+l.strip()
if cur: rows.append(cur)
out=csv.writer(open(sys.argv[2],'w'),delimiter='\t',lineterminator='\n')
out.writerow(['ayuntamiento','n_auditoria','referencia','tipo','fecha','importe_iva','objeto','nif_mask'])
for r in rows:
    t=r['txt']
    amt=re.findall(r'(\d{1,3}(?:\.\d{3})*,\d{1,2})\s*$',t.strip())
    tipo=re.findall(r'\b(Suministros?|Servicios?|Obras|Privados?|Patrimonial|Administrativo especial|Otros)\b',t)
    fecha=re.findall(r'\b(\d{2}/\d{2}/\d{4})\b',t)
    nif=re.findall(r'\*{3}\S+?\*{2}',t)
    obj=re.split(r'\s(Suministros?|Servicios?|Obras|Privados?)\s',t)[0]
    out.writerow([r['ayto'],r['n'],r['ref'],tipo[-1] if tipo else '',fecha[0] if fecha else '',amt[0] if amt else '',obj.strip()[:200],nif[0] if nif else ''])
import collections; print(len(rows)); print(collections.Counter(r['ayto'] for r in rows))
