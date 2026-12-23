import sys,time,os
sys.path[:0]=['tools','tools/ps2']
import tour,pcsx2_ctl
iso,tag=sys.argv[1:3]
p=pcsx2_ctl.Pcsx2(os.path.abspath(iso))
try:
    p.wait_ready(); m=p.pine; t=time.time()
    while m.read32(tour.TASK)!=3 and time.time()-t<60: p.press('Circle',hold=.05,after=.3)
    time.sleep(2); p.press('Down',hold=.05,after=.8); p.press('Circle',hold=.05,after=.5); time.sleep(8); print('screen',m.read32(tour.TASK))
    print(tag,[bytes(m.read8(0x1a4d64+0x500*k+i) for i in range(12)) for k in range(5)], hex(m.read32(0x1a8510-8)))
    p.shot(f'captures/u6/load_{tag}.png')
    for _ in range(3): p.press('Down',hold=.05,after=.5)
    p.press('Circle',hold=.05,after=2); p.shot('captures/u6/m_'+tag+'_0.png'); p.press('Circle',hold=.05,after=6); p.shot('captures/u6/m_'+tag+'_1.png')
    for i in range(2,8): p.press('Circle',hold=.05,after=2.5); p.shot('captures/u6/m_'+tag+f'_{i}.png')
    print('task',m.read32(tour.TASK),bytes(m.read8(tour.NAME+i) for i in range(6)),hex(m.read32(tour.LINE)))
finally: p.stop()
