"""Offline topic-recovery diagnostic at d045368. No accounts or network."""
import json
from pathlib import Path
from yescue.discovery.service import DiscoverService
from yescue.discovery.known import KnownSet
from yescue.discovery.filters import DiscoverQuery

rows=json.loads(Path(__file__).with_name('public.json').read_text(encoding='utf-8'))
truth={r['full_name'] for r in rows if 'bookmark-manager' in r['topics']}
known=KnownSet(frozenset(),frozenset(),frozenset())
engine=DiscoverService(None)  # ranking only, never invokes SQL
for mask in ('exact','family'):
    def keep(t):
        return t!='bookmark-manager' if mask=='exact' else 'bookmark' not in t
    seed,*pool=[dict(r,id=i,topics=[t for t in r['topics'] if keep(t)]) for i,r in enumerate(rows,1)]
    for lang,indie in [(False,False),(True,False),(True,True)]:
        result=engine._rank(pool,known,set(seed['topics']),{seed['language']} if lang else set(),
                            DiscoverQuery(limit=30,prefer_indie=indie))
        top=result[:5]
        print(mask,lang,indie,'eligible',len(result),'hit@5',sum(r['full_name'] in truth for r in top),
              'hit@10',sum(r['full_name'] in truth for r in result[:10]),
              'without overlap',sum(not r['matched_topics'] for r in top))
        print(' '.join(r['full_name']+'='+str(r['score']) for r in top))
