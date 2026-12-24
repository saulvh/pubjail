import hashlib,json,os,signal,stat,sys,time
signal.signal(signal.SIGINT,signal.default_int_handler)
mode,root,store=sys.argv[1:4]; top,*folders=sys.argv[4 if mode=='before' else 5:] or [root]
SKIP={'build','.dart_tool','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks'}
SKIP|={os.path.normpath(os.path.relpath(top+f,root)+'/'+s) for f in folders for s in SKIP}
INERT=('.png','.jpg','.jpeg','.gif','.webp','.ico','.ttf','.otf','.woff','.woff2','.mp3','.mp4','.wav','.pdf')
MAX_FILE=64<<20
SECONDS=int(os.environ.get('PUBJAIL_SCAN_SECONDS','60'))
SHOWN=30
left=2<<30
known={}
def meta(p):
    s=os.lstat(p)
    if stat.S_ISLNK(s.st_mode): return ['link',os.readlink(p),0,0,0]
    if not stat.S_ISREG(s.st_mode): return ['other',stat.S_IFMT(s.st_mode),0,0,0]
    return ['file',s.st_mode&0o7777,s.st_size,s.st_ctime_ns,s.st_ino]
def digest(p,size):
    global left
    if size>MAX_FILE or size>left: return None
    left-=size
    h=hashlib.sha256(); n=0
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as r:
        while n<=size:
            b=r.read(1<<20)
            if not b: return h.hexdigest()
            h.update(b); n+=len(b)
    return None
def walk(deadline=None):
    blind=[]
    def late():
        if deadline and time.monotonic()>deadline: raise TimeoutError
    for d,ds,fs in os.walk(top,onerror=lambda e:blind.append(os.path.relpath(e.filename,root)+'/')):
        late()
        yield from blind; blind.clear()
        rel=os.path.relpath(d,root); keep=[]
        for n in ds:
            late()
            r=os.path.normpath(os.path.join(rel,n))
            if os.path.islink(os.path.join(d,n)): fs.append(n)
            elif r not in SKIP: keep.append(n)
        ds[:]=keep
        for n in fs:
            late()
            yield os.path.normpath(os.path.join(rel,n))
    yield from blind
def entry(r):
    if r.endswith('/'): return ['unreadable',0,0,0,0,None]
    p=os.path.join(root,r)
    try:
        m=meta(p)
        return m+[digest(p,m[2]) if m[0]=='file' else None]
    except FileNotFoundError: return None
    except OSError: return ['unreadable',0,0,0,0,None]
def real(d):
    if d not in known:
        try: known[d]=(not d or real(os.path.dirname(d))) and stat.S_ISDIR(os.lstat(os.path.join(root,d)).st_mode)
        except OSError: known[d]=False
    return known[d]
def status(r,o):
    if r.endswith('/'): return None
    if not real(os.path.dirname(r)): return 'deleted'
    p=os.path.join(root,r)
    try: m=meta(p)
    except (FileNotFoundError,NotADirectoryError): return 'deleted'
    except OSError: return None if o[0]=='unreadable' else 'changed'
    if m==o[:5]: return None
    if m[:3]!=o[:3] or o[5] is None: return 'changed'
    try: return None if digest(p,m[2])==o[5] else 'changed'
    except OSError: return 'changed'
def later(r):
    try: s=os.lstat(os.path.join(root,r))
    except OSError: return not r.lower().endswith(INERT)
    return stat.S_ISLNK(s.st_mode) or bool(s.st_mode&0o111) or not r.lower().endswith(INERT)
def show(r): return (r if r.isprintable() else r.encode('unicode_escape','backslashreplace').decode()).replace('##[','# #[')
if os.path.realpath(root)!=root or not os.path.isdir(root): sys.exit('pubjail: WARNING: the build replaced its private copy of your project. Run pubjail clean')
if mode=='before':
    old={r:e for r in walk() if (e:=entry(r))}
    with open(store,'w') as f: json.dump(old,f)
    sys.exit()
with open(store) as f: old=json.load(f)
os.remove(store)
existing=[(not later(r),r,k) for r in old if (k:=status(r,old[r]))]
parents={os.path.dirname(r) for r in old if not r.endswith('/')}
while more:={os.path.dirname(d) for d in parents}-parents: parents|=more
for d in parents:
    if d and os.path.islink(os.path.join(root,d)): existing.append((False,d,'changed'))
existing.sort()
line=lambda x:f"  {x[2]:<8}{show(x[1])}{'  (other folder)' if x[1].startswith('../') else ''}{'' if x[0] else '  (can run code)'}"
if existing:
    print('pubjail: files the build changed in its private copy (your project is untouched):')
    for x in existing: print(line(x))
    sys.stdout.flush()
with open(sys.argv[4],'w') as f: f.writelines(line(x)+'\n' for x in existing)
added=[]; partial=''
try:
    for r in walk(time.monotonic()+SECONDS):
        if r in old or r in parents: continue
        if r.endswith('/'): partial=partial or 'a folder could not be read'
        added.append((not later(r),r,'hidden' if r.endswith('/') else 'added'))
except TimeoutError: partial=f'the search for added files was stopped after {SECONDS} seconds'
except KeyboardInterrupt: partial='the search for added files was interrupted'
added.sort(key=lambda x:(x[2]=='added',x))
with open(sys.argv[4],'a') as f:
    f.writelines(line(x)+'\n' for x in added)
    if partial: f.write(f'  incomplete: {partial}\n')
if added:
    print('pubjail: files the build added to its private copy:')
    for x in added[:SHOWN]: print(line(x))
    hidden=added[SHOWN:]
    if hidden: print(f"  WARNING: {len(hidden)} more added files are not shown, {sum(not x[0] for x in hidden)} of them can run code")
for x in existing+added:
    if x[1].startswith('../') and x[1].endswith('/pubspec.lock'): print(f'pubjail: {show(x[1])} is the lock file of your pub workspace. Only the copy changed; run flutter pub get to update your own')
if partial: print(f'pubjail: WARNING: this list is incomplete: {partial}')
if existing or added: print(f'pubjail: full list: {sys.argv[4]}')
elif not partial: print('pubjail: the build changed no project files')
