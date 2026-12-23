import os,pty,signal,subprocess,sys,time
screen=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'lib/screen.py'); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name); failed|=not ok
def alive(p):
    try: os.kill(p,0); return True
    except ProcessLookupError: return False
def start(**k): return subprocess.Popen([sys.executable,'-I',screen,'keys','/bin/sh','-c','echo $$; exec sleep 60'],start_new_session=True,**k)
master,slave=pty.openpty(); p=start(stdin=slave,stdout=slave,stderr=slave); os.close(slave); inner=int(os.read(master,100)); os.close(master)
try: p.wait(8)
except subprocess.TimeoutExpired: pass
check('closing the terminal stops the build',p.poll() is not None and not alive(inner))
if p.poll() is None: p.kill()
if alive(inner): os.kill(inner,signal.SIGKILL)
p=start(stdin=subprocess.DEVNULL,stdout=subprocess.PIPE); inner=int(p.stdout.readline()); time.sleep(1.5)
check('a run without a terminal keeps going',p.poll() is None and alive(inner)); p.terminate(); p.wait(15)
check('stopping it stops the build',not alive(inner)); sys.exit(failed)
