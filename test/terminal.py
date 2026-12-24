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
check('GitHub: a build cannot give GitHub commands',not any(l.strip().startswith('::') or '##[' in l for l in shown(['::set-output name=a::b\n','ok\n  ::add-mask::x\r::error::y\n','x ##[error]z\n',':',':notice::split\n','#','#[debug]q\n','\x1b[1m::stop-commands::t\n\x00:\x00:warning::w\n','::last::']).replace('\r','\n').split('\n')))
check('GitHub: other text stays as it was',shown(['a::b\n','std::vector\nend'])=='a::b\nstd::vector\nend\n'); check('outside GitHub nothing is held back',shown(['::a\nb'],'')=='::a\nb')
import tempfile,shutil
T=tempfile.mkdtemp(); notice=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'lib/notice.py')
def noticed(text,on):
    os.makedirs(T+'/.git/modules/m',exist_ok=True); open(T+'/.git/modules/m/config','w').write(text); r=subprocess.run([sys.executable,'-I',notice,T],capture_output=True,text=True,env={**os.environ,'GITHUB_ACTIONS':on}); return r.returncode,'access token' in r.stdout
for name,text in (('from an old checkout step','[http "https://github.com/"]\n\textraheader = AUTHORIZATION: basic eHg=\n'),('used as a name','[remote "o"]\n\turl = https://'+'d'*40+'@example.com/x.git\n'),('in an address','[remote "o"]\n\turl = https://me:dummy@example.com/x.git\n')):
    check(f'GitHub: a git token {name} stops the build',noticed(text,'true')==(1,True)); check(f'a git token {name} is announced',noticed(text,'')==(0,True))
check('GitHub: a normal git folder is fine',noticed('[remote "o"]\n\turl = https://github.com/a/b.git\n\turl = git@github.com:a/b.git\n\turl = https://someone@example.com/a.git\n','true')==(0,False)); shutil.rmtree(T); sys.exit(failed)
