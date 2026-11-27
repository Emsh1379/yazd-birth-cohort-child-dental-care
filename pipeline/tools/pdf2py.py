"""Rebuild .py files from a code-listing PDF (monospace code, wrapped at ~123 chars without markers).
Usage: python -I pdf2py.py <pdf> <out dir>"""
import sys, os, re, ast, io, tokenize, pymupdf
sys.stdout.reconfigure(encoding='utf-8')
pdf, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = pymupdf.open(pdf)
items = []   # ('code', text) or ('head', text)
for pg in d:
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            sp = l['spans']
            if not sp: continue
            t = ''.join(s['text'] for s in sp)
            f = sp[0]['font']
            if 'Mono' in f: items.append(('code', t))
            elif 'Bold' in f and round(sp[0]['size']) == 11: items.append(('head', t.strip()))
            else: items.append(('other', t))
files, cur = {}, None
for k, t in items:
    if k == 'head' and t.endswith('.py'): cur = t; files[cur] = []
    elif k == 'code' and cur: files[cur].append(t)

def complete(lines):
    """True if the source so far tokenizes to the end (no open bracket or string)."""
    src = chr(10).join(lines) + chr(10)
    try:
        for _ in tokenize.generate_tokens(io.StringIO(src).readline): pass
        return True
    except Exception:
        return False

def plausible(s):
    """Could this column-0 fragment be a real statement on its own?"""
    try: tree = ast.parse(s.strip())
    except SyntaxError:
        # the fragment may itself be wrapped: accept an assignment/call/keyword start that is only unfinished
        if re.match(r"^(def|class|for|if|elif|else|while|with|try|except|finally)\b.*:\s*(#.*)?$", s): return True   # block header
        if complete([s]): return False
        return re.match(r"^(def |class |for |if |with |return |import |from |print\(|[A-Za-z_][\w\.]*((\[[^\]]*\])|(\.\w+))*\s*(=|\+=|\())", s) is not None
    if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr) and not isinstance(tree.body[0].value, (ast.Call, ast.Await, ast.Constant)):
        return False
    if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) and not isinstance(tree.body[0].value.value, str):
        return False
    return True

report = {}
for name, raw in files.items():
    lines = [raw[0]]; last = raw[0]
    for nxt in raw[1:]:
        prev = last
        join = False
        if len(prev) >= 119 and nxt[:1] != ' ':
            word = lambda ch: ch.isalnum() or ch == '_'
            if len(prev) >= 122 and (prev.endswith(' ') or (word(prev[-1]) and (word(nxt[0]) or nxt[0] in '(['))
                                     or nxt[0] in '.,)]}'):
                join = True   # cut mid-token, or a break after a space (the browser keeps the space on the first line)
            elif not complete(lines): join = True
            elif not plausible(nxt): join = True
        if join: lines[-1] = lines[-1] + nxt
        else: lines.append(nxt)
        last = nxt
    src = '\n'.join(lines) + '\n'
    try: ast.parse(src); ok = 'OK'
    except SyntaxError as e: ok = f'SYNTAX ERROR line {e.lineno}: {e.msg}'
    open(os.path.join(out, name), 'w', encoding='utf-8', newline='\n').write(src)
    report[name] = (len(raw), len(lines), ok)
for n, r in report.items(): print(f'{n:28s} pdf lines {r[0]:4d} -> {r[1]:4d}  {r[2]}')
