import fnmatch,functools,os,re,stat,unicodedata
SECRET=('.env','.env.*','*.env','.envrc','key.properties','*.jks','*.keystore','*.p12','*.p8','*.pem','*.mobileprovision','gha-creds-*.json','*service-account*.json','*service_account*.json','.netrc','.npmrc','id_rsa','id_ed25519')
SAMPLE=('*.example','*.sample','*.template','*.dist')
SKIP={'.git','build','.dart_tool','Pods','.symlinks','node_modules','.gradle','ephemeral'}
class Stop(Exception):
    def __init__(self,text,place=None): super().__init__(text); self.place=place
def like(name,patterns): return any(fnmatch.fnmatchcase(name.lower(),p) for p in patterns)
def secret(name): return like(name,SECRET) and not like(name,SAMPLE)
def show(names):
    names=[n if n.isprintable() else ascii(n) for n in sorted(names)]
    return ', '.join(names[:5])+(f' and {len(names)-5} more' if len(names)>5 else '')
def lines(p):
    try:
        with open(p,encoding='utf-8-sig',errors='replace') as f: return f.read(1<<20).splitlines()
    except OSError: return []
def patterns(folder,project=None):
    p=os.path.join(folder,'.pubjailhide')
    if not os.path.lexists(p): return []
    try:
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW),'rb') as f:
            t=f.read((1<<20)+1) if stat.S_ISREG(os.fstat(f.fileno()).st_mode) else None
    except OSError: t=None
    if t is None or len(t)>1<<20: raise Stop(f'could not read {show([os.path.relpath(p,project or folder)])}, so the files it hides are not known. It must be a normal file',p)
    return [l.strip().strip('/') for l in t.decode('utf-8-sig','replace').splitlines() if l.strip() and not l.strip().startswith('#')]
def same(a,p): return fnmatch.fnmatchcase(unicodedata.normalize('NFC',a),unicodedata.normalize('NFC',p))
@functools.lru_cache(None)
def ways(p):
    found={p}
    for _ in range(p.count('**/')):
        found|={w[:m.start(1)]+w[m.end(1):] for w in found for m in re.finditer(r'(?:^|(?<=/))(\*\*/)',w)}
        if len(found)>256: raise Stop(f'{show([p])} in .pubjailhide has too many ** parts')
    return tuple(found)
@functools.lru_cache(None)
def placed(s,p):
    parts=os.path.normpath(p).split('/')
    while parts and parts[0]=='..': s=os.path.dirname(s); parts=parts[1:]
    return s.rstrip('/')+'/','/'.join(parts)
def match(full,s,p): return any(fits(full,s,w) for w in ways(p))
def fits(full,s,p):
    if '/' not in p: return same(os.path.basename(full),p)
    s,p=placed(s,p); return bool(p) and full.startswith(s) and same(full[len(s):],p)
def files(p,look=os.walk):
    if not os.path.isdir(p): return [p]
    return [os.path.join(d,f) for d,_,fs in look(p) for f in fs]
def number(p):
    try: s=os.lstat(p)
    except OSError: return None
    return (s.st_dev,s.st_ino) if stat.S_ISREG(s.st_mode) and s.st_nlink>1 else None
class Search:
    def __init__(self,project,others=(),single=()):
        self.project=project; self.tops=[project,*others]; self.single=list(single); self.missed=[]; self.hidden=[]; self.used=set(); self.every=set(); self.own=patterns(project,project)
    def walk(self,top):
        for d,ds,fs in os.walk(top,onerror=lambda e:self.missed.append(e.filename)):
            if top!=self.project: ds[:]=[n for n in ds if os.path.join(d,n)!=self.project and (d!=top or n!='.git')]
            yield d,ds,fs
    def covered(self,p): return any(p==q or p.startswith(q+'/') for q in [os.path.realpath(t) for t in self.tops]+self.single)
    def scope(self,d,before):
        found=patterns(d,self.project); self.every.update((p,os.path.join(os.path.relpath(d,self.project),'.pubjailhide')) for p in found); return before+[(d,found)] if found else before
    def outer(self,t):
        out=[]; d=t
        for n in os.path.relpath(self.project,t).split('/'): out=self.scope(d,out); d=os.path.join(d,n)
        return out
    def open_files(self):
        project,own,hidden=self.project,self.own,self.hidden; scopes={}; around=[x for t in self.tops[1:] if project.startswith(t+'/') for x in self.outer(t)]
        for top,d,ds,fs in ((t,*w) for t in self.tops for w in self.walk(t)):
            scopes[d]=(around if top==project else self.scope(d,[])) if d==top else self.scope(d,scopes[os.path.dirname(d)]); shared=top!=project
            rel=os.path.relpath(d,top); keep=[]; inside=bool(SKIP&set(rel.split('/')))
            if inside and not own and not scopes[d] and not shared: ds[:]=[n for n in ds if n!='.git' and not os.path.islink(os.path.join(d,n))]; continue
            for n in ds+fs:
                full=os.path.join(d,n); r=os.path.relpath(full,project)
                hit=[p for p in own if match(full,project,p) or match(full,top,p)]+[p for s,x in scopes[d] for p in x if match(full,s,p)]
                if hit or shared and n=='.git' and n in ds:
                    self.used.update(hit); hidden.append(r); true=os.path.realpath(full); real=os.path.relpath(true,os.path.realpath(project))
                    if real!=r and self.covered(true) and (set(hit)&set(own) or any(true.startswith(os.path.realpath(s)+'/') for s,x in scopes[d] for p in x if match(full,s,p))): hidden.append(real)
                elif n in ds:
                    if n!='.git' and not os.path.islink(full): keep.append(n)
                elif not inside: yield shared,full,r
            ds[:]=keep
    def twins(self):
        twice={number(f) for h in self.hidden for f in files(os.path.join(self.project,h))}-{None}; stuck=[]
        if twice:
            known=set(self.hidden)
            for f in [f for t in self.tops for f in files(t,self.walk)]+self.single:
                r=os.path.relpath(f,self.project)
                if number(f) in twice and not any(r==h or r.startswith(h+'/') for h in known): (stuck if r.startswith('.git/') else self.hidden).append(r)
        return stuck
