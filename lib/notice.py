import fnmatch,json,os,re,stat,subprocess,sys,urllib.parse
project=sys.argv[1]; rules=sys.argv[2] if len(sys.argv)>2 else None
SKIP={'.git','build','.dart_tool','Pods','.symlinks','node_modules','.gradle','ephemeral'}
SECRET=('.env','.env.*','key.properties','*.jks','*.keystore','*.p12','*.p8','*.pem','*.mobileprovision','*service-account*.json','*service_account*.json','.netrc','.npmrc','id_rsa','id_ed25519')
SAMPLE=('*.example','*.sample','*.template','*.dist')
def like(name,patterns): return any(fnmatch.fnmatchcase(name.lower(),p) for p in patterns)
def lines(p):
    try:
        with open(p,encoding='utf-8',errors='replace') as f: return f.read(1<<20).splitlines()
    except OSError: return []
def show(names):
    names=[n if n.isprintable() else ascii(n) for n in sorted(names)]
    return ', '.join(names[:5])+(f' and {len(names)-5} more' if len(names)>5 else '')
def options(path,packages,seen):
    if path in seen or len(seen)>50: return set()
    seen.add(path); found=set(); keys=[]
    for raw in lines(path):
        text=re.sub(r'(^|\s)#.*','',raw).rstrip()
        if not text.strip(): continue
        depth=len(text)-len(text.lstrip()); text=text.strip()
        while keys and (keys[-1][0]>depth or keys[-1][0]==depth and not text.startswith('- ')): keys.pop()
        where=[k for _,k in keys]; item=text[2:].strip() if text.startswith('- ') else None
        key,_,value=text.partition(':'); key=key.strip('\'"'); value=value.strip()
        if item is not None:
            if where==['analyzer','plugins']: found.add(item.partition(':')[0].strip('\'" '))
            if where==['include']: found|=include(item,path,packages,seen)
            continue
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
        return options(os.path.join(packages[package],rest),packages,seen) if package in packages else set()
    return options(os.path.join(os.path.dirname(path),name),packages,seen)
def installed():
    base=os.path.join(project,'.dart_tool'); found={}
    try:
        with open(os.path.join(base,'package_config.json')) as f: data=json.load(f)
        for p in data['packages']:
            root=urllib.parse.urlsplit(urllib.parse.urljoin('file://'+urllib.parse.quote(base)+'/',p['rootUri']))
            if root.scheme=='file': found[p['name']]=os.path.join(urllib.parse.unquote(root.path),p.get('packageUri','lib/'))
    except (OSError,ValueError,KeyError,TypeError): pass
    return found
patterns=[l.strip().strip('/') for l in lines(os.path.join(project,'.pubjailhide')) if l.strip() and not l.strip().startswith('#')]
hidden=[]; secret=[]; plugins=set(); packages=installed()
for d,ds,fs in os.walk(project):
    rel=os.path.relpath(d,project); keep=[]; inside=bool(SKIP&set(rel.split('/')))
    if inside and not patterns: ds[:]=[]; continue
    for n in ds+fs:
        r=os.path.normpath(os.path.join(rel,n))
        if any(fnmatch.fnmatchcase(r,p) or '/' not in p and fnmatch.fnmatchcase(n,p) for p in patterns):
            hidden.append(r); real=os.path.relpath(os.path.realpath(os.path.join(d,n)),os.path.realpath(project))
            if real!=r and not real.startswith('../'): hidden.append(real)
        elif n in ds:
            if (patterns or n not in SKIP) and n!='.git' and not os.path.islink(os.path.join(d,n)): keep.append(n)
        elif inside: continue
        elif like(n,SECRET) and not like(n,SAMPLE): secret.append(r)
        elif n=='analysis_options.yaml': plugins|=options(os.path.join(d,n),packages,set())
    ds[:]=keep
for p in patterns:
    if not any(fnmatch.fnmatchcase(r,p) or fnmatch.fnmatchcase(os.path.basename(r),p) for r in hidden): print(f'pubjail: WARNING: nothing matches {p!r} in .pubjailhide')
def tokens():
    base=os.path.join(project,'.git'); found=[]
    if os.path.islink(base) or not os.path.isdir(base): return found
    for d,ds,fs in os.walk(base):
        ds[:]=[n for n in ds if n not in ('objects','refs','logs','hooks') and not os.path.islink(os.path.join(d,n))]
        for n in fs:
            if n in ('config','config.worktree','credentials'):
                text='\n'.join(lines(os.path.join(d,n)))
                if n=='credentials' or re.search(r'(?im)^\s*extraheader\s*=\s*.*authorization|://[^/\s:@]*:[^/\s@]+@|https?://[^/\s@:]{20,}@',text): found.append(os.path.relpath(os.path.join(d,n),project))
    return found
if token:=tokens():
    print(f'pubjail: WARNING: a password or access token is saved in {show(token)}, and package code can read it')
    if os.environ.get('GITHUB_ACTIONS')=='true': sys.exit('pubjail: stopped before the build. Set persist-credentials: false in your checkout step, or use actions/checkout v6 or newer')
if secret: print(f'pubjail: package code can read these secret files in your project: {show(secret)}. To hide one, add it to .pubjailhide')
if hidden and os.path.lexists(os.path.join(project,'.git')):
    saved=[n for c in (['log','--all','--format=','--name-only','-z','--relative'],['ls-files','-z']) for n in subprocess.run(['/usr/bin/git','-c','core.fsmonitor=false','-C',project,*c,'--',*[':(literal)'+h for h in hidden]],capture_output=True,text=True,errors='replace').stdout.replace('\n','').split('\0') if n]
    if saved: print(f'pubjail: WARNING: package code can still read these hidden files in your .git folder: {show(set(saved))}')
def files(p):
    if not os.path.isdir(p): return [p]
    return [os.path.join(d,f) for d,_,fs in os.walk(p) for f in fs]
def linked(p):
    try: s=os.lstat(p)
    except OSError: return False
    return stat.S_ISREG(s.st_mode) and s.st_nlink>1
twice={os.path.relpath(f,project) for h in hidden for f in files(os.path.join(project,h)) if linked(f)}
if twice and sys.platform=='darwin': print(f'pubjail: WARNING: these hidden files have a second name (a hard link), and package code can still read them there: {show(twice)}')
if plugins: print(f'pubjail: WARNING: your editor runs these packages outside pubjail, because analysis_options.yaml names them: {show(plugins)}')
if rules:
    with open(rules,'w') as f: json.dump(hidden,f)
