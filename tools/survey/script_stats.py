import sys,os,re,collections
d=sys.argv[1]; J=re.compile(r'[\u3040-\u30ff\u4e00-\u9fff\uff10-\uffef々ー]')
P=[];S=[];cmd=collections.Counter();per={};other=[];sel=collections.Counter();seen_sp=collections.Counter()
for n in sorted(os.listdir(d)):
    if not n.endswith('.txt'):continue
    c=0
    raw=open(os.path.join(d,n),encoding='utf-8').read()
    if '\ufffd' in raw: print('bad decode',n,raw.count('\ufffd'))
    for l in raw.split('\n'):
        s=l.strip('\0\t \u3000')
        if not s or s[0]==';':continue
        w=re.match(r'#|[A-Za-z_.0-9]+',s); k=w.group() if w else s[:6]; cmd[k]+=1
        if k=='print':
            q=re.findall(r'"([^"]*)"',s); t=q[0] if q else s; P.append((n,t)); c+=len(J.findall(re.sub(r'@.','',t)))
            for m in re.findall(r'@\[?c?@?\[(.*?)@\]?',t): seen_sp[m]+=1
        elif k.startswith('select'):
            for q in re.findall(r'"([^"]*)"',s): sel[q]+=1
        elif J.search(s.split(';')[0]): other.append((n,s))
    per[n]=c
print('prints',len(P),'unique',len({t for _,t in P}),'chars',sum(per.values()),'unique chars',sum(len(J.findall(t)) for t in {t for _,t in P}))
print('choices',sum(sel.values()),'unique',len(sel),'uniq chars',sum(len(J.findall(q)) for q in sel))
print(cmd.most_common(70)); print(collections.Counter(m for _,t in P for m in re.findall(r'@.',t)).most_common(20)); print(seen_sp.most_common(45)); print('per file',{k:v for k,v in per.items() if v})
print('other',len(other),other[:15]); print('empty scripts',sum(v==0 for v in per.values()))
