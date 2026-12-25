import fnmatch,functools,json,os,re,stat,subprocess,sys,unicodedata,urllib.parse
for f in (sys.stdout,sys.stderr): f.reconfigure(errors='backslashreplace')
project=sys.argv[1]; rules=sys.argv[2] if len(sys.argv)>2 else None; tops=[project]; single=[]
if len(sys.argv)>3 and os.path.exists(sys.argv[3]):
    with open(sys.argv[3]) as f: plan=json.load(f)
    tops+=[p for p,only,*_ in plan if not only]; single=[p+'/'+n for p,only,*_ in plan if only for n in ('pubspec.yaml','pubspec.lock','pubspec_overrides.yaml')]
SKIP={'.git','build','.dart_tool','Pods','.symlinks','node_modules','.gradle','ephemeral'}
SECRET=('.env','.env.*','key.properties','*.jks','*.keystore','*.p12','*.p8','*.pem','*.mobileprovision','gha-creds-*.json','*service-account*.json','*service_account*.json','.netrc','.npmrc','id_rsa','id_ed25519')
SAMPLE=('*.example','*.sample','*.template','*.dist')
def like(name,patterns): return any(fnmatch.fnmatchcase(name.lower(),p) for p in patterns)
def lines(p):
    try:
        with open(p,encoding='utf-8-sig',errors='replace') as f: return f.read(1<<20).splitlines()
    except OSError: return []
def show(names):
    names=[n if n.isprintable() else ascii(n) for n in sorted(names)]
    return ', '.join(names[:5])+(f' and {len(names)-5} more' if len(names)>5 else '')
unclear=set()
def options(path,packages,seen):
    if path in seen: return set()
    seen.add(path); found=set(); keys=[]; name=os.path.basename(path) if path.startswith(project+'/') else path
    try: large=os.path.getsize(path)>1<<20
    except OSError: large=False
    if large or len(seen)>50: unclear.add(name)
    if len(seen)>50: return set()
    for raw in lines(path):
        text=re.sub(r'(^|\s)#.*','',raw).rstrip()
        if not text.strip(): continue
        depth=len(text)-len(text.lstrip()); text=text.strip()
        if re.match(r'[{?&*!%]|<<|---\s*\S|"[^"]*\\',text) or re.match(r'''["']?(analyzer|plugins|include)["']?\s*:\s*([&*!|>]|\{.*[\\{]|\{[^}]*$)|["']?analyzer["']?\s*:\s*\S''',text): unclear.add(name)
        while keys and (keys[-1][0]>depth or keys[-1][0]==depth and not text.startswith('- ')): keys.pop()
        where=[k for _,k in keys]; item=text[2:].strip() if text.startswith('- ') else None
        key,_,value=text.partition(':'); key=key.strip().strip('\'"').strip(); value=value.strip()
        if item is not None:
            if where==['analyzer','plugins']: found.add(item.partition(':')[0].strip('\'" '))
            if where==['include']: found|=include(item,path,packages,seen)
            continue
        if where==['include']: found|=include(text,path,packages,seen); continue
        if where in (['plugins'],['analyzer','plugins']) and key!='path': found.add(key)
        if not where and key=='include' and value: 
            for v in value.strip('[]').split(','): found|=include(v.strip(),path,packages,seen)
        if where+[key] in (['plugins'],['analyzer','plugins']) and value: found|={v.partition(':')[0].strip('\'" ') for v in value.strip('[]{}').split(',')}
        keys.append((depth,key))
    return found-{''}
def include(name,path,packages,seen):
    name=name.strip('\'"')
    if name.startswith('package:'):
        package,_,rest=name[8:].partition('/')
        if package not in packages:
            if package not in ('flutter_lints','lints'): unclear.add(name)
            return set()
        place=os.path.join(packages[package],rest)
    else: place=os.path.join(os.path.dirname(path),name)
    if not os.path.isfile(place): unclear.add(name)
    return options(place,packages,seen)
def installed():
    base=os.path.join(project,'.dart_tool'); found={}
    try:
        with open(os.path.join(base,'package_config.json')) as f: data=json.load(f)
        for p in data['packages']:
            root=urllib.parse.urlsplit(urllib.parse.urljoin('file://'+urllib.parse.quote(base)+'/',p['rootUri']))
            if root.scheme=='file': found[p['name']]=os.path.join(urllib.parse.unquote(root.path),p.get('packageUri','lib/'))
    except (OSError,ValueError,KeyError,TypeError): pass
    return found
