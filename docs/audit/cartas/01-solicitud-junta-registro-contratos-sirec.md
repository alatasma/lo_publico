# BORRADOR — Solicitud de acceso autorizado y reutilización de datos del Registro de Contratos y de la Plataforma de Contratación (SiREC)

> Borrador para revisión jurídica antes del envío. Los campos entre [corchetes] los completa la entidad solicitante.
> Canal recomendado: registro electrónico de la Junta de Andalucía, dirigido a la unidad indicada, con copia al
> buzón de datos abiertos (formulario `https://www.juntadeandalucia.es/datosabiertos/portal/contacto/consultas.html`).
> Si la Administración lo prefiere, puede tramitarse como solicitud de acceso a información pública (Ley 1/2014, de 24
> de junio, de Transparencia Pública de Andalucía, art. 24 y ss.) y, en lo que corresponda, de reutilización (Ley 37/2007).

**A:** Dirección General de Contratación — Consejería de Economía, Hacienda y Fondos Europeos de la Junta de Andalucía
(o la unidad que resulte competente para el Registro de Contratos y la Plataforma de Contratación de la Junta de Andalucía).

**De:** [Nombre de la entidad / persona responsable], [NIF], [domicilio a efectos de notificaciones], [correo electrónico].

**Asunto:** Solicitud de acceso a datos estructurados del Registro de Contratos de la Junta de Andalucía y del
sistema de perfiles de contratante (SiREC) para su reutilización en un proyecto de transparencia de código abierto.

---

[Nombre de la entidad] desarrolla **LO PÚBLICO**, una infraestructura de código abierto (licencia Apache-2.0) para
consultar y analizar la contratación pública con datos verificables y trazables hasta su fuente oficial.

En su primera fase hemos integrado los datos que la Junta de Andalucía publica en abierto:
- "Contratación menor publicada en la Plataforma de Contratación de la Junta de Andalucía" (2018–2026, CC BY 4.0);
- "Licitaciones publicadas" (2018–2023, CC BY 4.0);
- la información de la Plataforma de la Junta agregada en la Plataforma de Contratación del Sector Público.

Al documentar la cobertura hemos identificado información de interés público que no está disponible como conjunto de datos abierto:

1. **Registro de Contratos** (contratos inscritos): fechas de adjudicación y formalización, importes, contratistas,
   **modificaciones, prórrogas** y resoluciones. Hemos constatado que el buscador público
   (`/haciendayadministracionpublica/apl/rc-front-publico/buscador-contratos`) ofrece esta información, pero no existe exportación.
2. **Expedientes de la Plataforma de Contratación (SiREC)**, incluidos los anteriores a 2018. La fecha de adjudicación
   **no figura** en los conjuntos abiertos actuales ni en la agregación estatal.

No hemos realizado extracciones masivas de estos buscadores. Por respeto a los servicios y a las condiciones de uso del portal,
solo hemos hecho consultas puntuales de verificación.

**SOLICITAMOS:**

1. Que se facilite, o se publique como conjunto de datos abierto, una **exportación periódica** (preferiblemente
   CSV/JSON/XML) del Registro de Contratos y de los expedientes de la Plataforma de Contratación, con el **histórico
   disponible**, incluyendo como mínimo:
   - identificador del expediente y nº de inscripción;
   - órgano de contratación (con código DIR3);
   - tipo de contrato y procedimiento;
   - CPV;
   - importes de licitación, de adjudicación y valor estimado;
   - fechas de publicación, adjudicación, formalización e inscripción;
   - contratistas (NIF y denominación de personas jurídicas);
   - lotes;
   - modificaciones y prórrogas (fecha, importe, plazo);
   - estado.
2. Alternativamente, una **autorización expresa** para acceder de forma automatizada a los servicios que usan los buscadores
   públicos, con las condiciones técnicas que la Administración establezca (frecuencia, franjas horarias, volumen,
   identificación del cliente).
3. Que se indiquen las **condiciones de reutilización** aplicables (preferiblemente CC BY 4.0, como en el resto del portal
   de datos abiertos) y, en su caso, las **medidas de protección de datos personales** que deban aplicarse.

**COMPROMISOS DE LA ENTIDAD SOLICITANTE:**
- Citar la fuente y la fecha de extracción en cualquier reutilización.
- No desnaturalizar la información.
- No incorporar ni redistribuir datos identificativos de personas físicas (DNI/NIE). Aplicamos seudonimización
  con clave y minimización en todas las capas derivadas.
- No redistribuir los datos obtenidos mediante esta autorización sin respetar las condiciones que se fijen.
- Respetar los límites técnicos de acceso que se indiquen.
- Facilitar a la Junta, si lo desea, los informes de calidad de datos que elaboremos (incoherencias de fechas,
  identificadores, importes), que pueden ser útiles para mejorar la publicación.

Quedamos a su disposición para cualquier aclaración y para concretar el formato o las condiciones.

En [lugar], a [fecha].

[Firma]
