import re
COMMANDS={'dart.goToLocation','dart.edit.codeAction.apply','dart.edit.sortMembers','dart.edit.organizeImports','dart.edit.fixAll','dart.edit.fixAllInWorkspace','dart.edit.fixAllInWorkspace.preview','dart.edit.sendWorkspaceEdit','dart.logAction','refactor.perform','refactor.validate','dart.refactor.add_constructor_name','dart.refactor.convert_all_formal_parameters_to_named','dart.refactor.convert_selected_formal_parameters_to_named','dart.refactor.move_selected_formal_parameters_left','dart.refactor.move_top_level_to_file','dart.refactor.remove_constructor_name'}
NOTHING=object(); YAML=('**/pubspec.yaml','**/analysis_options.yaml','**/lib/{fix_data.yaml,fix_data/**.yaml}')
def known(f):
    if not isinstance(f,dict) or f.get('scheme')!='file' or not set(f)<={'scheme','language','pattern'}: return False
    if 'pattern' in f: return f['pattern'] in YAML and f.get('language','yaml')=='yaml' if isinstance(f['pattern'],str) else False
    return f.get('language')=='dart'
def selector(value):
    kept=[f for f in value if known(f)] if isinstance(value,list) else []
    return kept or NOTHING
def renamed(value): return ([f for f in value if f in ({'scheme':'file','pattern':{'glob':'**/*.dart','matches':'file'}},{'scheme':'file','pattern':{'glob':'**/','matches':'folder'}})] if isinstance(value,list) else []) or NOTHING
GIVE=(bool,{'documentSelector':selector})
CAPABILITIES={**{n+'Provider':GIVE for n in ('callHierarchy','color','definition','documentFormatting','documentHighlight','documentRangeFormatting','documentSymbol','foldingRange','hover','implementation','inlineValue','references','selectionRange','typeDefinition','typeHierarchy','workspaceSymbol')},
    'codeActionProvider':(bool,{'codeActionKinds':[str],'resolveProvider':bool}),'codeLensProvider':{'resolveProvider':bool},'renameProvider':(bool,{'prepareProvider':bool}),'documentLinkProvider':{'resolveProvider':bool},'inlayHintProvider':(bool,{'resolveProvider':bool}),
    'completionProvider':{'resolveProvider':bool,'triggerCharacters':[str],'allCommitCharacters':[str],'completionItem':{'labelDetailsSupport':bool}},
    'documentOnTypeFormattingProvider':{'firstTriggerCharacter':str,'moreTriggerCharacter':[str]},'signatureHelpProvider':{'triggerCharacters':[str],'retriggerCharacters':[str]},
    'semanticTokensProvider':{'legend':{'tokenTypes':[str],'tokenModifiers':[str]},'full':(bool,{'delta':bool}),'range':bool,'documentSelector':selector},'textDocumentSync':(int,{'openClose':bool,'change':int}),
    'workspace':{'workspaceFolders':{'supported':bool,'changeNotifications':(bool,str)},'fileOperations':{'willRename':{'filters':renamed}}},
    'experimental':{'updateDiagnosticInformation':{},'textDocument':{'super':{},'augmented':{},'augmentation':{}}}}
def options(provider):
    shape=CAPABILITIES[provider]; return next((w for w in shape if isinstance(w,dict)),{}) if isinstance(shape,tuple) else shape
REGISTER={'textDocument/didOpen':{},'textDocument/didClose':{},'textDocument/didChange':{'syncKind':int},**{'textDocument/'+n:options(n+'Provider') for n in ('hover','completion','inlayHint','inlineValue','signatureHelp','references','documentHighlight','documentLink','documentSymbol','definition','typeDefinition','implementation','codeAction','codeLens','rename','foldingRange','selectionRange','semanticTokens')},
    'textDocument/documentColor':{},'textDocument/formatting':{},'textDocument/rangeFormatting':{},'textDocument/onTypeFormatting':options('documentOnTypeFormattingProvider'),'textDocument/prepareCallHierarchy':{},'textDocument/prepareTypeHierarchy':{}}