def hides(top):
    p=os.path.join(top,'.pubjailhide')
    if not os.path.lexists(p): return []
    try:
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW),'rb') as f:
            t=f.read((1<<20)+1) if stat.S_ISREG(os.fstat(f.fileno()).st_mode) else None
    except OSError: t=None
    if t is None or len(t)>1<<20: sys.exit(f'pubjail: could not read {show([os.path.relpath(p,project)])}, so the files it hides are not known. It must be a normal file')
    return [l.strip().strip('/') for l in t.decode('utf-8-sig','replace').splitlines() if l.strip() and not l.strip().startswith('#')]
missed=[]
def walk(top):
    for d,ds,fs in os.walk(top,onerror=lambda e:missed.append(e.filename)):
        if top!=project:
            ds[:]=[n for n in ds if os.path.join(d,n)!=project and (d!=top or n!='.git')]
        yield d,ds,fs
def covered(p): return any(p==q or p.startswith(q+'/') for q in [os.path.realpath(t) for t in tops]+single)
own=hides(project); used=set(); every=set(); scopes={}
def scope(d,before):
    found=hides(d); every.update((p,os.path.join(os.path.relpath(d,project),'.pubjailhide')) for p in found); return before+[(d,found)] if found else before
def outer(t):
    out=[]; d=t
    for n in os.path.relpath(project,t).split('/'): out=scope(d,out); d=os.path.join(d,n)
    return out
def same(a,p): return fnmatch.fnmatchcase(unicodedata.normalize('NFC',a),unicodedata.normalize('NFC',p))
@functools.lru_cache(None)
def ways(p):
    found={p}
    for _ in range(p.count('**/')):
        found|={w[:m.start(1)]+w[m.end(1):] for w in found for m in re.finditer(r'(?:^|(?<=/))(\*\*/)',w)}
        if len(found)>256: sys.exit(f'pubjail: {show([p])} in .pubjailhide has too many ** parts')
    return tuple(found)
def match(full,s,p): return any(fits(full,s,w) for w in ways(p))
def fits(full,s,p):
    if '/' not in p: return same(os.path.basename(full),p)
    parts=os.path.normpath(p).split('/')
    while parts and parts[0]=='..': s=os.path.dirname(s); parts=parts[1:]
    s=s.rstrip('/')+'/'; return bool(parts) and full.startswith(s) and same(full[len(s):],'/'.join(parts))
around=[x for t in tops[1:] if project.startswith(t+'/') for x in outer(t)]
hidden=[]; secret=[]; plugins=set(); packages=installed()
for top,d,ds,fs in ((t,*w) for t in tops for w in walk(t)):
    scopes[d]=(around if top==project else scope(d,[])) if d==top else scope(d,scopes[os.path.dirname(d)]); patterns=own+[p for _,x in scopes[d] for p in x]; shared=top!=project
    rel=os.path.relpath(d,top); keep=[]; inside=bool(SKIP&set(rel.split('/')))
    if inside and not patterns and not shared: ds[:]=[n for n in ds if n!='.git' and not os.path.islink(os.path.join(d,n))]; continue
    for n in ds+fs:
        full=os.path.join(d,n); r=os.path.relpath(full,project)
        hit=[p for p in own if match(full,project,p) or match(full,top,p)]+[p for s,x in scopes[d] for p in x if match(full,s,p)]
        if hit or shared and n=='.git' and n in ds:
            used.update(hit); hidden.append(r); true=os.path.realpath(os.path.join(d,n)); real=os.path.relpath(true,os.path.realpath(project))
            if real!=r and covered(true) and (set(hit)&set(own) or any(true.startswith(os.path.realpath(s)+'/') for s,x in scopes[d] for p in x if match(full,s,p))): hidden.append(real)
        elif n in ds:
            if n!='.git' and not os.path.islink(os.path.join(d,n)): keep.append(n)
        elif inside: continue
        elif like(n,SECRET) and not like(n,SAMPLE): secret.append(r)
        elif n=='analysis_options.yaml' and top==project: plugins|=options(os.path.join(d,n),packages,set())
    ds[:]=keep
if missed and (own or every): sys.exit(f'pubjail: could not look for hidden files in {show([os.path.relpath(p,project) for p in missed])}')
for p,where in [(p,'.pubjailhide') for p in own]+sorted(every):
    if p not in used: print(f'pubjail: WARNING: nothing matches {p!r} in {where}')
def files(p,look=os.walk):
    if not os.path.isdir(p): return [p]
    return [os.path.join(d,f) for d,_,fs in look(p) for f in fs]
def number(p):
    try: s=os.lstat(p)
    except OSError: return None
    return (s.st_dev,s.st_ino) if stat.S_ISREG(s.st_mode) and s.st_nlink>1 else None
