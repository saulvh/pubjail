import os,subprocess,sys,tempfile
TOOL=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lib','collect.py')
failed=0; LAST=[b'']
def check(name,want,got):
    global failed
    if want==got: print('ok   ',name)
    else: failed=1; print('FAIL ',name,'(expected',want,'got',got,')')
def put(p,text='x'):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w') as f: f.write(text)
def read(p):
    try:
        with open(p) as f: return f.read()
    except OSError: return None
def case(prepare,*wanted):
    t=tempfile.mkdtemp(dir=root); copy=t+'/base/boxes/box/project'; project=t+'/app'; os.makedirs(copy); os.makedirs(project)
    put(t+'/secret','secret'); prepare(copy,project,t)
    r=subprocess.run([sys.executable,'-I',TOOL,t+'/base','box',project,*(wanted or ['out'])],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL); code=r.returncode; LAST[0]=r.stdout
    left=[n for d,ds,fs in os.walk(project) for n in ds+fs if 'partial' in n]
    if left: check('finished app: nothing half-copied is left',[],left)
    return code,project,t
with tempfile.TemporaryDirectory(dir='/private/tmp') as root:
    def good(c,p,t): put(c+'/out/a.apk','new'); put(c+'/out/deep/b.txt'); os.symlink('a.apk',c+'/out/link'); os.chmod(c+'/out/a.apk',0o6755); put(p+'/out/old')
    code,p,t=case(good)
    check('finished app: copied into the project',(0,'new','x','new'),(code,read(p+'/out/a.apk'),read(p+'/out/deep/b.txt'),read(p+'/out/link')))
    check('finished app: old output is replaced',None,read(p+'/out/old'))
    check('finished app: special permission bits are dropped',0o755,os.stat(p+'/out/a.apk').st_mode&0o7777)
    for n in ('analysis_options.yaml','Analysis_Options.YAML','analy\u017fi\u017f_options.yaml','analysis\u200b_options.yaml','a.dart','.vscode/tasks.json','.git/config','.dart_tool/package_config.json','pubspec.yaml','x.code-workspace','HEAD','.envrc','CLAUDE.md','AGENTS.md'):
        code,p,t=case(lambda c,p,t:(put(c+'/out/a.apk'),put(c+'/out/deep/'+n)))
        check(f'finished app: {ascii(n)} is refused',(1,False),(code,os.path.exists(p+'/out')))
    for name,link in (('a link to a private file','../../../../../secret'),('an absolute link','/etc/hosts'),('a link that climbs out','deep/../../x')):
        code,p,t=case(lambda c,p,t:(put(c+'/out/deep/a'),os.symlink(link,c+'/out/l'))); check('finished app: '+name+' is refused',(1,False),(code,os.path.lexists(p+'/out')))
    def chain(c,p,t): os.makedirs(c+'/out/a/b/c'); os.symlink('../../..',c+'/out/a/b/c/up'); os.symlink('a/b/c/up/../../../x',c+'/out/l')
    code,p,t=case(chain); check('finished app: chained links that climb out are refused',(1,False),(code,os.path.lexists(p+'/out')))
    code,p,t=case(lambda c,p,t:(put(c+'/out/x'),os.makedirs(c+'/out/a/b'),os.symlink('../../x',c+'/out/a/b/l'))); check('finished app: a link to a file inside it is kept',(0,'x'),(code,read(p+'/out/a/b/l')))
    code,p,t=case(lambda c,p,t:(put(c+'/out/a'),os.chflags(c+'/out/a',2))); check('finished app: a locked file is unlocked',(0,0),(code,os.stat(p+'/out/a').st_flags)); os.chflags(t+'/base/boxes/box/project/out/a',0)
    code,p,t=case(lambda c,p,t:os.symlink(t+'/secret',c+'/out')); check('finished app: a link instead of the app is refused',(1,False),(code,os.path.lexists(p+'/out')))
    code,p,t=case(lambda c,p,t:(put(t+'/other/a.apk','secret'),os.symlink(t+'/other',c+'/build')),'build/a.apk'); check('finished app: a linked folder is not followed',(0,None),(code,read(p+'/build/a.apk')))
    code,p,t=case(lambda c,p,t:(put(c+'/build/a.apk'),os.makedirs(t+'/other'),os.symlink(t+'/other',p+'/build')),'build/a.apk'); check('finished app: is not written through an old link',(1,False),(code,os.path.exists(t+'/other/a.apk')))
    code,p,t=case(lambda c,p,t:(put(c+'/out/assets/.env'),put(c+'/out/.last_build_id'))); check('finished app: ordinary dot files are copied',(0,True),(code,os.path.exists(p+'/out/assets/.env')))
    code,p,t=case(lambda c,p,t:put(c+'/out\x1b]52;c;eA==\x07/a'),'out*'); check('finished app: control codes in a name are not printed',(0,False),(code,b'\x1b' in LAST[0]))
    code,p,t=case(lambda c,p,t:(os.mkdir(c+'/out'),os.mkfifo(c+'/out/pipe'))); check('finished app: a pipe is refused',(1,False),(code,os.path.exists(p+'/out')))
    code,p,t=case(lambda c,p,t:put(t+'/base/boxes/box/x','x'),'../x','.','/etc/hosts'); check('finished app: paths outside the project are ignored',(0,[]),(code,os.listdir(p)))
sys.exit(failed)
