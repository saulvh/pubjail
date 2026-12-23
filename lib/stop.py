import ctypes,os,signal,sys,time
places=[os.fsencode(p) for p in sys.argv[1:]]
check=ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_check; check.restype=ctypes.c_int
libc=ctypes.CDLL(None); buffer=(ctypes.c_int*65536)()
gap=[ctypes.c_long(0)]*5 if os.uname().machine=='arm64' else []
def denied(pid,path):
    return check(ctypes.c_long(pid),ctypes.c_char_p(b'file-write-data'),ctypes.c_long(1),*gap,ctypes.c_char_p(path))
def jailed(pid):
    found=False
    for p in places:
        answers=denied(pid,p),denied(pid,os.path.dirname(p))
        if answers==(0,1): return True
        if not set(answers)<={0,1}: found=None
    return found
def alive(pid):
    try: os.kill(pid,0)
    except ProcessLookupError: return False
    except PermissionError: pass
    return True
def pids():
    n=libc.proc_listallpids(buffer,ctypes.sizeof(buffer))
    if n<=0: sys.exit('pubjail: could not list processes')
    return set(buffer[:n])
if not places: sys.exit()
known=set(); now=time.monotonic(); end=now+10; quiet=now+0.25; clean=0; full=False
while now<end:
    if clean>=5 and now>=quiet:
        if full: sys.exit()
        known=set(); full=True
    seen=pids(); known&=seen; sure=True
    for p in sorted(seen-known,reverse=True):
        if p<=0 or p==os.getpid(): continue
        state=jailed(p)
        if state is False: known.add(p); continue
        if state is None:
            if alive(p): sure=False
            continue
        sure=False
        try: os.kill(p,signal.SIGKILL)
        except ProcessLookupError: pass
    now=time.monotonic()
    if sure: clean+=1
    else: clean=0; full=False; quiet=now+0.25
sys.exit('pubjail: could not stop a leftover build process')
