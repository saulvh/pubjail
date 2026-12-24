import codecs,ctypes,os,re,select,signal,subprocess,sys,time,unicodedata
keys=sys.argv[1]=='keys'; patience=60 if sys.argv[1]=='whole' else 10; command=sys.argv[2:]
CODES=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|[\x00-\x07\x0b\x0c\x0e-\x1f\x7f-\x9f]')
libc=ctypes.CDLL(None)
if sys.platform=='linux': libc.prctl(1,signal.SIGTERM)
def before():
    if sys.platform=='linux' and sys.argv[1]=='whole': libc.prctl(1,signal.SIGTERM)
    signal.pthread_sigmask(signal.SIG_UNBLOCK,STOPS)
if os.environ.get('PUBJAIL_PARENT',str(os.getppid()))!=str(os.getppid()): sys.exit(1)
STOPS=(signal.SIGINT,signal.SIGTERM,signal.SIGHUP); signal.pthread_sigmask(signal.SIG_BLOCK,STOPS)
child=subprocess.Popen(command,stdin=subprocess.PIPE if keys else None if sys.argv[1]=='whole' else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,close_fds=sys.platform=='darwin',preexec_fn=before)
stops=[]
def stop(number,frame):
    stops.append(time.monotonic())
    try: os.killpg(child.pid,signal.SIGKILL if len(stops)>2 else number)
    except (ProcessLookupError,PermissionError): pass
for n in STOPS: signal.signal(n,stop)
signal.pthread_sigmask(signal.SIG_UNBLOCK,STOPS)
outputs={p.fileno():(t,codecs.getincrementaldecoder('utf-8')('replace')) for p,t in ((child.stdout,1),(child.stderr,2))}
inputs=[0] if keys else []; terminal=keys and os.isatty(0)
ended=None
GITHUB=os.environ.get('GITHUB_ACTIONS')=='true'; held={1:'',2:''}; fresh={0:True,1:True,2:True}
def named(text): return re.sub(r'(^|[\r\n\x08])([^\S\r\n]*)(?=pubjail:)',r'\1\2build: ',text)
def clean(target,text,last=False):
    text=CODES.sub('',text)
    if sys.argv[1]!='whole' or GITHUB: text=held[target]+''.join(c for c in text if unicodedata.category(c)!='Cf')
    if not GITHUB:
        if sys.argv[1]=='whole' or not text: return text
        begins=fresh[0] or fresh[target]; start=max(text.rfind(c) for c in '\r\n\x08')+1; end=len(text)
        if not last and (start or begins) and re.fullmatch(r'[^\S\r\n]*p(u(b(j(a(il?)?)?)?)?)?',text[start:]) and end-start<1000: end=start
        held[target]=text[end:]; shown=named(text[:end]) if begins else named('.'+text[:end])[1:]
        for k in (0,target): fresh[k]=(start>0 or fresh[k]) and not text[start:end].strip(' \t')
        return shown
    end=max(text.rfind('\n'),text.rfind('\r'))+1
    if last or len(text)-end>65536: end=len(text); text+='' if text.endswith('\n') or not text else '\n'; end=len(text)
    held[target]=text[end:]
    return re.sub(r'(^|[\r\n])([^\S\r\n]*)::',r'\1\2: :',text[:end] if sys.argv[1]=='whole' else named(text[:end])).replace('##[','# #[')
def write(fd,data):
    while data: data=data[os.write(fd,data):]
while outputs:
    if ended is None and child.poll() is not None:
        ended=time.monotonic(); inputs=[]
        try: os.killpg(child.pid,signal.SIGKILL)
        except (ProcessLookupError,PermissionError): pass
    if ended is None and stops and time.monotonic()-stops[0]>patience:
        try: os.killpg(child.pid,signal.SIGKILL)
        except (ProcessLookupError,PermissionError): pass
    ready=select.select([*outputs,*inputs],[],[],0.2)[0]
    if ended is not None and (not ready or time.monotonic()-ended>3): break
    for fd in ready:
        try: data=os.read(fd,65536)
        except OSError: data=b''
        if fd==0:
            try:
                if data: write(child.stdin.fileno(),data)
                else:
                    inputs=[]; child.stdin.close()
                    if terminal: stop(signal.SIGTERM,None)
            except BrokenPipeError: inputs=[]
        elif not data: del outputs[fd]
        else:
            target,decoder=outputs[fd]
            try: write(target,clean(target,decoder.decode(data)).encode())
            except OSError: stop(signal.SIGTERM,None); del outputs[fd]
code=child.wait()
for n in held:
    if held[n]:
        try: write(n,clean(n,'',True).encode())
        except OSError: pass
try: os.killpg(child.pid,signal.SIGKILL)
except (ProcessLookupError,PermissionError): pass
sys.exit(code if code>=0 else 128-code)
