import os,pty,signal,subprocess,sys,time
screen=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'lib/screen.py'); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name); failed|=not ok
def alive(p):
    try: os.kill(p,0); return True
    except ProcessLookupError: return False
def start(**k): return subprocess.Popen([sys.executable,'-I',screen,'keys','/bin/sh','-c','echo $$; exec sleep 60'],start_new_session=True,**k)
master,slave=pty.openpty(); p=start(stdin=slave,stdout=slave,stderr=slave); os.close(slave); inner=int(os.read(master,100)); os.close(master)
try: p.wait(8)
except subprocess.TimeoutExpired: pass
check('closing the terminal stops the build',p.poll() is not None and not alive(inner))
if p.poll() is None: p.kill()
if alive(inner): os.kill(inner,signal.SIGKILL)
p=start(stdin=subprocess.DEVNULL,stdout=subprocess.PIPE); inner=int(p.stdout.readline()); time.sleep(1.5)
check('a run without a terminal keeps going',p.poll() is None and alive(inner)); p.terminate(); p.wait(15)
check('stopping it stops the build',not alive(inner))
def shown(text,on='true'): return subprocess.run([sys.executable,'-I',screen,'none',sys.executable,'-c','import os,sys,time\nfor p in sys.argv[1:]: os.write(1,bytes.fromhex(p)); time.sleep(.2)',*[p.encode().hex() for p in text]],stdin=subprocess.DEVNULL,capture_output=True,text=True,env={**os.environ,'GITHUB_ACTIONS':on}).stdout
check('GitHub: a build cannot give GitHub commands',not any(l.strip().startswith('::') or '##[' in l for l in shown(['::set-output name=a::b\n','ok\n  ::add-mask::x\r::error::y\n','x ##[error]z\n',':',':notice::split\n','#','#[debug]q\n','\x1b[1m::stop-commands::t\n\x00:\x00:warning::w\n','::last::','\n\ufeff::add-mask::b\n','#\u200b#[add-mask]c\n']).replace('\r','\n').split('\n')))
check('GitHub: a hidden first character does not help',not any(l.lstrip('\ufeff').startswith('::') for l in shown(['\ufeff\ufeff::add-mask::x\n']).split('\n'))); check('GitHub: other text stays as it was',shown(['a::b\n','std::vector\nend'])=='a::b\nstd::vector\nend\n'); check('outside GitHub nothing is held back',shown(['::a\nb'],'')=='::a\nb')
for parts in (['pubjail: x\n'],['a\npubjail: x\n'],['a\r pubjail: x\n'],['  ','pubjail: x\n'],['pub','jail: x\n'],['a\n','p','ubjail',': x'],['p\u200bubjail: x\n'],['\u202epubjail: x\n'],['\x1b[1mpub\x1b[0mjail: x\n'],['a\bpubjail: x\n'],['x','\n','\t','pubjail: x'],['xubjail: x\rpubjail: x\n'],['pux\bpubjail: x\n'],['\u3164pubjail: x\n'],['a\r','pubjail: x\n']):
    for on in ('','true'): out=shown(parts,on); check(f'a build cannot sign a line as pubjail {parts} {on}',out.replace('\r','\n').replace('\b','\n').split('\n')[-2 if out.endswith('\n') else -1].strip()=='build: pubjail: x')
def both(*parts): return subprocess.run([sys.executable,'-I',screen,'none',sys.executable,'-c','import os,sys,time\nfor p in sys.argv[1:]: os.write(int(p[0]),bytes.fromhex(p[1:])); time.sleep(.2)',*[p[0]+p[1:].encode().hex() for p in parts]],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env={**os.environ,'GITHUB_ACTIONS':''}).stdout
for parts in (('1x','2\n','1pubjail: x\n'),('2x','1\n','2pub','2jail: x\n'),('1x\n','1pub','2jail: x\n'),('1x\n','1pubjail','2: x\n')): out=both(*parts); check(f'a build cannot sign a line by using both outputs {parts}',not any(l.strip().startswith('pubjail:') for l in out.split('\n')) and 'x' in out)
for text in ('xubjail: forged\rp\n','pux\bbjail: forged\n','p\u034fubjail: x\n','p\ufe0fubjail: x\n','\u2800p\u0301ubjail: x\n','\U0001d159pubjail: x\n'): out=shown([text],''); check(f'a build cannot sign a line in a hidden way {ascii(text)}','\r' not in out and '\b' not in out and (out.startswith('build: ') or 'forged' in out))
for pad in ('\u0301','\u034f','\u3164','\u2003'): out=shown([pad*1500+'p','ubjail: forged\n'],''); check(f'a build cannot sign a line behind much padding {ascii(pad)}','build: ' in out)
check('accents and line ends stay as they were',shown(['cafe\u0301\r\nok\r','\n'],'').encode()==b'cafe\xcc\x81\nok\n')
check('other text about pubjail stays as it was',shown(['use pubjail: a\n','pub get\npubjailer\npub'],'')=='use pubjail: a\npub get\npubjailer\npub')
import tempfile,shutil
T=tempfile.mkdtemp(); notice=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'lib/notice.py')
def noticed(text,on):
    os.makedirs(T+'/.git/modules/m',exist_ok=True); open(T+'/.git/modules/m/config','w').write(text); r=subprocess.run([sys.executable,'-I',notice,T],capture_output=True,text=True,env={**os.environ,'GITHUB_ACTIONS':on}); return r.returncode,'access token' in r.stdout
