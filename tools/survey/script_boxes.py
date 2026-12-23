import sys,os,re,collections
d=sys.argv[1]; J=re.compile(r'[\u3040-\u30ff\u4e00-\u9fffー]')
lone=[];boxes=[];pieces=collections.Counter();used=set();rt=0;mid=0
for n in sorted(os.listdir(d)):
    p=os.path.join(d,n)
    if n.endswith('.dat'):
        b=open(p,'rb').read(); t=bytes(c^0x80 for c in b[16:]); ls=t.split(b'\0\0')
        assert int.from_bytes(b[:4],'big')==len(b),n
        body=b'\0\0'.join(x.decode('cp932').encode('cp932') for x in ls); rt+=(b[:16]+bytes(c^0x80 for c in body)==b); continue
    if not n.endswith('.txt'): continue
    pend=None;box='';k=0;last=''
    for l in open(p,encoding='utf-8'):
        s=l.strip('\0\t \u3000\n')
        if not s or s[0]==';':continue
        if s.startswith('voice.play'):
            if pend: lone.append((n,pend))
            pend=s.split()[1]; used.add(pend)
        elif s.startswith('print'):
            pend=None; t=re.findall(r'"([^"]*)"',s); t=t[0] if t else ''
            if '@c' in t and box: boxes.append((len(re.sub(r'@c?@\[.*?@\]|@.','',box)),n,box)); pieces[k]+=1; box='';k=0
            box+=t;k+=1
        elif s.startswith(('text.close','return')) and box:
            boxes.append((len(re.sub(r'@c?@\[.*?@\]|@.','',box)),n,box)); pieces[k]+=1; box='';k=0
    if pend: lone.append((n,pend))
print('roundtrip',rt); print('voices used',len(used),'lone',len(lone),lone[:25])
L=[b[0] for b in boxes]; print('boxes',len(L),'unique',len({b[2] for b in boxes}),'uniq jp',sum(len(J.findall(re.sub(r'@\[.*?@\]','',t))) for t in {b[2] for b in boxes}),'len hist',sorted(collections.Counter(x//10*10 for x in L).items()),'pieces',sorted(pieces.items())); print(sorted(boxes,reverse=True)[:3])
print(collections.Counter(t.count('@n') for _,_,t in boxes))
