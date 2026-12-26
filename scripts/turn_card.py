#!/usr/bin/env python3.11
"""Turn card builder: w(row_id, 'start>>end', ...) pulls a VERBATIM excerpt from the reception store and
refuses anything not in the row or off the passage. Use: from turn_card import *; card(...). Ids: turn_dump.py.
The card _note stamps an authoring date: update it."""
import sys,json,re,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import turn_dump as D, turn_pull as tp
OUT=Path.home()/'lectern/corpus/turn'
def w(i,*ex):
    r=D.con.execute("select id,chapter,v_start,v_end,source,author,tradition,work,text from reception where id=?",(i,)).fetchone()
    b=D.body(r[4],r[8]); parts=[]
    for e in (ex or (b,)):
        if '>>' in e:
            a,z=e.split('>>'); assert b.count(a)>=1,(i,'START',a,b[:300])
            s=b.index(a) if a else 0
            if z: 
                assert z in b[s:],(i,'END',z); t=b.index(z,s)+len(z)
            else: t=len(b)
            parts.append(b[s:t])
        else:
            assert e in b,(i,'NOTFOUND',e,b[:300]); parts.append(e)
    q=' ... '.join(p.strip() for p in parts)
    src=r[4]; o={"author":r[5],"tradition":r[6],"work":r[7],"mode":"text","reading":q}
    if src=='glossa-ordinaria': o.update(author="Glossa ordinaria",tradition="medieval",work="Glossa ordinaria (Migne)")
    if src=='wesley-notes': o.update(author="John Wesley",tradition="wesleyan",work="Explanatory Notes")
    if src=='catena-aurea': o['work']="Catena Aurea"
    if src=='catena':
        o.update(author="Catena — intertextual",tradition="intertext",work="Catena")
        h=D.head(r[8]); assert h,(i,'nohead',r[8][:120]); o['reading']+=f" ({h})"
    o['_id']=i; return o
def door(landing,claim,ws,say,do): return dict(landing=landing,claim=claim,witnesses=ws,say=say,do=do)
def card(occ,trap,hinge,doors,fr,gravity,conv,claim,here,subtract,note=''):
    d=json.loads((D.L/f'data/build/{occ}.json').read_text()); (tk,t),=d['tracks'].items()
    g=next(r for r in t['readings'] if r['role']=='gospel'); f=next((r for r in t['readings'] if r['role']=='first'),None)
    f=f or next(r for r in t['readings'] if r['role']=='psalm')
    allw=[x for dd in doors+fr for x in dd['witnesses']]
    allowed=lambda r:{x[0] for x in D.rowsfor(tp.all_spans(occ,r['refKey']))}
    for dd in doors: assert all(x['_id'] in allowed(g) for x in dd['witnesses']),('off-passage',dd['landing'])
    for dd in fr: assert all(x['_id'] in allowed(f) for x in dd['witnesses']),('off-passage',dd['landing'])
    ids=sorted({x['_id'] for x in allw}); works=sorted({x['work'] for x in allw})
    for x in allw: x.pop('_id')
    first={"ref":f['ref'],"refKey":f['refKey']}
    ks=tp.all_spans(occ,f['refKey'])
    if len(ks)>1: first['refKeys']=ks
    first['doors']=fr
    c={"_note":"The Turn — reduction to a claim. The DOORS are attested reading-traditions surfaced from the retrieved reception store (~/reception-corpus), NOT authored from recall; every witness `reading` is the source's own words, lightly trimmed (editorial source-markers dropped; '...' marks an omission). The editorial framing (trap/hinge/gravity/synthesis/claim/say/do/subtract) is AI-drafted and pending Wilson's curation. [Authored 2026-12-26, Opus, Phase 4b brief, single track. Each excerpt was machine-checked as a verbatim substring of its reception row, on the passage its door is about. Reception row ids used: "+', '.join(map(str,ids))+"."+(' '+note if note else '')+"]",
     "occasion":occ,"pericope":g['ref'],"refKey":g['refKey'],"trap":trap,"hinge":hinge,"doors":doors,
     "tracks":{tk:{"firstReading":first,"gravity":gravity,"synthesis":{"convergence":conv,"claim":claim,"here":here}}},
     "subtract":subtract,"source":"Retrieved from ~/reception-corpus: "+'; '.join(works)+". Attested, not authored.","status":"draft"}
    gk=tp.all_spans(occ,g['refKey'])
    if len(gk)>1: c={k:v for kk,vv in c.items() for k,v in ([(kk,vv)]+([('refKeys',gk)] if kk=='refKey' else []))}
    p=OUT/f'{occ}.json'; assert not p.exists() or '--force' in sys.argv,p
    p.write_text(json.dumps(c,ensure_ascii=False,indent=1)+'\n'); print('wrote',occ,len(p.read_text()))
