from difflib import SequenceMatcher
import re
def lines(sections):
    # Compare original extracted lines rather than hallucinated differences.
    return [t.strip() for s in sections for t in re.split(r"\n+|(?<=[.!?])\s+",s["text"]) if t.strip()]
def compare(a,b):
    x,y=lines(a),lines(b)
    rows=[]
    for tag,i,j,k,l in SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
        if tag=="equal":
            rows.extend([[a,b] for a,b in zip(x[i:j],y[k:l])])
        else:
            p,q=x[i:j],y[k:l]
            for idx in range(max(len(p),len(q))):
                rows.append([p[idx] if idx<len(p) else "",q[idx] if idx<len(q) else ""])
    return rows
