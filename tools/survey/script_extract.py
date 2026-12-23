import sys,struct,re,collections,os
iso,out=sys.argv[1:3]; f=open(iso,'rb')
def rd(l,s): f.seek(l*2048); return f.read(s)
print('CACHE.DIR',rd(1213,54))
for nm,al,asz,il,isz in (('001',1311,982945792,1214,48496),('002',481265,2160640,1238,5840),('003',482320,397608960,1241,92976)):
    h=rd(al,8); n=struct.unpack('<I',h[4:])[0]; t=rd(al,8+8*n+8)[8:]
    e=[struct.unpack_from('<II',t,8*i) for i in range(n)]; d=struct.unpack_from('<II',t,8*n)
    x=rd(il,isz); print(nm,h[:4],n,'first',e[:2],'last',e[-1],'dir',d,'filesize',asz)
    print(' idx head',x[:16].hex(),'recs',(isz-16)/32, x[16:80])
    names=[];bad=0
    m=(isz-16)//32
    for i in range(m):
        r=x[16+32*i:48+32*i]; names.append((r[:16].split(b'\0')[0].decode('latin1'),)+struct.unpack('>4I',r[16:]))
    print(' sample',names[:3],names[-2:])
    print(' size match',sum(a[1]==b[1] or a[2]==b[1] for a,b in zip(names,e)),'of',n)
    print(' ext',collections.Counter(os.path.splitext(a[0])[1] for a in names))
    if nm=='002':
        for i,(o,s) in enumerate(e):
            f.seek(al*2048+o); b=f.read(s); name=names[i][0] if i<len(names) else str(i)
            open(os.path.join(out,name.replace('/','_') or 'e%d'%i),'wb').write(b)
