import json,os,shutil,subprocess,sys,tempfile
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.realpath(tempfile.mkdtemp()); failed=0
def check(name,ok,why=''):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name+('' if ok else f' ({why})'),flush=True); failed|=not ok
def put(p,t=''):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w') as f: f.write(t)
M=T+'/mono'; W=M+'/apps/one'; B=T+'/base'; A=B+'/folders/x'; PLAN=T+'/plan'; os.makedirs(B)
def tool(mode,*a,w=W,name='folders.py'): return subprocess.run([sys.executable,'-I',root+'/lib/'+name,mode,w,*a],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=30,cwd=w,env={**os.environ,'HOME':T+'/fake/home'})
def ask(w=W):
    r=tool('check',B,A,PLAN,w=w); return r.returncode,json.load(open(PLAN)) if os.path.exists(PLAN) else [],r.stdout+r.stderr
def allow(*p,w=W): return tool('allow',B,A,*p,w=w)
def app(t): put(W+'/pubspec.yaml','name: one\n'+t)
def forget(): os.path.exists(A) and os.remove(A)
UI='dependencies:\n  ui:\n    path: ../../packages/ui\n'
put(M+'/packages/ui/pubspec.yaml','name: ui\ndependencies:\n  core:\n    path: ../core\ndev_dependencies:\n  tool:\n    path: ../../tool\n'); put(M+'/packages/core/pubspec.yaml','name: core\n'); put(M+'/tool/pubspec.yaml','name: tool\n'); put(M+'/secret/pubspec.yaml','name: secret\n'); put(T+'/fake/home/pubspec.yaml','name: h\n')
try:
    app('dependencies:\n  a: any\n  in:\n    path: packages/in\n'); put(W+'/packages/in/pubspec.yaml','name: in\n'); check('folders: a project without outside packages needs nothing',ask()==(0,[],''),ask())
    app(UI); code,plan,out=ask(); check('folders: an unapproved package stops the build with the exact command',code==1 and not plan and '  pubjail allow-folder ../../packages/core ../../packages/ui\n' in out,out); check("folders: a package's own test tools are not needed",'tool' not in out,out)
    r=allow('../../packages/ui'); code,plan,out=ask(); check('folders: allowing one package does not allow the ones it uses',code==1 and 'allow-folder ../../packages/core\n' in out,out)
    allow('../../packages/core'); code,plan,out=ask(); check('folders: only the allowed folders are opened',(code,[p[:2] for p in plan])==(0,[[M+'/packages/core',False],[M+'/packages/ui',False]]),out)
    put(W+'/allow.txt',M+'/secret'); put(W+'/.pubjail/folders/x',M+'/secret\n'); app(UI+'  secret:\n    path: ../../secret\npubjail:\n  allow-folder: ../../secret\n'); code,plan,out=ask(); check('folders: a file in the project cannot allow a folder',code==1 and not plan and 'allow-folder ../../secret\n' in out,out)
    tricks={'a flow map':'dependencies: {ui: {path: ../../packages/ui}, secret: {path: ../../secret}}\n','a flow map over lines':'dependencies: {secret: {path:\n   ../../secret}}\n','quotes':'"dependencies":\n  "secret" :\n    \'path\': "../../secret"\n','escapes':'dependencies:\n  secret:\n    "p\\u0061th": "\\u002e./../secret"\n','an unusual escape':'dependencies:\n  secret:\n    path: "\\x2e./../secret"\n','an anchor':'x: &a\n  path: ../../secret\ndependencies:\n  secret: *a\n','a merge key':'dependencies:\n  secret:\n    <<: {path: ../../secret}\n','a tag':'dependencies:\n  secret:\n    path: !!str ../../secret\n','two documents':'---\na: b\n---\ndependencies:\n  secret:\n    path: ../../secret\n','two equal keys':'dependencies:\n  secret: any\ndependencies:\n  secret:\n    path: ../../secret\n','a question mark key':'dependencies:\n  secret:\n    ? path\n    : ../../secret\n','a line separator':'dependencies:\n  a: any #\u2028  secret:\n    path: ../../secret\n','a different case':'dependencies:\n  secret:\n    path: ../../SECRET\n','an override':'dependency_overrides:\n  secret:\n    path: ../../secret\n','steps back':'dependencies:\n  secret:\n    path: ../../packages/ui/../../secret\n','a comment':'dependencies:\n  secret:\n    path: ../../packages/ui #/../../secret\n    x: y\n'}
    wrong=[]
    for name,t in tricks.items():
        app(t); code,plan,out=ask()
        if 'Traceback' in out or any(p[0] not in (M+'/packages/ui',M+'/packages/core') for p in plan): wrong.append(name)
    check('folders: no way of writing YAML opens a folder you did not allow',not wrong,wrong)
    seen=[]
    for name in ('a flow map','a flow map over lines','quotes','escapes','an override','steps back'):
        app(tricks[name]); seen.append('../../secret\n' in ask()[2])
    check('folders: usual ways of writing YAML are read',all(seen),seen)
    app(tricks['an anchor']); check('folders: a file that cannot be read is named','pubspec.yaml' in tool('unclear',B).stderr)
    put(W+'/pubspec_overrides.yaml','dependency_overrides:\n  secret:\n    path: ../../secret\n'); app(''); check('folders: pubspec_overrides.yaml is read','allow-folder ../../secret\n' in ask()[2]); os.remove(W+'/pubspec_overrides.yaml')
    app(UI+'dependency_overrides:\n  ui: any\n'); forget(); check('folders: a package that is overridden is not needed',ask()==(0,[],''),ask())
    os.symlink('../secret',M+'/packages/link'); app('dependencies:\n  s:\n    path: ../../packages/link\n'); code,plan,out=ask(); check('folders: a path through a link is refused',code==1 and 'goes through a link' in out,out)
    app('dependencies:\n  s:\n    path: ../../packages/link/../packages/ui\n'); code,plan,out=ask(); check('folders: a path that goes back out of a link is refused',code==1 and 'goes through a link' in out,out)
    os.symlink('../../../secret',W+'/packages/link'); app('dependencies:\n  s:\n    path: packages/link\n'); code,plan,out=ask(); check('folders: a link in the project that leads outside is refused',code==1 and 'goes through a link' in out,out); os.remove(W+'/packages/link')
    app(f'dependencies:\n  s:\n    path: {M}/secret\n'); check('folders: a full path is refused','is written as a full path' in ask()[2])
    odd='../../se\x1b]0;x\x07\u202ecret'; put(W+'/'+odd+'/pubspec.yaml','name: s\n'); app('dependencies:\n  s:\n    path: "../../se\\u001b]0;x\\u0007\\u202ecret"\n'); code,plan,out=ask(); check('folders: a name with control codes is refused and shown safely',code==1 and not plan and 'unusual characters' in out and '\x1b' not in out and '\u202e' not in out,ascii(out))
    r=allow(odd); check('folders: such a name cannot be allowed',r.returncode==1 and '\x1b' not in r.stderr and not os.path.exists(A),ascii(r.stderr))
    put(M+"/a b;$(id)/pubspec.yaml",'name: s\n'); app('dependencies:\n  s:\n    path: ../../a b;$(id)\n'); check('folders: the command to copy is safe to paste',"allow-folder '../../a b;$(id)'\n" in ask()[2],ask()[2])
    os.symlink(M+'/secret',M+'/packages/second'); allow('../../packages/second'); check('folders: allowing a link allows and shows the real folder',open(A).read()==M+'/secret\n'); forget()
    bad=[p for p in ('/',T,T+'/fake',T+'/fake/home',B,B+'/folders',W,W+'/packages/in',M+'/nothing',os.path.expanduser('~'),os.path.dirname(os.path.expanduser('~')),*(['/System/Volumes/Data','/System/Volumes/Data'+T,T.upper()] if sys.platform=='darwin' else [])) if allow(p).returncode!=1]
    check('folders: your home folder, its parents, the disk and pubjail\'s own folder are refused',not bad and not os.path.exists(A),bad)
    app('dependencies:\n  h:\n    path: ../../../fake/home\n'); code,plan,out=ask(); check('folders: a project that needs your home folder is refused',code==1 and 'allow-folder' not in out,out)
    put(A,T+'/fake\n'); app(''); code,plan,out=ask(); check('folders: a home folder in the saved list is refused',code==1 and not plan,out); forget()
    app(UI); allow('../../packages/ui','../../packages/core'); os.rename(M+'/packages/ui',M+'/packages/moved'); os.symlink('../secret',M+'/packages/ui'); code,plan,out=ask(); check('folders: an allowed folder that became a link is not opened',code==1 and not plan and 'is now a link' in out,out); os.remove(M+'/packages/ui'); os.rename(M+'/packages/moved',M+'/packages/ui')
    R=T+'/repo'; Z=R+'/apps/one'; put(R+'/pubspec.yaml','name: r\nworkspace:\n  - apps/one\n  - pk/*\n  - more/{x,y}\n'); put(Z+'/pubspec.yaml','name: one\nresolution: workspace\n'); put(R+'/private.txt','s')
    for n in ('pk/a','pk/b','more/x','more/z'): put(f'{R}/{n}/pubspec.yaml','name: '+os.path.basename(n)+'\nresolution: workspace\n')
    forget(); code,plan,out=ask(Z); check('folders: a workspace needs its root files and its members only','  pubjail allow-folder ../../pubspec.yaml ../../more/x ../../pk/a ../../pk/b\n' in out,out)
    allow('../../pubspec.yaml','../../more/x','../../pk/a','../../pk/b',w=Z); code,plan,out=ask(Z); check('folders: the root of a workspace is not opened as a whole',(code,[p[0] for p in plan if p[1]],out.split('\n')[0])==(0,[R],R),out)
    C=T+'/box/tree'; J=T+'/box/copied.json'
    def sync(plan,*a): return subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',Z,C,J,json.dumps({'hidden':[],'folders':plan}),*a],capture_output=True,text=True,stdin=subprocess.DEVNULL)
    put(R+'/pk/a/lib/a.dart','one'); r=sync(plan); check('folders: copies sit at the same relative paths',r.returncode==0 and open(C+Z+'/../../pk/a/lib/a.dart').read()=='one',r.stderr); check('folders: other files next to the workspace are not copied',sorted(os.listdir(C+R))==['apps','more','pk','pubspec.yaml'],os.listdir(C+R))
    put(C+R+'/pk/a/lib/a.dart','evil'); put(C+R+'/pubspec_overrides.yaml','x'); put(C+R+'/pk/a/.git/config','x'); put(C+'/.git/config','x'); put(C+T+'/build/x','x'); put(C+R+'/pk/a/.dart_tool/keep','x'); sync(plan); check('folders: the next build starts from your real files',open(C+R+'/pk/a/lib/a.dart').read()=='one' and not any(os.path.lexists(p) for p in (C+R+'/pubspec_overrides.yaml',C+R+'/pk/a/.git',C+'/.git',C+T+'/build')) and os.path.exists(C+R+'/pk/a/.dart_tool/keep') and open(R+'/pk/a/lib/a.dart').read()=='one')
    put(R+'/pk/a/lib/a.dart','two!'); sync(plan,'--changes'); check('folders: a reload copies your edits in them',open(C+R+'/pk/a/lib/a.dart').read()=='two!')
    shutil.rmtree(C+R+'/pk'); os.symlink(T+'/fake',C+R+'/pk'); put(T+'/fake/a/lib/a.dart','mine'); sync(plan); check('folders: a copy replaced by a link is never followed',open(T+'/fake/a/lib/a.dart').read()=='mine' and not os.path.islink(C+R+'/pk'))
    os.rename(R+'/pk/b',R+'/pk/old'); shutil.copytree(R+'/pk/a',R+'/pk/b'); r=sync(plan); check('folders: a folder swapped after the check is not copied',r.returncode!=0 and 'was replaced after pubjail checked it' in r.stderr,r.stderr); shutil.rmtree(R+'/pk/b'); os.symlink('../more',R+'/pk/b'); check('folders: a folder swapped for a link is not copied',sync(plan).returncode!=0); os.remove(R+'/pk/b'); os.rename(R+'/pk/old',R+'/pk/b')
    P=R+'/plugin'; Q=P+'/example'; put(P+'/pubspec.yaml','name: plugin\n'); put(P+'/lib/p.dart','p'); put(P+'/.git/config','x'); put(Q+'/pubspec.yaml','name: example\ndependencies:\n  plugin:\n    path: ../\n'); put(Q+'/lib/main.dart','m'); put(P+'/.env','s'); put(P+'/.pubjailhide','.env\n*.pem\n'); put(Q+'/.pubjailhide','../notes.txt\nkeys\n'); put(P+'/notes.txt'); put(P+'/keys/k'); put(P+'/lib/key.jks'); os.link(P+'/notes.txt',Q+'/twin.txt'); os.symlink('../keys/k',Q+'/keys')
    forget(); out=ask(Q)[2]; allow('..',w=Q); code,plan,_=ask(Q); check('folders: the example app of a plugin can use the plugin','allow-folder ..\n' in out and [p[0] for p in plan]==[P],out)
    r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',Q,T+'/hidden.json',PLAN],capture_output=True,text=True); names=json.load(open(T+'/hidden.json')); check('folders: hidden files are hidden there too',set(names)=={'../.env','../notes.txt','../keys','../keys/k','keys','twin.txt'},names); check('folders: secret files there are named','and the folders you allowed: ../lib/key.jks.' in r.stdout,r.stdout); check('folders: a useless hide line there is named',"nothing matches '*.pem' in ../.pubjailhide" in r.stdout,r.stdout)
    shutil.rmtree(T+'/box'); r=subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',Q,C,J,json.dumps({'hidden':names,'folders':plan})],capture_output=True,text=True); check('folders: the project inside such a folder is copied once, without hidden files and git',sorted(os.listdir(C+P))==['.pubjailhide','example','lib','pubspec.yaml'] and sorted(os.listdir(C+Q))==['.pubjailhide','lib','pubspec.yaml'],(r.stderr,os.listdir(C+P),os.listdir(C+Q)))
    D=T+'/changes'; go=lambda *a:subprocess.run([sys.executable,'-I',root+'/lib/changes.py',a[0],C+Q,T+'/before.json',*a[1:],C,P],capture_output=True,text=True); go('before'); put(C+P+'/lib/p.dart','evil'); put(C+R+'/new.sh'); put(C+P+'/build/x'); out=go('after',D).stdout; check('folders: changed files there are listed and marked','changed ../lib/p.dart  (other folder)' in out and 'added   ../../new.sh  (other folder)' in out and 'build/x' not in out,out)
    go('before'); shutil.move(C+T,C+'/kept'); os.symlink(T,C+T); r=go('after',D); check('folders: a copy swapped for your real folders is not listed',r.returncode==1 and 'replaced its private copy' in r.stderr,r.stderr)
    import time
    H=T+'/deep'; I=H+'/apps/one'; O=H+'/apps/other'; put(I+'/pubspec.yaml','name: one\n'); put(O+'/pubspec.yaml','name: other\n'); put(O+'/.env','s'); put(H+'/keys/k.pem','s'); os.link(H+'/keys/k.pem',O+'/twin.txt'); put(O+'/real.txt','s'); os.symlink('../apps/other/real.txt',H+'/keys/link'); put(H+'/.pubjailhide','keys/k.pem\nkeys/link\n'); wrong=[]
    def outcome(w,*allowed):
        forget(); allow(*allowed,w=w); plan=ask(w)[1]; r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',w,T+'/hidden.json',PLAN],capture_output=True,text=True)
        if r.returncode: return r,set(),set()
        names=json.load(open(T+'/hidden.json')); K=T+'/kept'; shutil.rmtree(K,ignore_errors=True); os.mkdir(K); s=subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',w,K+'/tree',K+'/j',json.dumps({'hidden':names,'folders':plan})],capture_output=True,text=True)
        return s,set(names),{os.path.relpath(os.path.join(d,f),K+'/tree'+T) for d,_,fs in os.walk(K+'/tree'+T) for f in fs}
    for line in ('../other/.env','../../apps/other/.env'):
        for a in ('../other','../..'):
            put(I+'/.pubjailhide',line+'\n'); r,names,copied=outcome(I,a)
            if r.returncode or '../other/.env' not in names or 'deep/apps/other/.env' in copied or 'deep/apps/other/pubspec.yaml' not in copied: wrong.append((line,a,names))
    check('folders: a hide line works however its path is written',not wrong,wrong)
    check('folders: a second name of a hidden file is not copied',not copied&{'deep/apps/other/twin.txt','deep/apps/other/real.txt','deep/keys/k.pem','deep/keys/link'},copied)
    put(I+'/sub/.pubjailhide','own.txt\n'); put(I+'/sub/own.txt','s'); put(I+'/own.txt','s'); put(O+'/deps/x/.git/config','s'); put(O+'/cl\u00e9.txt','s'); put(I+'/.pubjailhide','cle\u0301.txt\n'); r,names,copied=outcome(I,'../..')
    check('folders: a .pubjailhide in a folder of the project counts',{'sub/own.txt'}==names&{'sub/own.txt','own.txt'} and 'deep/apps/one/sub/own.txt' not in copied,names); check('folders: accents match in both ways of writing them',any(n.endswith('.txt') and 'cl' in n for n in names),names)
    check('folders: nested git folders are not copied',not any('.git' in p.split('/') for p in copied),copied); late=O+'/late/.git/config'; put(late,'s'); names=json.load(open(T+'/hidden.json')); s=subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',I,T+'/kept/tree',T+'/kept/j',json.dumps({'hidden':names,'folders':json.load(open(PLAN))})],capture_output=True,text=True); check('folders: a git folder that appears later is not copied either',s.returncode==0 and not os.path.lexists(T+'/kept/tree'+late),s.stderr)
    base2=T+'/base.sb'; put(base2,'(version 1)\n(allow default)\n(deny file-read* (subpath "/nowhere"))\n'); lines=[subprocess.run([sys.executable,'-I',root+'/lib/folders.py','rules',I,B,base2,T+'/hidden.json',PLAN],capture_output=True,env={**os.environ,'LC_ALL':l}).stdout for l in ('en_US.UTF-8','en_US.ISO8859-1','C')]; check('folders: the rules do not depend on the language settings',lines[0]==lines[1]==lines[2] and 'cl\u00e9.txt'.encode() in lines[0],lines)
    if sys.platform=='darwin': put(T+'/base/late.sb'); open(T+'/base/late.sb','wb').write(lines[0]); got=[subprocess.run(['/usr/bin/sandbox-exec','-f',T+'/base/late.sb','/bin/cat',p],capture_output=True).returncode for p in (late,O+'/pubspec.yaml',O+'/cl\u00e9.txt')]; check('folders: the sandbox closes git folders that appear later',got==[1,0,1],got)
    L=T+'/plain'; put(L+'/pubspec.yaml','name: p\n'); put(L+'/vendor/.git/token','s'); os.link(L+'/vendor/.git/token',L+'/twin'); put(L+'/.pubjailhide','vendor\n'); forget(); os.path.exists(PLAN) and os.remove(PLAN); r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',L,T+'/hidden.json'],capture_output=True,text=True); check('hidden: a second name of a file in a hidden git folder is hidden too','twin' in json.load(open(T+'/hidden.json')),r.stdout+r.stderr)
    put(L+'/build/.env','s'); os.chmod(L+'/build',0o311); r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',L,T+'/hidden.json'],capture_output=True,text=True); os.chmod(L+'/build',0o755); check('hidden: a folder that cannot be listed stops the build',r.returncode==1 and 'could not look for hidden files in build' in r.stderr,r.stderr)
    def seek(*w): r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',w[0],T+'/hidden.json'],capture_output=True,text=True); return r,json.load(open(T+'/hidden.json')) if not r.returncode else None
    G=T+'/quiet'; put(G+'/pubspec.yaml','name: q\n'); [(put(f'{G}/{d}/.pubjailhide','k.txt\n'),put(f'{G}/{d}/k.txt','s')) for d in ('lib/build','Pods/x','node_modules','lib/.gradle')]; r,n=seek(G); check('hidden: a .pubjailhide in any project folder counts, also with none above it',n is not None and set(n)=={d+'/k.txt' for d in ('lib/build','Pods/x','node_modules','lib/.gradle')},(n,r.stderr))
    put(G+'/a.pem','s'); put(G+'/x/y/a.pem','s'); put(G+'/c/d.key','s'); put(G+'/x/c/d.key','s'); put(G+'/.pubjailhide','**/a.pem\n**/c/d.key\n'); r,n=seek(G); check('hidden: a pattern that starts with **/ also hides the file at the top',n is not None and {'a.pem','x/y/a.pem','c/d.key','x/c/d.key'}<=set(n),(n,r.stderr))
    put(G+'/a/s.key','s'); put(G+'/a/x/s.key','s'); put(G+'/a/x/y/s.key','s'); put(G+'/b/s.key','s'); put(G+'/.pubjailhide','a/**/s.key\n'); r,n=seek(G); check('hidden: ** in the middle of a pattern also stands for no folder',n is not None and set(n)-{'lib/build/k.txt','Pods/x/k.txt','node_modules/k.txt','lib/.gradle/k.txt'}=={'a/s.key','a/x/s.key','a/x/y/s.key'},(n,r.stderr))
    put(G+'/.pubjailhide','**/'*40+'x\n'); began=time.monotonic(); r,n=seek(G); check('hidden: a pattern with many ** does not hang',time.monotonic()-began<10,(r.returncode,r.stderr))
    put(G+'/pubspec.lock','s'); put(G+'/sub/.pubjailhide','l\nin\n'); put(G+'/sub/real','s'); os.symlink('../pubspec.lock',G+'/sub/l'); os.symlink('real',G+'/sub/in'); os.remove(G+'/.pubjailhide'); r,n=seek(G); check('hidden: a .pubjailhide in a folder cannot hide files outside that folder',n is not None and {'sub/l','sub/in','sub/real'}<=set(n) and 'pubspec.lock' not in n,(n,r.stderr)); shutil.rmtree(G+'/sub')
    put(G+'/.git/config','[http]\n\textraheader = AUTH x\n'); r,n=seek(G); before=r.stdout; put(G+'/.pubjailhide','.git\n'); r,n=seek(G); check('hidden: no token warning for a .git folder that you hid','access token' in before and 'access token' not in r.stdout and '.git' in (n or ()),(before,r.stdout))
    put(L+'/other','s'); os.remove(L+'/.pubjailhide'); os.symlink('other',L+'/.pubjailhide'); r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',L,T+'/hidden.json'],capture_output=True,text=True); check('hidden: a .pubjailhide that is a link is refused',r.returncode==1 and 'must be a normal file' in r.stderr,r.stderr); os.remove(L+'/.pubjailhide')
    E=T+'/end'; F=T+'/victim'; put(E+'/pubspec.yaml','name: e\n'); put(E+'/gone/x','old'); [put(F+'/'+n,'mine') for n in ('x','keep','dir/y')]; copying=lambda:subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',E,T+'/endbox/copy',T+'/endbox/j','[]'],capture_output=True,text=True); os.mkdir(T+'/endbox'); copying(); shutil.rmtree(E+'/gone'); shutil.rmtree(T+'/endbox/copy/gone'); os.symlink(F,T+'/endbox/copy/gone')
    with open(T+'/endbox/j') as f: listed=json.load(f)
    with open(T+'/endbox/j','w') as f: json.dump({**listed,'../../victim/keep':[[33188,1,1,1],None],F+'/dir':[[33188,1,1,1],None]},f)
    r=copying(); check('the copy step deletes nothing outside its copy',r.returncode==0 and 'gone/x' in listed and all(os.path.exists(F+'/'+n) for n in ('x','keep','dir/y')) and not os.path.lexists(T+'/endbox/copy/gone'),r.stderr)
    N=T+'/near'; put(N+'/app/pubspec.yaml','name: app\n'); put(N+'/ui/pubspec.yaml','name: ui\n'); put(N+'/ui/lib/a.dart','a'); put(N+'/ui/sub/.git','gitdir: ../../x\n'); put(N+'/ui/sub/b.dart','b'); [put(f'{N}/ui/pk/{d}/old','s') for d in ('android/.gradle','android/app/.cxx','ios/Pods','build')]; put(N+'/ui/pk/pubspec.yaml','name: pk\n'); os.mkdir(T+'/nearbox'); s=os.lstat(N+'/ui')
    r=subprocess.run([sys.executable,'-I',root+'/lib/run/sync.py',N+'/app',T+'/nearbox/copy',T+'/nearbox/j',json.dumps({'hidden':[],'folders':[[N+'/ui',False,s.st_dev,s.st_ino]]})],capture_output=True,text=True); got={os.path.relpath(os.path.join(d,f),T+'/nearbox/copy'+N) for d,_,fs in os.walk(T+'/nearbox/copy') for f in fs}; check('folders: a .git file and the build folders of nested packages are not copied',r.returncode==0 and got=={'app/pubspec.yaml','ui/pubspec.yaml','ui/lib/a.dart','ui/sub/b.dart','ui/pk/pubspec.yaml'},(r.stderr,got))
    put(T+'/sites','x'); x=subprocess.Popen(['/bin/sh','-c','"$0" -I "$1" "$2" "$2" "$3/log" "$3/port" "$3/store" & echo $!; wait',sys.executable,root+'/lib/proxy.py',T+'/sites',T],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True); pid=int(x.stdout.readline()); end=time.time()+20
    while not os.path.exists(T+'/port') and time.time()<end: time.sleep(.1)
    def lives():
        try: os.kill(pid,0); return True
        except OSError: return False
    began=lives(); x.kill(); x.wait(); end=time.time()+15
    while lives() and time.time()<end: time.sleep(.2)
    check('the download proxy stops when pubjail is killed',began and not lives(),(began,lives()))
    [put(f'{L}/many/{i}.pem') for i in range(3001)]; put(L+'/.pubjailhide','*.pem\n'); r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',L,T+'/hidden.json'],capture_output=True,text=True); check('hidden: too many hidden files stop the build with a clear message',r.returncode==1 and 'Hide their folders instead' in r.stderr,r.stderr)
    def notice(w): r=subprocess.run([sys.executable,'-I',root+'/lib/notice.py',w,T+'/hidden.json',PLAN],capture_output=True,text=True); return r,set(json.load(open(T+'/hidden.json'))) if not r.returncode else set()
    V=T+'/nest'; N=V+'/apps/one'; put(N+'/pubspec.yaml','name: one\ndependencies:\n  all:\n    path: ../../packages\n'); put(V+'/packages/pubspec.yaml','name: all\n'); put(V+'/packages/ui/pubspec.yaml','name: ui\n'); put(V+'/packages/ui/.pubjailhide','notes.txt\nsub/deep.txt\n')
    for n in ('notes.txt','sub/deep.txt','sub/notes.txt','open.txt','sub/.git/config','build/notes.txt'): put(V+'/packages/ui/'+n,'x')
    put(V+'/packages/build/x/.pubjailhide','k.txt\n'); put(V+'/packages/build/x/k.txt'); put(V+'/packages/notes.txt')
    forget(); allow('../../packages/ui',w=N); allow('../../packages',w=N); ask(N); r,names=notice(N); check('folders: a .pubjailhide in a folder inside an allowed one still counts',names=={'../../packages/'+n for n in ('ui/notes.txt','ui/sub/deep.txt','ui/sub/notes.txt','ui/sub/.git','ui/build/notes.txt','build/x/k.txt')},(names,r.stdout+r.stderr))
    put(P+'/.pubjailhide','.env\nexample/token.txt\nexample/key\n'); put(Q+'/token.txt','s'); put(Q+'/key/a','s'); put(Q+'/lib/token.txt','x'); forget(); allow('..',w=Q); ask(Q); r,names=notice(Q); check('folders: the .pubjailhide of a folder around the project counts in the project',{'token.txt','key'}<=names and 'lib/token.txt' not in names and 'nothing matches' not in r.stdout.replace("'../notes.txt'",'').split('example/')[0],(names,r.stdout))
    wrong=[]
    for name,make in (('a folder',lambda p:os.mkdir(p)),('a link to nothing',lambda p:os.symlink('gone',p)),('a pipe',lambda p:os.mkfifo(p)),('too large',lambda p:put(p,'#'*(1<<20)+'\nx'))):
        for p in (N+'/.pubjailhide',V+'/packages/.pubjailhide'):
            make(p); forget(); allow('../../packages',w=N); ask(N); r,_=notice(N)
            if not r.returncode or 'could not read' not in r.stderr: wrong.append((name,p[len(V):]))
            os.rmdir(p) if os.path.isdir(p) else os.remove(p)
    check('folders: a .pubjailhide that cannot be read stops the build',not wrong,wrong)
    X=T+'/far'; put(X+'/bank/pubspec.yaml','name: bank\n'); G=T+'/ws'; put(G+'/in/a/pubspec.yaml','name: a\nresolution: workspace\n'); put(G+'/in/b/pubspec.yaml','name: b\nresolution: workspace\n'); os.symlink('../far',G+'/lnk'); found=[]
    for t in ('lnk/**','lnk/bank','{..,x}/far/**','{..,x}/{far,x}/bank','{'+T+',x}/far/*','**/bank'):
        put(G+'/pubspec.yaml',f'name: g\nworkspace:\n  - "{t}"\n'); forget(); out=ask(G)[2]
        if 'bank' in out: found.append(t)
    check('folders: a workspace list cannot reach folders outside it',not found,found)
    put(G+'/pubspec.yaml','name: g\nworkspace:\n  - "{in,in}/{a,b}"\n'); put(G+'/app/pubspec.yaml','name: app\nresolution: workspace\n'); forget(); out=ask(G+'/app')[2]; check('folders: a workspace list with several choices is read','allow-folder ../pubspec.yaml ../in/a ../in/b\n' in out,out)
    slow=[]
    for name,t in (('choices','name: g\nworkspace:\n  - "'+'{a,b}'*22+'"\n'),('a long list','name: g\nx: [\n'+'  a,\n'*20000+']\n'),('stars','name: g\nworkspace:\n  - "'+'**/'*12+'x"\n')):
        put(G+'/pubspec.yaml',t); began=time.monotonic(); r=tool('unclear',B,w=G); took=time.monotonic()-began
        if took>8 or name!='stars' and 'pubspec.yaml' not in r.stderr: slow.append((name,round(took,1),r.stderr[-200:]))
    check('folders: a pubspec.yaml cannot keep pubjail busy',not slow,slow)
    os.makedirs(M+'/odd/pubspec.yaml'); r=allow('../../odd/pubspec.yaml'); check('folders: a folder called pubspec.yaml is named as a folder','the other pubspec files' not in r.stdout,r.stdout)
finally: shutil.rmtree(T)
sys.exit(failed)
