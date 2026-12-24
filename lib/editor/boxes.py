import fcntl,hashlib,json,os,shutil,signal,subprocess,sys
lib=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def key(roots): return hashlib.sha256('\n'.join(roots).encode()).hexdigest()[:16]
def held(path):
    f=open(path,'a')
    try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); return f
    except OSError: f.close(); return None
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
    if run: shutil.rmtree(run,ignore_errors=True)
    shutil.rmtree(state,ignore_errors=True); return True
def sweep(base):
    for state in windows(base):
        lock=held(state+'/lock')
        if lock: end(state); lock.close()
def overlap(a,b): return a==b or a.startswith(b.rstrip('/')+'/') or b.startswith(a.rstrip('/')+'/')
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
