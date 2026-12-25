import fcntl,hashlib,json,os,signal,stat,subprocess,sys,tempfile,unicodedata
lib=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def fold(text): return unicodedata.normalize('NFD',unicodedata.normalize('NFD',text).casefold())
def key(roots): return hashlib.sha256('\n'.join(roots).encode()).hexdigest()[:16]
def held(path):
    f=open(path,'a')
    try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); return f
    except OSError: f.close(); return None
def gone(path):
    try: os.lstat(path); return False
    except FileNotFoundError: return True
    except OSError: return False
def erase(path): return subprocess.run(['/usr/bin/sandbox-exec','-D','TARGET='+path,'-f',lib+'/clean.sb','/usr/bin/python3','-I',lib+'/erase.py',path],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0 and gone(path)
def usable(path):
    try:
        if not stat.S_ISDIR(os.lstat(path).st_mode): return False
        fd,name=tempfile.mkstemp(dir=path); os.close(fd); os.remove(name); return True
    except OSError: return False
def prepare(box):
    os.makedirs(box+'/mark',exist_ok=True)
    for d in ('home','tmp','state','pub'):
        path=f'{box}/{d}'
        if not gone(path) and not usable(path): erase(path)
        os.makedirs(path,exist_ok=True)
        if not usable(path): raise OSError(path)
class Gate:
    def __init__(self,base): self.path=base+'/editor-state/.lock'; os.makedirs(os.path.dirname(self.path),exist_ok=True)
    def __enter__(self): self.f=open(self.path,'a'); fcntl.flock(self.f,fcntl.LOCK_EX)
    def __exit__(self,*_): self.f.close()
def note(state):
    try:
        with open(state+'/note.json') as f: return json.load(f)
    except FileNotFoundError: return {}
    except (OSError,ValueError): return None
def keep(state,data):
    with open(state+'/note.part','w') as f: json.dump(data,f)
    os.rename(state+'/note.part',state+'/note.json')
def windows(base):
    folder=base+'/editor-state'
    return [] if gone(folder) else [folder+'/'+n for n in sorted(os.listdir(folder)) if n!='.lock']
def stop(place):
    try: os.makedirs(place)
    except FileExistsError: pass
    except OSError: return False
    return subprocess.run(['/usr/bin/python3','-I',lib+'/stop.py',place],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
def end(state):
    try: return over(state)
    except Exception: return False
def over(state):
    data=note(state)
    if not isinstance(data,dict): return False
    run=data.get('run'); proxy=data.get('proxy')
    if proxy:
        try:
            os.kill(proxy,0); command=subprocess.run(['/bin/ps','-ww','-o','command=','-p',str(proxy)],capture_output=True,text=True).stdout
            if state+'/port' in command: os.kill(proxy,signal.SIGKILL)
            elif not command.strip(): os.kill(proxy,0); return False
        except ProcessLookupError: pass
        except PermissionError: pass
    if run:
        whole=not gone(os.path.dirname(run))
        if not stop(run): return False
        if not erase(run): return False
        for d in [] if whole else [run+'/..',run+'/../..',run+'/../../..']:
            try: os.rmdir(os.path.normpath(d))
            except OSError: break
    return erase(state)
def sweep(base):
    kept=[]
    for state in windows(base):
        lock=held(state+'/lock')
        if lock and not end(state): kept.append(state)
        if lock: lock.close()
    return kept
def overlap(a,b): a,b=fold(a),fold(b); return a==b or a.startswith(b.rstrip('/')+'/') or b.startswith(a.rstrip('/')+'/')
if __name__=='__main__':
    base,project=sys.argv[1:3]
    if gone(base+'/editor'): sys.exit()
    sys.stdout.reconfigure(line_buffering=True)
    with Gate(base):
        kept=sweep(base); notes=[note(s) for s in windows(base) if s not in kept]; chosen=[]
        if any(not isinstance(n,dict) for n in notes): sys.exit('pubjail: could not tell which editor windows are open. Close VS Code, then try again')
        used={n.get('box') for n in notes}
        for n in sorted(os.listdir(base+'/editor')):
            box=base+'/editor/'+n
            try:
                with open(box+'/roots.json') as f: roots=json.load(f)
            except FileNotFoundError: roots=[]
            except (OSError,ValueError): sys.exit(f'pubjail: could not read which project {box} belongs to. Delete it, or run: pubjail clean --all') if project!='--all' else None
            if project=='--all' or any(overlap(project,r) for r in roots): chosen.append(box)
        if any(b in used for b in chosen): sys.exit('pubjail: an editor window is using this project in pubjail. Close it, then try again')
        for b in chosen:
            if not stop(b+'/box/mark'): sys.exit('pubjail: could not stop a leftover process of the analysis server')
            if not erase(b): sys.exit(f'pubjail: could not delete {b}')
            print(f'pubjail: deleted {b}')
        kept=[s for s in kept if not ((project=='--all' or (note(s) or {}).get('box') in chosen) and erase(s))]
        for s in kept: print(f'pubjail: could not clean up after an editor window that was closed: {s}',file=sys.stderr)
