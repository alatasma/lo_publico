import csv,json,re,unicodedata
S='/private/tmp/claude-501/-Users-andres-Documents-atomic/2ccc477d-4697-4f70-be77-4686d5d3c3ef/scratchpad/'
def norm(s): return re.sub(r'[^A-Z0-9 ]',' ',unicodedata.normalize('NFKD',s.upper()).encode('ascii','ignore').decode())
LEGAL=r'\b(S ?A ?U?|S ?L ?U?|SOCIEDAD ANONIMA|SOCIEDAD LIMITADA|SLU|SAU|SL|SA|UTE)\b'
def toks(f):
    T=set()
    for x in csv.DictReader(open(f)):
        for part in re.split(r'[;/]|\(\d+%\)',(x['participantes'] or '')+';'+(x['adjudicataria'] or '')):
            t=re.sub(LEGAL,' ',norm(part)); t=re.sub(r'\s+',' ',t).strip()
            if len(t)>=4: T.add(t)
    return T
T={'S0013_19':toks(S+'cnmc_0013/tenders.csv'),'S0016_21':toks(S+'bexp_cnmc/s0016_21_suministro_alimentos.csv')}
SUP={}
for x in csv.DictReader(open('b2_sup.tsv'),delimiter='\t'): SUP[x['process_id']]=norm(x['names'])
def sanctioned(case,pid):
    n=' '+re.sub(r'\s+',' ',SUP.get(pid,''))+' '
    return any(' '+t+' ' in n for t in T[case])
