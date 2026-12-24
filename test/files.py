import json,os,shutil,subprocess,sys,tempfile
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.realpath(tempfile.mkdtemp()); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
def put(p,t=''):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w') as f: f.write(t)
def tool(name,*a): return subprocess.run([sys.executable,'-I',root+'/lib/'+name,*a],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
S,C,J=T+'/project',T+'/copy',T+'/copied.json'
def sync(*a):
    try: return tool('run/sync.py',S,C,J,'[]',*a).returncode
    except subprocess.TimeoutExpired: return 'waited'
put(S+'/lib/a.dart','one'); put(T+'/private.json','{"guess":[1,2]}'); sync()
put(C+'/guess'); os.remove(J); os.symlink(T+'/private.json',J); code=sync('--changes')
check('copying: a planted link gives nothing about another file away',code==0 and os.path.exists(C+'/guess') and open(T+'/private.json').read()=='{"guess":[1,2]}' and not os.path.islink(J))
os.remove(J); os.mkfifo(J); check('copying: a planted pipe does not stop a reload',sync('--changes')==0)
wrong=[]
for t in ('[1]','{"lib/a.dart":5}','{"lib/a.dart":[]}','x'): put(J,t); put(S+'/lib/a.dart','for '+t); wrong.append(sync('--changes')==0 and open(C+'/lib/a.dart').read()=='for '+t)
check('copying: wrong notes about earlier copies are ignored',all(wrong))
put(C+'/.git/hooks/post-checkout','x'); sync(); check('copying: a planted .git folder is removed',not os.path.lexists(C+'/.git'))
put(S+'/.git/HEAD'); os.symlink(T,C+'/.git'); sync(); check('copying: a planted .git link is replaced',os.readlink(C+'/.git')==S+'/.git')
G=S+'/android/app/build.gradle.kts'
def known(text,app): put(G,text); return tool('run/known.py',S,app).returncode==0
check("an app id in a comment is not yours",not known('// applicationId "com.other.app"\napplicationId = "com.example.app"\n','com.other.app') and not known('/* applicationId "com.other.app"\n*/ applicationId "com.example.app"','com.other.app'))
check('an app id next to web addresses and comments is found',known('val u = "https://example.com/x"; applicationId = "com.example.app" // mine\n','com.example.app') and known("url 'https://a.b/*'\napplicationId 'com.example.app'\n/* x */",'com.example.app'))
put(S+'/analysis_options.yaml','include: package:missing_lints/rules.yaml\n'); check('a missing included package is announced','missing_lints' in tool('notice.py',S).stdout)
put(S+'/analysis_options.yaml','include: package:flutter_lints/flutter.yaml\n'); check("Flutter's own missing lints are not announced",'could not check' not in tool('notice.py',S).stdout)
put(S+'/analysis_options.yaml','include: rules.yaml\n'); put(S+'/rules.yaml','linter:\n'); check('an included file that is there is fine','could not check' not in tool('notice.py',S).stdout)
shutil.rmtree(T); sys.exit(failed)
