import json,re,sys,shutil
files=sys.argv[2:]; apply=sys.argv[1]=="--apply"
def fix(s):
    svg='<svg' in s or "<text" in s or "<tspan" in s
    it=(lambda w:w) if svg else (lambda w:f"*{w}*")
    s=re.sub(r"\bshomrim\*? \(bailees\)",lambda m:m.group(0).split(" (")[0]+" (guardians)",s) if not svg else s
    s=re.sub(r"\b(a|an|A|An) (unpaid bailee)",lambda m:("A" if m.group(1)[0]=="A" else "a")+" "+it("shomer chinam"),s)
    s=re.sub(r"\b(a|an|A|An) (paid bailee)",lambda m:("A" if m.group(1)[0]=="A" else "a")+" "+it("shomer sachar"),s)
    s=re.sub(r"\b[Uu]npaid bailees\b",it("shomrei chinam"),s); s=re.sub(r"\b[Pp]aid bailees\b",it("shomrei sachar"),s)
    s=re.sub(r"\b[Uu]npaid bailee\b",it("shomer chinam"),s); s=re.sub(r"\b[Pp]aid bailee\b",it("shomer sachar"),s)
    s=re.sub(r"\b[Bb]ailees\b",it("shomrim"),s); s=re.sub(r"\b[Bb]ailee\b",it("shomer"),s)
    s=re.sub(r"\b[Bb]ailments?\b",it("shemirah"),s)
    return s
n=0
def walk(o,show):
    global n
    if isinstance(o,dict): return {k:walk(v,show) for k,v in o.items()}
    if isinstance(o,list): return [walk(v,show) for v in o]
    if isinstance(o,str) and re.search(r"[Bb]ailee|[Bb]ailment",o):
        new=fix(o); n+=1
        if show:
            for m in re.finditer(r".{0,40}[Bb]ailee?s?.{0,25}",o): print(" -",m.group(0).replace("\n"," "))
            for m in re.finditer(r".{0,40}(shomer|shomrim|shomrei|shemirah)[^ ]*.{0,25}",new): pass
        return new
    return o
for f in files:
    d=json.load(open(f)); n=0; o=walk(d,False)
    left=len(re.findall(r"[Bb]ailee|[Bb]ailment",json.dumps(o)))
    print(f,n,"strings changed; left",left)
    if apply:
        shutil.copy(f,f.replace(".json",".before_bailee.json")); json.dump(o,open(f,"w"),ensure_ascii=False,indent=2)
    else:
        for m in list(re.finditer(r"[^\"]{0,45}\*(shomer|shomrim|shomrei|shemirah)[^\"]{0,40}",json.dumps(o,ensure_ascii=False)))[:30]: print("   ",m.group(0))
