# Extrae el texto del informe del Consejo de Cuentas (Acuerdo 123/2025) página a página, con separadores "=====PAGE n=====".
# Reproduce byte a byte el texto usado en la fase 5 (pypdf 7.3.1). Uso: python3 extrae_texto_pdf.py <informe.pdf> <salida.txt>
# La salida contiene el informe completo, que incluye nombres; no debe copiarse al proyecto.
import sys,pypdf
r=pypdf.PdfReader(sys.argv[1])
open(sys.argv[2],'w',encoding='utf-8').write(''.join(f"\n=====PAGE {i}=====\n{p.extract_text() or ''}" for i,p in enumerate(r.pages,1)))
