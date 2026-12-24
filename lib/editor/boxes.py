import fcntl,hashlib,json,os,shutil,signal,stat,subprocess,sys,tempfile,unicodedata
lib=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def fold(text): return unicodedata.normalize('NFD',unicodedata.normalize('NFD',text).casefold())
def key(roots): return hashlib.sha256('\n'.join(roots).encode()).hexdigest()[:16]
def held(path):
    f=open(path,'a')
    try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); return f
    except OSError: f.close(); return None
def erase(path): return subprocess.run(['/usr/bin/sandbox-exec','-D','TARGET='+path,'-f',lib+'/clean.sb','/bin/sh','-c','for i in 1 2 3 4 5; do /bin/rm -rf "$1" 2>/dev/null && exit; /bin/chmod -RN "$1" 2>/dev/null; /usr/bin/chflags -R nouchg,nouappnd "$1" 2>/dev/null; /bin/chmod -RN "$1" 2>/dev/null; /bin/chmod -R u+rwx "$1" 2>/dev/null; done; /bin/rm -rf "$1"','sh',path],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
def usable(path):
    try:
        if not stat.S_ISDIR(os.lstat(path).st_mode): return False
        fd,name=tempfile.mkstemp(dir=path); os.close(fd); os.remove(name); return True
    except OSError: return False
def prepare(box):
    for d in ('home','tmp','state','pub'):
        path=f'{box}/{d}'
        if os.path.lexists(path) and not usable(path): erase(path)
        os.makedirs(path,exist_ok=True)
        if not usable(path): raise OSError(path)
class Gate:
    def __init__(self,base): self.path=base+'/editor-state/.lock'; os.makedirs(os.path.dirname(self.path),exist_ok=True)
    def __enter__(self): self.f=open(self.path,'a'); fcntl.flock(self.f,fcntl.LOCK_EX)
    def __exit__(self,*_): self.f.close()
def note(state):
    try:
        with open(state+'/note.json') as f: return json.load(f)
    except (OSError,ValueError): return {}
def windows(base):
    folder=base+'/editor-state'
    return [folder+'/'+n for n in sorted(os.listdir(folder)) if os.path.isdir(folder+'/'+n)] if os.path.isdir(folder) else []
def stop(run): return not os.path.isdir(run) or subprocess.run(['/usr/bin/python3','-I',lib+'/stop.py',run],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
def end(state):
    data=note(state); run=data.get('run'); proxy=data.get('proxy')
    if proxy and subprocess.run(['/bin/ps','-ww','-o','command=','-p',str(proxy)],capture_output=True,text=True).stdout.find(state+'/port')>=0:
        try: os.kill(proxy,signal.SIGKILL)
        except ProcessLookupError: pass
    if run and not stop(run): return False
    if run:
        shutil.rmtree(run,ignore_errors=True)
        if os.path.lexists(run): erase(run)
    shutil.rmtree(state,ignore_errors=True); return True
def sweep(base):
    for state in windows(base):
        lock=held(state+'/lock')
        if lock: end(state); lock.close()
def overlap(a,b): a,b=fold(a),fold(b); return a==b or a.startswith(b.rstrip('/')+'/') or b.startswith(a.rstrip('/')+'/')
if __name__=='__main__':
    base,project=sys.argv[1:3]
    if not os.path.isdir(base+'/editor'): sys.exit()
    with Gate(base):
        sweep(base); used={note(s).get('box') for s in windows(base)}; chosen=[]
        for n in sorted(os.listdir(base+'/editor')):
            box=base+'/editor/'+n
            try:
                with open(box+'/roots.json') as f: roots=json.load(f)
            except (OSError,ValueError): roots=[]
            if project=='--all' or any(overlap(project,r) for r in roots): chosen.append(box)
        if any(b in used for b in chosen): sys.exit('pubjail: an editor window is using this project in pubjail. Close it, then try again')
        sys.stdout.write(''.join(b+'\n' for b in chosen))
