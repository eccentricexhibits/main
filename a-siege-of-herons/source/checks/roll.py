"""piano-roll picture of a time window, coloured by family, so the arrangement can be read"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from build import compose
FAM = {"glk":"#0cc",'bass':'#222','ab':'#222','moogb':'#555','gL':'#a33','gR':'#d66','sl1':'#e67e22','sl2':'#f5b041','zg':'#c0392b','lead':'#ff0000','cl1':'#5dade2','cl2':'#85c1e9','org':'#8e44ad','orgL':'#bb8fce','moog':'#d500f9','mel':'#95a5a6','melf':'#bdc3c7','melc':'#7f8c8d','pno':'#1b4f72','mar':'#196f3d','xyl':'#27ae60','vib':'#58d68d','sop':'#b7950b','alt':'#d4ac0d','ten':'#7d6608','bar':'#6e2c00','tpt':'#f1c40f','tbn':'#a04000','bcl':'#784212','fl':'#45b39d','timp':'#000','bell':'#0ff','tmp':'#0a0'}
def main(a, b, out):
    sc = compose(); fig, ax = plt.subplots(2, 1, figsize=(18, 11), gridspec_kw=dict(height_ratios=[4, 1]), sharex=True)
    for t, evs in sc.tr.items():
        if t == 'drums':
            ks = ['k','ff','f','F','t','tt','T','s','S','x','h','p','o','r','R','b','c','C','cx','Cx','spl','G','gong','cow','tam']
            for e in evs:
                x = sc.time(e.b)
                if a <= x <= b: ax[1].plot(x, ks.index(e.x['k']), '|', color='k', ms=7, alpha=min(1, .2 + e.v / 130), mew=1.6)
            ax[1].set_yticks(range(len(ks))); ax[1].set_yticklabels(ks, fontsize=7); continue
        first = True
        for e in evs:
            x, y = sc.time(e.b), sc.time(e.b + e.d)
            if y < a or x > b: continue
            ax[0].plot([x, y], [e.p, e.p], color=FAM.get(t, '#000'), lw=2.6, alpha=min(1, .25 + e.v / 150), solid_capstyle='butt', label=t if first else None); first = False
    for q, n in sc.marks:
        if a <= sc.time(q) <= b: ax[0].axvline(sc.time(q), color='c'); ax[0].text(sc.time(q), 99, n, color='c')
    ax[0].set_ylim(26, 101); ax[0].set_yticks(range(28, 101, 12)); ax[0].set_yticklabels([f'E{i}' for i in range(1, 8)]); ax[0].grid(alpha=.25); ax[0].legend(ncol=12, fontsize=7, loc='upper right'); ax[0].set_xlim(a, b); plt.tight_layout(); plt.savefig(out, dpi=62)
if __name__ == '__main__': main(float(sys.argv[1]), float(sys.argv[2]), sys.argv[3])
