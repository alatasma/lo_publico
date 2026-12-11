import csv,sys,pickle
csv.field_size_limit(10**8)
keep={'placsp_licitaciones':range(2012,2024),'placsp_menores':set(range(2013,2020))|set(range(2020,2024)),'placsp_agregacion':range(2012,2024),'junta_licitaciones':range(2012,2024)}
LEV={'1':'E','6':'E','9':'E','2':'A','7':'A','10':'A','3':'L','8':'L','11':'L'}
rows={}
NL={}
for i,l in enumerate(open('lev_by_name.tsv')):
    if i: k,b=l.rstrip('\n').split('\t'); NL[k]=b

n=0
with open('univ.tsv') as f:
    r=csv.reader(f,delimiter='\t'); h=next(r); ix={k:i for i,k in enumerate(h)}
    for x in r:
        n+=1
        src=x[ix['source_id']]; yr=x[ix['yr']]
        if not yr: continue
        yr=int(yr)
        if yr not in keep[src]: continue
        bt=x[ix['btype']]; d3=(x[ix['dir3']] or '').strip().upper()
        lev=LEV.get(bt) or LEV.get(NL.get(x[ix['body_key']],'')) or ({'E':'E','A':'A','L':'L'}.get(d3[:1]) if d3 else None)
        amt=x[ix['amt']]; amt=float(amt) if amt else None
        if amt is None or amt<=1:
            b=x[ix['bud']]; amt=float(b) if b else None
        ofs=x[ix['ofs']]
        rows[x[0]]=(src,x[ix['body_key']],lev,x[ix['ctype']],x[ix['proc']],x[ix['urg']],x[ix['minor']],x[ix['cpv2']],amt,yr,int(ofs) if ofs else None,x[ix['folder_id']],x[ix['title']],x[ix['is_deleted']]=='t')
print(n,len(rows))
pickle.dump(rows,open('univ.pkl','wb'),protocol=5)
