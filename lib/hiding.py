import fnmatch,os,stat
SECRET=('.env','.env.*','*.env','.envrc','key.properties','*.jks','*.keystore','*.p12','*.p8','*.pem','*.mobileprovision','gha-creds-*.json','*service-account*.json','*service_account*.json','.netrc','.npmrc','id_rsa','id_ed25519')
SAMPLE=('*.example','*.sample','*.template','*.dist')
def like(name,patterns): return any(fnmatch.fnmatchcase(name.lower(),p) for p in patterns)
def secret(name): return like(name,SECRET) and not like(name,SAMPLE)
def lines(p):
    try:
        with open(p,encoding='utf-8-sig',errors='replace') as f: return f.read(1<<20).splitlines()
    except OSError: return []
def patterns(project): return [l.strip().strip('/') for l in lines(os.path.join(project,'.pubjailhide')) if l.strip() and not l.strip().startswith('#')]
def matches(rel,p): return fnmatch.fnmatchcase(rel,p) or '/' not in p and fnmatch.fnmatchcase(os.path.basename(rel),p)
def files(p):
    if not os.path.isdir(p): return [p]
    return [os.path.join(d,f) for d,_,fs in os.walk(p) for f in fs]
def number(p):
    try: s=os.lstat(p)
    except OSError: return None
    return (s.st_dev,s.st_ino) if stat.S_ISREG(s.st_mode) and s.st_nlink>1 else None
