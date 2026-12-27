"""Choose one version per line from vo/pick.json (quality, right words, unhurried pace) and write audio/takes.json. Slows a line by up to 12 % where it is rushed."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import json, sys; sys.path.insert(0,ROOT+"/audio"); from script import LINES
BAN=json.load(open("vo/ban.json")) if __import__("os").path.exists("vo/ban.json") else []      # takes with a wrong word
R=json.load(open("vo/pick.json")); O={}; ROOM={}; FORCE=json.load(open("vo/force.json")) if __import__("os").path.exists("vo/force.json") else {}
S=[(i,t) for i,t,_ in LINES]+[("",566.)]; STOP={"g1":193.3,"m1":344.2,"n4a":399.5,"t2":545.6}
for (i,t),(_,n) in zip(S,S[1:]): ROOM[i]=STOP.get(i,n-.35)-t
for i,_,txt in LINES:
    best=None
    for r in R.get(i,[]):
        if r["file"] in BAN: continue
        w=r["wpm"]; k=min(1.,max(.88,146/w)) if w>150 else 1.; k=1. if k>.985 else k
        if r["dur"]/k>ROOM[i]: k=min(1.,max(k,r["dur"]/ROOM[i]))
        e=w*k; sc=r["mos"]-.25*max(0,r["bad"]-(2 if any(c.isdigit() for c in txt) or i in ("n3","j1","q1","p1","n1","a3","r1") else 0))-.012*max(0,e-152)-.010*max(0,108-e)-1.2*(1-k)-(9 if r["dur"]/k>ROOM[i]+.02 else 0)
        if FORCE.get(i)==r["file"]: sc+=50
        if best is None or sc>best[0]: best=(sc,r,k,e)
    if not best: print(i,"NONE"); continue
    sc,r,k,e=best; O[i]=[r["file"],r["a"],r["b"],round(k,4)]; print(f"{i:4s} {sc%50:.2f}  mos {r['mos']:.2f}  {r['dur']/k:4.1f}s of {ROOM[i]:4.1f}  {e:3.0f} wpm  slowed {100*(1-k):2.0f}%  {r['file']}{'  wrong words? '+str(r['bad']) if r['bad'] else ''}")
json.dump(O,open(ROOT+"/audio/takes.json","w"),indent=0); print(len(O),"lines; mean quality",round(sum(R[i][[q['file'] for q in R[i]].index(O[i][0])]['mos'] for i in O)/len(O),2))
