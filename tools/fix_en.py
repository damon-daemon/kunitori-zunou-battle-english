"""fix_en.py EN_FILE FIXES : replace whole blocks of a worker file (work/pack/enNN.txt) by those in FIXES (same @KEY format); refuses unknown keys and lines over 30."""
import sys
en,fx=sys.argv[1:3]
def rd(p):
    d={};k=None
    for l in open(p,encoding='utf8').read().rstrip('\n').split('\n'):
        if l.startswith('@'): k=l[1:].strip(); d[k]=[]
        elif k is not None: d[k].append(l)
    return d
a=rd(en);b=rd(fx)
for k,v in b.items():
    assert k in a,k; assert v and all(len(l)<=30 for l in v),(k,[l for l in v if len(l)>30]); a[k]=v
open(en,'w',encoding='utf8').write('\n'.join('@'+k+'\n'+'\n'.join(v) for k,v in a.items())+'\n'); print(len(b),'fixed')
