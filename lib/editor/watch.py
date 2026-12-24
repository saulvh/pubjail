import os,select,signal,sys,time
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import boxes
own,pid=sys.argv[1],int(sys.argv[2])
for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,signal.SIG_IGN)
queue=select.kqueue(); add=select.KQ_EV_ADD|select.KQ_EV_CLEAR; gone=False; closing=None
def watch(number,kind,notes=0):
    try: queue.control([select.kevent(number,kind,add,notes)],0,0); return True
    except OSError: return False
if not watch(pid,select.KQ_FILTER_PROC,select.KQ_NOTE_EXIT): gone=True
for number,kind in ((0,select.KQ_FILTER_READ),(1,select.KQ_FILTER_WRITE)):
    if not watch(number,kind): closing=time.monotonic()
while not gone:
    left=None if closing is None else closing-time.monotonic()
    if left is not None and left<=0:
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: break
        closing=time.monotonic()+5
        continue
    for e in queue.control(None,8,left):
        if e.filter==select.KQ_FILTER_PROC: gone=True
        elif e.flags&select.KQ_EV_EOF and closing is None: closing=time.monotonic()+8
for _ in range(3):
    if boxes.gone(own) or boxes.end(own): break
