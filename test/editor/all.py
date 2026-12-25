import os,re,subprocess,sys,tempfile
here=os.path.dirname(os.path.abspath(__file__)); PARTS=('messages','units','places','nested','windows','doctor')
running=[(n,o:=tempfile.TemporaryFile('w+'),subprocess.Popen(['/usr/bin/python3','-I',f'{here}/{n}.py',*(sys.argv[1:] if n=='units' else [])],stdout=o,stderr=subprocess.STDOUT)) for n in PARTS]
failed=[]; count=0
for n,o,p in running:
    code=p.wait(); o.seek(0); t=o.read(); print(t,end=''); count+=sum(l.startswith('ok ') for l in t.split('\n'))
    if code or not re.search('^ok ',t,re.M) or re.search('^FAIL',t,re.M): failed.append(n)
print(f'{count} ok'+(', failed: '+', '.join(failed) if failed else '')); sys.exit(bool(failed))
