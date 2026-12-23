import json,os,re,subprocess,sys
mode,store=sys.argv[1:3]
command=sys.argv[3:] or ['/bin/launchctl','print-disabled',f'gui/{os.getuid()}']
r=subprocess.run(command,capture_output=True,text=True,errors='replace')
if r.returncode: sys.exit('pubjail: WARNING: could not list your background services')
now=dict(re.findall(r'^\s*"([^"\n]+)" => (\w+)\s*$',r.stdout,re.M))
if mode=='before':
    with open(store,'w') as f: json.dump(now,f)
    sys.exit()
with open(store) as f: old=json.load(f)
os.remove(store)
show=lambda n:n if n.isprintable() else ascii(n)
for word in ('disabled','enabled'):
    names=[show(n) for n in sorted(now) if now[n]==word and old.get(n,'enabled')!=word]
    if names: print(f'pubjail: WARNING: these background services of your Mac were {word} during the build: {", ".join(names)}. If you did not do that, a package may have. To undo it: launchctl {"enable" if word=="disabled" else "disable"} gui/{os.getuid()}/NAME')
