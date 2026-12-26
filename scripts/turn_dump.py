#!/usr/bin/env python3.11
"""dump.py <occasion> [maxlen]: numbered reception rows."""
import sys,json,re,sqlite3
from pathlib import Path
L=Path.home()/'lectern'; sys.path[:0]=[str(L/'src'),str(Path.home()/'reception-corpus/src')]
import rcl, turn_pull as tp
con=sqlite3.connect(tp.DB)
def clean(t):
    t=re.sub(r'\(\((.*?)\)\)','',t); t=t.replace('*','').replace('_','')
    return re.sub(r'\s+([,.;:])',r'\1',re.sub(r'\s+',' ',t)).strip()
def body(src,t):
    if src!='catena': return clean(t)
    i=t.find(' — '); return clean(t[i+3:]) if i>0 else clean(t)
def head(t):
    m=re.match(r'(Allusion|Quotation|Echo|Typology|Figural)[^:]*? of [^:]*(?::\d[\d\u2013\-, :]*)?',t)
    if m: return m.group(0).strip(' :,')
    m=re.match(r'(?:Quoted|Alluded to|Echoed|Taken up|Cited|Prefigures|[A-Z][a-z]+(?: to)?) (?:at|in|by) ([^:]*:[\d\u2013\-, ]+)',t)
    return 'taken up at '+m.group(1).strip(' ,') if m else ''
def rowsfor(keys):
    seen={}
    for k in keys:
        for b,c,lo,hi in rcl.chapter_query_spans(k):
            for r in con.execute("select id,chapter,v_start,v_end,source,author,tradition,work,text from reception where book=? and chapter=? and v_start<=? and v_end>=? and length(coalesce(text,''))>0 order by v_start",(b,c,hi,lo)): seen[r[0]]=r
    return list(seen.values())
if __name__=='__main__':
    occ=sys.argv[1]; mx=int(sys.argv[2]) if len(sys.argv)>2 else 420
    d=json.loads((L/f'data/build/{occ}.json').read_text())
    for t in d['tracks'].values():
        for r in t['readings']:
            ks=tp.all_spans(occ,r['refKey']); rs=rowsfor(ks)
            print(f"\n## {r['role']} {r['ref']} {ks}")
            if r['role']=='second': continue
            for x in rs:
                src={'glossa-ordinaria':'G','wesley-notes':'W','catena':'C','catena-aurea':'A'}[x[4]]
                if r['role']=='psalm' and src in 'CA': continue
                if src=='C' and 'high' not in x[7]: continue
                b=body(x[4],x[8]); 
                if len(b)<35: continue
                m=mx if src in 'GW' else mx*3//4
                print(f"[{x[0]} {src} {x[1]}:{x[2]}{' '+x[5] if src=='A' else ''}{' <'+head(x[8])+'>' if src=='C' else ''}] {b[:m]}{'…' if len(b)>m else ''}")