for name,text in (('from an old checkout step','[http "https://github.com/"]\n\textraheader = AUTHORIZATION: basic eHg=\n'),('used as a name','[remote "o"]\n\turl = https://'+'d'*40+'@example.com/x.git\n'),('in an address','[remote "o"]\n\turl = https://me:dummy@example.com/x.git\n')):
    check(f'GitHub: a git token {name} stops the build',noticed(text,'true')==(1,True)); check(f'a git token {name} is announced',noticed(text,'')==(0,True))
for name,text in (('on one line','[http "https://e.com/"] extraheader = AUTHORIZATION: x\n'),('split over two lines','[http "https://e.com/"]\n\textraheader = \\\nAUTHORIZATION: x\n'),('in another header','[http "https://e.com/"]\n\textraheader = PRIVATE-TOKEN: x\n'),('in a helper','[credential]\n\thelper = "!f() { echo password=dummy; }; f"\n')):
    check(f'GitHub: a git token {name} stops the build',noticed(text,'true')==(1,True))
open(T+'/.git/modules/m/config','w').close(); os.makedirs(T+'/.git/modules/hooks')
for name,path,text in (('of a submodule named hooks','modules/hooks/config','[http "https://e.com/"]\n\textraheader = AUTHORIZATION: x\n'),('in a credentials file','.git-credentials','https://me:dummy@example.com\n')):
    open(T+'/.git/'+path,'w').write(text); check(f'GitHub: a git token {name} stops the build',subprocess.run([sys.executable,'-I',notice,T],capture_output=True,env={**os.environ,'GITHUB_ACTIONS':'true'}).returncode==1); os.remove(T+'/.git/'+path)
def second(*parts,text='[http "https://e.com/"]\n\textraheader = AUTHORIZATION: x\n'):
    p=os.path.join(T,*parts); os.makedirs(os.path.dirname(p)); open(os.path.dirname(p)+'/HEAD','w').close(); open(p,'w').write(text); r=subprocess.run([sys.executable,'-I',notice,T],capture_output=True,text=True,env={**os.environ,'GITHUB_ACTIONS':'true'}); shutil.rmtree(os.path.join(T,parts[0])); return r.returncode,'access token' in r.stdout
check('GitHub: a git token of a second repository in the project stops the build',second('packages','priv','.git','config')==(1,True) and second('build','priv','.git','config')==(1,True) and second('packages','priv','.git','modules','x','config')==(1,True))
check('GitHub: a second repository without a token is fine',second('packages','priv','.git','config',text='[remote "o"]\n\turl = https://github.com/a/b.git\n')==(0,False))
began=time.monotonic(); lines=shown(['\n'*60000]); check('GitHub: many blank lines do not slow the build down',time.monotonic()-began<3 and len(lines)==60000)
open(T+'/gha-creds-0123.json','w').close(); r=subprocess.run([sys.executable,'-I',notice,T],capture_output=True,text=True,env={**os.environ,'GITHUB_ACTIONS':'true'}); check('GitHub: a saved Google sign-in stops the build',r.returncode==1 and 'Google' in r.stderr); os.remove(T+'/gha-creds-0123.json')
root=os.path.dirname(os.path.dirname(notice)); P=T+'/p ##[add-mask]x\n::add-mask::y'; os.makedirs(P+'/.git'); open(P+'/pubspec.yaml','w').close(); open(P+'/##[add-mask]z.pem','w').close(); command=root+'/bin/pubjail'+('-linux' if sys.platform=='linux' else '')
r=subprocess.run([command,'flutter','build','##[add-mask]w\n::add-mask::v'],cwd=P,capture_output=True,text=True,stdin=subprocess.DEVNULL,env={'PATH':'/usr/bin:/bin','HOME':T,'PUBJAIL_HOME':T+'/h\n::add-mask::h##[add-mask]h','ANDROID_HOME':T+'/none\n::add-mask::s##[add-mask]s','GITHUB_ACTIONS':'true'}); seen=r.stdout+r.stderr
check("GitHub: pubjail's own messages cannot give GitHub commands",r.returncode!=0 and 'pubjail:' in seen and '##[' not in seen and not any(l.strip().startswith('::') for l in seen.splitlines()))
r=subprocess.run([command,'##[add-mask]w'],capture_output=True,env={'PATH':'/usr/bin:/bin','HOME':T,'GITHUB_ACTIONS':'true'}); check('GitHub: a wrong command still fails with its own code',r.returncode==2)
check('GitHub: a normal git folder is fine',noticed('[remote "o"]\n\turl = https://github.com/a/b.git\n\turl = git@github.com:a/b.git\n\turl = https://someone@example.com/a.git\n','true')==(0,False)); shutil.rmtree(T); sys.exit(failed)
