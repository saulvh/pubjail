import hashlib,os,sys
SKIP={'build','.dart_tool','Pods','ephemeral','.symlinks','.cxx','.gradle','.kotlin','.git'}
out=[]
def fail(e): raise e
try:
    for d,ds,fs in os.walk(sys.argv[1],onerror=fail):
        ds[:]=[n for n in ds if n not in SKIP]
        for n in fs:
            p=os.path.join(d,n)
            if n.startswith('pubspec') and os.path.isfile(p) and not os.path.islink(p):
                with open(p,'rb') as f: out.append(hashlib.sha256(f.read()).hexdigest()+' '+ascii(p))
except OSError as e: sys.exit('pubjail: could not read '+ascii(e.filename))
print('\n'.join(sorted(out)))