def registration(r):
    if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not isinstance(r.get('method'),str): return None
    method=r['method']; given=r.get('registerOptions')
    if method=='workspace/didChangeConfiguration':
        if given is not None and (not isinstance(given,dict) or given.get('section','dart')!='dart'): return None
        kept={'section':'dart'}
    elif method=='workspace/willRenameFiles':
        kept=pick(given,{'filters':renamed})
        if kept is NOTHING or not kept: return None
    elif method in REGISTER:
        kept=pick(given,{**REGISTER[method],'documentSelector':selector})
        if kept is NOTHING or 'documentSelector' not in kept: return None
    else: return None
    return {'id':r['id'],'method':method,'registerOptions':kept}
def pick(value,wanted):
    if wanted in (selector,renamed): return wanted(value)
    if isinstance(wanted,tuple): return next((v for v in (pick(value,w) for w in wanted) if v is not NOTHING),NOTHING)
    if isinstance(wanted,dict): return {k:v for k,v in ((k,pick(value[k],w)) for k,w in wanted.items() if k in value) if v is not NOTHING} if isinstance(value,dict) else NOTHING
    if isinstance(wanted,list): return [v for v in (pick(i,wanted[0]) for i in value) if v is not NOTHING] if isinstance(value,list) else NOTHING
    return value if type(value) is wanted else NOTHING
def welcome(result):
    if not isinstance(result,dict) or not isinstance(result.get('capabilities'),dict): return {'capabilities':{}},set()
    given=result['capabilities'].get('executeCommandProvider'); given=given.get('commands') if isinstance(given,dict) else None
    names=[c for c in given if isinstance(c,str) and c in COMMANDS] if isinstance(given,list) else []
    out={'capabilities':{**pick(result['capabilities'],CAPABILITIES),'executeCommandProvider':{'commands':names}}}; about=pick(result.get('serverInfo'),{'name':str,'version':str})
    if about is not NOTHING: out['serverInfo']=about
    return out,set(names)
ADDRESS=re.compile(r'(uri|url|href|target)$',re.I); FLAGS={'isTrusted','supportHtml','supportThemeIcons','baseUri'}; TEXT={'contents','value','documentation','message','tooltip'}; OPAQUE={'data','arguments','newText','insertText'}
SCHEME=r'(?!(?:https|file):)[A-Za-z][A-Za-z0-9+.\-\\]*'
LINK=re.compile(r'(\][(:][\s>]*<?[\s>]*|<|(?:href|src)[\s>]*=[\s>]*["\']?[\s>]*)('+SCHEME+r'):(?=\S)',re.I); RISKY=re.compile(r'(?<![A-Za-z0-9+.\-])(command|vscode[A-Za-z0-9+.\-\\]*|javascript|vbscript|data|mailto)\\?:(?=\S)',re.I); ENTITY=re.compile(r'&(?=#|colon;|tab;|newline;)',re.I)
def address(value): return isinstance(value,str) and value.startswith(('https://','file:///')) and not re.search(r'[\x00-\x20]',value)
LOADER=re.compile(r'<(?=(?:(?:img|image|picture|source|video|audio|track|svg|use|iframe|frame|object|embed|link|input|meta|base|body)[\s/]|style[\s/>]))',re.I)
LOADS=re.compile(r'(?:src|srcset|poster|background|style)[\s>]*=',re.I); TAG=re.compile(r'<(?=[A-Za-z][^\s/>]*[\s/])')
def still(text):
    if re.search(r'\][(\[:]',text): text=text.replace('![','! [')
    text=LOADER.sub('< ',text); last=max((m.start() for m in LOADS.finditer(text)),default=0)
    return TAG.sub('< ',text[:last])+text[last:]
def plain(text): return still(links(text))
def links(text): return RISKY.sub(r'\1 :',LINK.sub(r'\1\2 :',ENTITY.sub('&amp;',text)))
def clean(value,key=None):
    if isinstance(value,str): return plain(value) if key in TEXT else value
    if isinstance(value,list): return [clean(v,key) for v in value]
    if not isinstance(value,dict): return value
    out={}
    for k,v in value.items():
        if k in FLAGS and not (k=='baseUri' and address(v)): continue
        if k=='codeDescription' and not (isinstance(v,dict) and address(v.get('href'))): continue
        out[k]=v if k in OPAQUE else clean(v,k)
    return out
def stray(value): return next((f'the address {v}' for k,v in value.items() if ADDRESS.search(k) and isinstance(v,str) and not address(v)),None)
