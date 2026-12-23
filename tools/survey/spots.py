import sys,time,os
sys.path[:0]=['tools','tools/ps2']
import tour,pcsx2_ctl,gos2
os.makedirs('captures/u3',exist_ok=True)
S=gos2.Scripts('test_j.iso'); p=pcsx2_ctl.Pcsx2(os.path.abspath('test_j.iso'))
def raw(n): return bytes(b^0x80 if b else 0 for b in S.data[S.index(n)][16:])
def rd(a,n): return b''.join(m.read32(a+4*i).to_bytes(4,'little') for i in range(n//4)).split(b'\0')[0].decode('ascii','replace')
def var(name,v):
    for i in range(256):
        if rd(0x1c16e0+i*256,32)==name: m.write32(0x1d16e0+4*i,v); return
    print('no var',name)
def spot(script,label,vars,shots,tag,gap=1.0):
    d=raw(script)
    tour.start(p,m,script); t=time.time()
    while m.read32(tour.LOADED)!=1 and time.time()-t<6: time.sleep(.02)
    time.sleep(.3)
    # a "text.open" that is soon followed by a wait: the box opens and the game waits there
    k=d.index(b'\0text.open\0'); m.write32(tour.LINE,0x500010+k+1); time.sleep(1.2)
    for n,v in vars.items(): var(n,v)
    old=m.read32(tour.LINE); new=0x500010+d.index(b'\0#'+label.encode()+b'\0')+1
    for _ in range(40):
        m.write32(tour.LINE,new); time.sleep(.05)
        if abs(m.read32(tour.LINE)-old)>8: break
    for i in range(shots):
        time.sleep(gap); p.shot(f'captures/u3/{tag}_{i}.png'); p.press('Circle',hold=.05,after=.1)
try:
    p.wait_ready(); m=p.pine; tour.new_game(p,m)
    if 'spots' in sys.argv:
        spot('t1502','MESSAGE_MQ005',{},2,'maze1'); spot('t1502','MESSAGE_MQ006',{'countGEOFRONT[6]':1},2,'maze2')
        for c in (): spot('t2106','TOILE_TOJI',{'countTOILE_TOJI':c},5,f'toilet{c}')
        for c in (2,3,4,8,12): spot('t3104','DLG_MG004',{'countSchool[4]':c},2,f'run{c}')
        print([rd(0x1c16e0+i*256,32) for i in range(12)])
    if 'credits' in sys.argv:
        tour.start(p,m,'t9100'); t=time.time(); i=0
        while time.time()-t<82: p.shot(f'captures/u3/cred_{i:02d}.png'); i+=1; time.sleep(3.2)
finally: p.stop()