twice={number(f) for h in hidden for f in files(os.path.join(project,h))}-{None}; stuck=[]
if twice:
    known=set(hidden)
    for f in [f for t in tops for f in files(t,walk)]+single:
        r=os.path.relpath(f,project)
        if number(f) in twice and not any(r==h or r.startswith(h+'/') for h in known): (stuck if r.startswith('.git/') else hidden).append(r)
if stuck: print(f'pubjail: WARNING: these hidden files have a second name (a hard link) in your .git folder, and package code may read them there: {show(stuck)}')
ADDRESS=re.compile(r'://[^/\s:@]*:[^/\s@]+@|https?://[^/\s@:]{20,}@')
def saved_in(path):
    r=subprocess.run(['/usr/bin/git','config','--file',path,'--no-includes','--list','-z'],capture_output=True,text=True,errors='replace')
    if r.returncode: return bool(re.search(r'(?i)extraheader|password=',' '.join(lines(path))))
    for item in r.stdout.split('\0'):
        key,_,value=item.partition('\n'); key=key.lower()
        if key.startswith('http.') and key.endswith('extraheader') and value or key.startswith('credential.') and 'password=' in value.lower(): return True
    return False
def tokens():
    found=[] if '.git' in hidden else logins(os.path.join(project,'.git'))
    for d,ds,_ in os.walk(project):
        r=os.path.relpath(d,project); ds[:]=[n for n in ds if os.path.normpath(os.path.join(r,n)) not in hidden]
        if '.git' in ds:
            ds.remove('.git')
            if d!=project: found+=logins(os.path.join(d,'.git'))
    for t in tops[1:]:
        for d,ds,_ in walk(t):
            ds[:]=[n for n in ds if os.path.relpath(os.path.join(d,n),project) not in hidden]
            if '.git' in ds: ds.remove('.git'); found+=logins(os.path.join(d,'.git'))
    return found
def logins(base):
    found=[]
    if os.path.islink(base) or not os.path.isdir(base): return found
    for d,ds,fs in os.walk(base):
        top='HEAD' in fs or d==base
        ds[:]=[n for n in ds if not (top and n in ('objects','refs','logs','hooks')) and not os.path.islink(os.path.join(d,n))]
        for n in fs:
            p=os.path.join(d,n)
            try: s=os.lstat(p)
            except OSError: continue
            if not stat.S_ISREG(s.st_mode): continue
            if n in ('config','config.worktree') and saved_in(p) or (top or n.startswith('config') or 'credentials' in n) and s.st_size<=1<<20 and ADDRESS.search('\n'.join(lines(p))): found.append(os.path.relpath(p,project))
    return found
GITHUB=os.environ.get('GITHUB_ACTIONS')=='true'
if token:=tokens():
    print(f'pubjail: WARNING: a password or access token is saved in {show(token)}, and package code can read it')
    if GITHUB: sys.exit('pubjail: stopped before the build. Set persist-credentials: false in every checkout step, or use actions/checkout v6 or newer')
if GITHUB and (google:=[n for n in secret if like(os.path.basename(n),('gha-creds-*.json',))]): sys.exit(f'pubjail: stopped before the build, because package code could read the Google sign-in saved in {show(google)}. Run that sign-in step after the build')
if secret: print(f'pubjail: package code can read these secret files in your project{" and the folders you allowed" if any(n.startswith("../") for n in secret) else ""}: {show(secret)}. To hide one, add it to .pubjailhide')
if any(not h.startswith('../') for h in hidden) and os.path.lexists(os.path.join(project,'.git')):
    saved=[n for c in (['log','--all','--format=','--name-only','-z','--relative'],['ls-files','-z']) for n in subprocess.run(['/usr/bin/git','-c','core.fsmonitor=false','-C',project,*c,'--',*[':(literal)'+h for h in hidden if not h.startswith('../')]],capture_output=True,text=True,errors='replace').stdout.replace('\n','').split('\0') if n]
    if saved: print(f'pubjail: WARNING: package code can still read these hidden files in your .git folder: {show(set(saved))}')
if unclear: print(f'pubjail: WARNING: could not check these files for packages that your editor would run outside pubjail: {show(unclear)}')
if plugins: print(f'pubjail: WARNING: your editor runs these packages outside pubjail, because analysis_options.yaml names them: {show(plugins)}')
if len(hidden)>3000: sys.exit(f'pubjail: {len(hidden)} files are hidden one by one, which is too many. Hide their folders instead')
if rules:
    with open(rules,'w') as f: json.dump(hidden,f)
