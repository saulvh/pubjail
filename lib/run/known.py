import glob,os,re,sys
project,wanted=sys.argv[1:]; bases=set(); ends={''}
for p in glob.glob(os.path.join(glob.escape(project),'android','app','*.gradle'))+glob.glob(os.path.join(glob.escape(project),'android','app','*.gradle.kts')):
    with open(p,encoding='utf-8',errors='replace') as f: text=re.sub(r'("(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\')|/\*.*?\*/|//[^\n]*',lambda m:m[1] or ' ',f.read(),flags=re.S)
    bases|=set(re.findall(r'\bapplicationId\b\s*[=(]?\s*["\']([^"\']+)["\']',text)); ends|=set(re.findall(r'\bapplicationIdSuffix\b\s*[=(]?\s*["\']([^"\']+)["\']',text))
sys.exit(wanted not in {b+x+y for b in bases for s in ends for t in ends for x,y in ((s,t),)} | {b+'.'+x.strip('.')+('.'+y.strip('.') if y else '') for b in bases for x in ends if x for y in ends})
