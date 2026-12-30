"""Compares answers: python3 compare.py <bundles.json> <expected.json> <answers.json>"""
import json,sys
b,e,g=[json.load(open(f)) for f in (sys.argv[1],sys.argv[2],sys.argv[3])]
n=t=a=bad=0; ex=[]
for i,(B,E,G) in enumerate(zip(b,e,g)):
    k=0
    for x in E:
        n+=1; d1=E[x]["tier"]!=G[x]["tier"]; d2=E[x]["again"]!=G[x]["again"]; t+=d1; a+=d2; k|=d1|d2
        if (d1 or d2): ex.append((len(B["notes"]),i,x,E[x],G[x]))
    bad+=k
print("notes",n,"tier differs",t,"again differs",a,"bundles with any difference",bad,"of",len(b))
from collections import Counter
print(Counter((r[3]["tier"],r[4]["tier"]) for r in ex if r[3]["tier"]!=r[4]["tier"])); print(Counter((r[3]["again"],r[4]["again"]) for r in ex if r[3]["again"]!=r[4]["again"]))
