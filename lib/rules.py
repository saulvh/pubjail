import json,os,re,sys,urllib.parse
FIXED=r'/([.]dart_tool|android/[.]gradle|android/app/[.]cxx|ios/Pods)'
base,hidden,project,flutter=sys.argv[1:]; sys.stdout.reconfigure(encoding='utf-8',errors='surrogateescape')
def q(p): return '"'+os.path.normpath(p).replace('\\','\\\\').replace('"','\\"')+'"'
def exact(p): return ''.join(c if c.isalnum() and c.isascii() or c in '/_-' or ord(c)>127 else '.' if c in '"\\^]' else f'[{c}]' for c in p)
def tools():
    try:
        with open(os.path.join(flutter,'packages/flutter_tools/.dart_tool/package_config.json'),encoding='utf-8') as f: roots=[p['rootUri'] for p in json.load(f)['packages']]
    except (OSError,ValueError,KeyError,TypeError): return []
    found={os.path.join(os.path.realpath(urllib.parse.unquote(r[7:])),'pubspec.yaml') for r in roots if isinstance(r,str) and r.startswith('file:///')}
    return sorted(p for p in found if os.path.isfile(p) and not os.path.islink(p) and not os.access(p,os.X_OK))
def kept():
    found={os.path.join(project,'build'):0}; skip=re.compile(FIXED+'$')
    def fail(e): raise e
    for d,ds,fs in os.walk(project,onerror=fail):
        if {'pubspec.yaml','build.gradle','build.gradle.kts'}&set(fs): found[os.path.join(d,'build')]=0
        ds[:]=[n for n in ds if n!='.git' and os.path.join(d,n) not in found and not skip.search('/'+os.path.relpath(os.path.join(d,n),project)) and not os.path.islink(os.path.join(d,n))]
    return list(found)
with open(base,encoding='utf-8') as f: out=[f.read()]
with open(hidden) as f: names=json.load(f)
out+=[f'(allow file-test-existence (literal {q(p)}))\n' for p in tools()]
out+=[f'(deny file-test-existence file-read* process-exec* (with no-report) (subpath {q(os.path.join(project,n))}))\n' for n in names]
if names:
    old='(deny file-test-existence file-read-data file-read-xattr process-exec* (with no-report) '
    out+=[f'{old}(regex #"^{exact(project)}(/.*)?{FIXED}(/|$)"))\n']+[f'{old}(subpath {q(p)}))\n' for p in kept()]
print(''.join(out))
