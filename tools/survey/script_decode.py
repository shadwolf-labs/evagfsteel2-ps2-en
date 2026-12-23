import sys,os
d=sys.argv[1]
for n in sorted(os.listdir(d)):
    if n.endswith('.dat'):
        b=open(os.path.join(d,n),'rb').read(); t=bytes(c^0x80 for c in b[16:])
        open(os.path.join(d,n[:-4]+'.txt'),'w',encoding='utf-8',newline='\n').write(t.replace(b'\0\0',b'\n').decode('cp932','replace'))
