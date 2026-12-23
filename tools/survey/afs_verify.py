import sys,struct,collections,hashlib
f=open(sys.argv[1],'rb')
def rd(l,s,o=0): f.seek(l*2048+o); return f.read(s)
for nm,al,asz,il,isz in (('001',1311,982945792,1214,48496),('002',481265,2160640,1238,5840),('003',482320,397608960,1241,92976)):
    n=struct.unpack('<I',rd(al,8)[4:])[0]; t=rd(al,8*n+8,8)
    e=[struct.unpack_from('<II',t,8*i) for i in range(n)]; d=struct.unpack_from('<II',t,8*n)
    x=rd(il,isz); dr=rd(al,d[1],d[0])
    I=[]
    for i in range(n):
        r=x[16+32*i:48+32*i]; I.append((r[:24].split(b'\0')[0],)+struct.unpack('>2I',r[24:]))
    D=[dr[48*i:48*i+32].split(b'\0')[0] for i in range(n)]
    print(nm,'names same',sum(a[0]==b for a,b in zip(I,D)),'size same',sum(a[1]==b[1] for a,b in zip(I,e)),'of',n,'| diff',[(a[0],b,a[1],c[1]) for a,b,c in zip(I,D,e) if a[0]!=b or a[1]!=c[1]][:4])
    print(' aligned',all(o%2048==0 for o,s in e),'sorted',all(e[i][0]+e[i][1]<=e[i+1][0] for i in range(n-1)), 'gaps',collections.Counter((e[i+1][0]-(e[i][0]+e[i][1]+2047)//2048*2048) for i in range(n-1)).most_common(3))
    # rebuild (canonical 2048 layout, zero padding) and compare md5
    h=hashlib.md5();g=hashlib.md5();pad=lambda b:b+b'\0'*(-len(b)%2048)
    hdr=b'AFS\0'+struct.pack('<I',n)+t; h.update(hdr+b'\0'*(e[0][0]-len(hdr)))
    pos=e[0][0];ok=True
    for o,s in e:
        ok&=o==pos; b=pad(rd(al,s,o)); h.update(b); pos+=len(b)
    tail=pad(dr); h.update(tail); pos+=len(tail); h.update(b'\0'*(asz-pos))
    f.seek(al*2048); left=asz
    while left: b=f.read(min(left,1<<24)); g.update(b); left-=len(b)
    print(' rebuild identical',ok and h.digest()==g.digest())
    print(' magics',collections.Counter(rd(al,4,o).hex() for o,s in e).most_common(5), 'size counts',collections.Counter(s for o,s in e).most_common(4))
