"""从唯一权威源稿讲义.md导出PDF；需要Python markdown-it-py及XeLaTeX。"""
from pathlib import Path
import re,sys,subprocess,shutil,json,os
from urllib.parse import unquote
from markdown_it import MarkdownIt
ROOT=Path(__file__).resolve().parents[1]
book = len(sys.argv)>1 and sys.argv[1]=='--题册'
name = '题目与解答' if book else '讲义'
WORK = ROOT/'附件'/'题册构建临时' if book else ROOT/'附件'/'构建临时'
WORK.mkdir(parents=True,exist_ok=True)
source=(ROOT/(name+'.md')).read_text(encoding='utf8')
raw={};math={}
def protect_raw(m):
 key=f'CIRRAW{len(raw):05d}';raw[key]=m[1];return '\n\n'+key+'\n\n'
source=re.sub(r'```(?:\{=latex\}|latex|tex)\s*\n(.*?)\n```',protect_raw,source,flags=re.S)
def protect_math(m):
 key=f'CIRMATH{len(math):05d}';math[key]=m[0];return key
source=re.sub(r'\$\$.*?\$\$|(?<!\\)\$[^$\n]+?(?<!\\)\$|\\\[.*?\\\]|\\\(.*?\\\)',protect_math,source,flags=re.S)
def esc(s):
 if '√' in s:raise ValueError('请将根号及其被开方量写为 LaTeX 数学公式')
 s=s.replace('Ⅰ','I')
 s=''.join({'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}.get(c,c) for c in s)
 s=s.replace('★',r'\ensuremath{\bigstar}').replace('↔',r'\ensuremath{\leftrightarrow}')
 s=s.replace('ⱼ',r'$_{j}$').replace('₋',r'$_{-}$').replace('Σ',r'$\sum$').replace('↑',r'$\uparrow$').replace('↓',r'$\downarrow$').replace('←',r'$\leftarrow$')
 s=s.replace('≤',r'$\le$').replace('≥',r'$\ge$').replace('→',r'$\to$').replace('π',r'$\pi$').replace('λ',r'$\lambda$').replace('θ',r'$\theta$')
 s=s.replace('μ',r'$\mu$').replace('△',r'$\triangle$').replace('∶',':').replace('′',r'${}^{\prime}$')
 symbols={'γ':r'$\gamma$','−':r'$-$','≈':r'$\approx$','×':r'$\times$','ρ':r'$\rho$','η':r'$\eta$','β':r'$\beta$','α':r'$\alpha$','ω':r'$\omega$','ε':r'$\varepsilon$','σ':r'$\sigma$','φ':r'$\varphi$','χ':r'$\chi$','τ':r'$\tau$','∠':r'$\angle$','δ':r'$\delta$','ψ':r'$\psi$','₀':r'$_{0}$','₁':r'$_{1}$','₂':r'$_{2}$','₃':r'$_{3}$','₄':r'$_{4}$','₅':r'$_{5}$','₆':r'$_{6}$','₇':r'$_{7}$','₈':r'$_{8}$','₉':r'$_{9}$','ₕ':r'$_{h}$','ₐ':r'$_{a}$','ₜ':r'$_{t}$','ᵣ':r'$_{r}$','ₙ':r'$_{n}$','ₛ':r'$_{s}$','ₖ':r'$_{k}$','ₘ':r'$_{m}$','ₚ':r'$_{p}$','ᵢ':r'$_{i}$','ᵋ':r'$^{\epsilon}$','ₑ':r'$_{e}$','ᵥ':r'$_{v}$','ᵦ':r'$_{b}$','ᶠ':r'$^{f}$','ᴴ':r'$^{H}$','²':r'$^{2}$','³':r'$^{3}$','⁶':r'$^{6}$','⁰':r'$^{0}$','⁴':r'$^{4}$','⁵':r'$^{5}$','⁷':r'$^{7}$','⁸':r'$^{8}$','⁹':r'$^{9}$','⁻':r'$^{-}$','¹':r'$^{1}$'}
 for c,v in symbols.items():s=s.replace(c,v)
 for n,c in enumerate('①②③④⑤⑥⑦⑧⑨',1):s=s.replace(c,r'\textcircled{'+str(n)+'}')
 # Keep stable identifiers intact when a table wraps.
 s=re.sub(r'(?<![A-Za-z0-9])([KPC]-\d{4})(?!\d)',lambda m:r'\mbox{'+m.group(1)+'}',s)
 for key,val in math.items():
  if key in s:s=s.replace(key,val.replace('$$',r'\[' ,1).rsplit('$$',1)[0]+r'\]' if val.startswith('$$') else val)
 for key,val in raw.items():
  if key in s:
   val=val.replace(r'\textwidth',r'\linewidth')
   val=re.sub(r'\\subsection(?=[*{])',r'\\subsubsection',val)
   val=re.sub(r'\\section(?=[*{])',r'\\subsection',val)
   s=s.replace(key,val)
 return s
md=MarkdownIt('commonmark',{'html':True}).enable('table')
pending=[];out=[];hlevel=0;skip_heading=False;table_cols=0;summary_box=False
def inline(tokens):
 r=[]; links=[]
 for t in tokens or []:
  if t.type=='text':r.append(esc(t.content))
  elif t.type in ('softbreak','hardbreak'):r.append('\n')
  elif t.type=='code_inline':
   chunks=[t.content[j:j+10] for j in range(0,len(t.content),10)] if len(t.content)>14 else [t.content]
   r.append(r'\allowbreak{}'.join(r'\texttt{'+esc(chunk)+'}' for chunk in chunks))
  elif t.type=='strong_open':r.append(r'\textbf{')
  elif t.type=='em_open':r.append(r'\emph{')
  elif t.type in ('strong_close','em_close'):r.append('}')
  elif t.type=='link_open':
   href=t.attrGet('href') or ''
   valid=re.fullmatch(r'#[ckp]-\d+',href,re.I)
   links.append(bool(valid))
   if valid:r.append(r'\hyperref['+href[1:]+']{')
  elif t.type=='link_close':
   if links.pop():r.append('}')
  elif t.type=='image':
   name=Path(unquote(t.attrGet('src') or '')).name
   if not name.endswith('.svg') or not (ROOT/'附件'/'图示'/name).is_file():raise ValueError('Unexpected image '+name)
   import pymupdf
   target='map-'+str(len(list(WORK.glob('map-*.pdf'))))+'.pdf'
   # MuPDF's SVG reader ignores stylesheet rules; inline the known source rules before conversion.
   import xml.etree.ElementTree as ET
   svg=ET.parse(ROOT/'附件'/'图示'/name); root=svg.getroot()
   styles=[node.text or '' for node in root if node.tag.endswith('style')]
   for css in styles:
    font=re.search(r'text\{font:(\d+)px',css)
    for node in root.iter():
     kind=node.tag.rsplit('}',1)[-1]
     if kind=='text':
      if font:node.set('font-size',font.group(1));node.set('font-family','Microsoft YaHei, sans-serif')
      node.set('fill','#1B365D')
     if node.get('class') in ('box','b'):
      node.set('fill','#F0F7F7');node.set('stroke','#006D77');node.set('stroke-width','2')
   # Explicitly carry inherited text properties: MuPDF may ignore group-level text-anchor.
   def fix_text(node, inherited=None):
    inherited=dict(inherited or {})
    for attr in ('font-family','font-size','font-weight','text-anchor','fill'):
     if node.get(attr) is not None:inherited[attr]=node.get(attr)
    if node.tag.rsplit('}',1)[-1]=='text':
     for attr,value in inherited.items():
      if node.get(attr) is None:node.set(attr,value)
    for child in node:fix_text(child,inherited)
   fix_text(root)
   # MuPDF does not draw SVG markers. Expand each supported path end into a
   # triangle in the same group so transforms and colours remain intact.
   import math
   ns='{http://www.w3.org/2000/svg}'
   markers={}
   for m in root.iter(ns+'marker'):
    paths=list(m.iter(ns+'path'))
    if paths:markers[m.get('id')]=paths[0].get('fill','#006d77')
   def endpoints(d):
    tokens=re.findall(r'[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?',d)
    x=y=0.; last=None; ans=[]; i=0; cmd=None
    while i<len(tokens):
     if re.fullmatch(r'[A-Za-z]',tokens[i]):cmd=tokens[i];i+=1
     if cmd not in ('M','L','H','V','A'):raise ValueError('Unsupported marked SVG path: '+d)
     if cmd=='M':
      if last:ans.append(last);last=None
      x,y=float(tokens[i]),float(tokens[i+1]);i+=2;cmd='L';continue
     oldx,oldy=x,y
     if cmd=='L':x,y=float(tokens[i]),float(tokens[i+1]);i+=2
     elif cmd=='H':x=float(tokens[i]);i+=1
     elif cmd=='V':y=float(tokens[i]);i+=1
     elif cmd=='A':
      # Only one marked arc occurs in these diagrams. At its end the tangent
      # points down and right; its explicit vector below preserves direction.
      x,y=float(tokens[i+5]),float(tokens[i+6]);i+=7
      oldx,oldy=x-20,y-8
     last=(oldx,oldy,x,y)
    if last:ans.append(last)
    return ans
   def expand_markers(node,inherited=None):
    tag=node.tag.rsplit('}',1)[-1]
    if tag in ('defs','marker'):return
    mark=node.attrib.pop('marker-end',None) or inherited
    node.attrib.pop('marker-start',None)
    children=list(node)
    for child in children:
     childtag=child.tag.rsplit('}',1)[-1]
     childmark=child.get('marker-end') or mark
     if childtag=='path' and childmark and name!='图4-2-水头线.svg':
      markerid=childmark.removeprefix('url(#').removesuffix(')')
      for x0,y0,x1,y1 in endpoints(child.get('d','')):
       length=math.hypot(x1-x0,y1-y0)
       if not length:continue
       ux,uy=(x1-x0)/length,(y1-y0)/length
       size=14.;width=6.
       pts=f'{x1},{y1} {x1-size*ux-width*uy},{y1-size*uy+width*ux} {x1-size*ux+width*uy},{y1-size*uy-width*ux}'
       ET.SubElement(node,ns+'polygon',{'points':pts,'fill':markers.get(markerid,'#006d77'),'stroke':'none'})
     expand_markers(child,mark)
   expand_markers(root)
   data=ET.tostring(root,encoding='utf-8')
   with pymupdf.open(stream=data,filetype='svg') as image_doc:
    (WORK/target).write_bytes(image_doc.convert_to_pdf())
   name=target
   r.append(r'\begin{center}\includegraphics[width=.98\linewidth,height=12cm,keepaspectratio]{'+name+r'}\end{center}')
  elif t.type=='html_inline':pending.extend(re.findall(r'<a\s+id="([^"]+)"\s*>',t.content))
  else:raise ValueError('Unsupported inline '+t.type)
 return ''.join(r)
tokens=md.parse(source)
for i,t in enumerate(tokens):
 typ=t.type
 if typ=='html_block':
  pending+=re.findall(r'<a\s+id="([^"]+)"\s*></a>',t.content)
 elif typ=='heading_open':
  hlevel=int(t.tag[1:]);skip_heading=hlevel==1
  if not skip_heading:
   if hlevel==2:out.append('\n\\Needspace{'+('7cm' if book else '8cm')+'}\n')
   elif hlevel==3:
    need='8cm' if not book and i+3<len(tokens) and tokens[i+3].type=='table_open' else '4cm'
    if not book and i+1<len(tokens) and tokens[i+1].content.endswith('章复盘'):need='10cm'
    if book and i+1<len(tokens) and tokens[i+1].content.startswith('P-9312 '):need='14cm'
    out.append('\n\\Needspace{'+need+'}\n')
   out.append('\n\\'+{2:'section',3:'subsection',4:'subsubsection'}.get(hlevel,'paragraph')+'{')
 elif typ=='heading_close':
  if not skip_heading:
   out.append('}\n')
   for aid in pending:out.append(r'\hypertarget{'+aid+r'}{}\label{'+aid+'}\n')
   pending.clear()
  skip_heading=False
 elif typ=='inline':
  if not skip_heading:out.append(inline(t.children))
 elif typ=='paragraph_open':
  content=tokens[i+1].content if i+1<len(tokens) and tokens[i+1].type=='inline' else ''
  if not book and content.strip()=='**本章复盘**':out.append('\n\\Needspace{4cm}\n')
  summary_box=not book and (content.startswith('**三句话带走：**') or content.startswith('**三句话带走**：') or content.startswith('**本章复盘：**'))
  if summary_box:out.append('\n\\begin{formulabox}[本章要点]\n')
  if i+4<len(tokens) and tokens[i+1].type=='inline' and tokens[i+1].content.startswith('【') and tokens[i+3].type=='paragraph_open' and tokens[i+4].type=='inline' and any(c.type=='image' for c in (tokens[i+4].children or [])):
   out.append('\n\\Needspace{9cm}\n')
  out.append('\n')
 elif typ=='paragraph_close':
  out.append('\n\n')
  if summary_box:out.append('\\end{formulabox}\n');summary_box=False
 elif typ in ('bullet_list_open','ordered_list_open'):
  out.append('\n\\begin{'+('itemize' if typ=='bullet_list_open' else 'enumerate')+'}\n')
  if typ=='ordered_list_open' and t.attrGet('start'):out.append(r'\setcounter{enumi}{'+str(int(t.attrGet('start'))-1)+'}\n')
 elif typ in ('bullet_list_close','ordered_list_close'):out.append('\n\\end{'+('itemize' if typ=='bullet_list_close' else 'enumerate')+'}\n')
 elif typ=='list_item_open':out.append('\\item ')
 elif typ=='list_item_close':out.append('\n')
 elif typ=='blockquote_open':out.append('\n\\begin{quote}\n')
 elif typ=='blockquote_close':out.append('\n\\end{quote}\n')
 elif typ=='hr':out.append('\n\\medskip\\hrule\\medskip\n')
 elif typ=='fence':
  if r'\end{Verbatim}' in t.content: raise ValueError('Unexpected verbatim terminator')
  content=t.content.translate(str.maketrans({'₀':'0','₁':'1','₂':'2','₃':'3','₄':'4','₅':'5','₆':'6','₈':'8','ᵢ':'i','ⱼ':'j','ₙ':'n','₋':'-','→':'->','←':'<-','↑':'^','↓':'v','…':'...','−':'-'}))
  out.append('\n'+r'\begin{Verbatim}[fontsize=\small,breaklines,breakanywhere]'+'\n'+content+r'\end{Verbatim}'+'\n')
 elif typ=='table_open':
  j=i+1;table_cols=0
  while tokens[j].type!='tr_close':
   if tokens[j].type=='th_open':table_cols+=1
   j+=1
  end=i+1
  while end<len(tokens) and tokens[end].type!='table_close':end+=1
  rows=sum(1 for tok in tokens[i:end] if tok.type=='tr_open')
  if rows<=5:out.append('\n\\Needspace{6cm}\n')
  headers=[tok.content for tok in tokens[i:j] if tok.type=='inline']
  if headers==['章节','级别','先掌握的判断','回看与练习']:
   columns=''.join('p{'+w+'cm}' for w in ('1.35','1.85','6.40','4.50'))
  else:columns=('p{'+str(round((15.9-table_cols*.44)/table_cols,2))+'cm}')*table_cols
  out.append('\n\\begin{longtable}{'+columns+'}\n\\toprule\n')
 elif typ=='table_close':out.append('\\bottomrule\n\\end{longtable}\n')
 elif typ=='thead_close':out.append('\n\\midrule\n\\endhead\n')
 elif typ in ('thead_open','tbody_open','tbody_close','tr_open','th_open','td_open'):pass
 elif typ in ('th_close','td_close'):
  if tokens[i+1].type!='tr_close':out.append(' & ')
 elif typ=='tr_close':out.append(' \\\\\n')
 else:raise ValueError('Unsupported token '+typ)
if pending:raise ValueError('Unbound anchors '+str(pending))
body=''.join(out)
assert not re.search(r'CIR(?:RAW|MATH)\d+',body)
# The attached source is treated as data: no file inclusion, writes or shell escape.
assert not re.search(r'\\(?:input|include|write|openout|read|catcode|csname|directlua|usepackage)\b',body)
preamble=r'''\documentclass[zihao=5,a4paper,UTF8,fontset=fandol]{ctexart}
\usepackage[top=2.0cm,bottom=2.0cm,left=1.8cm,right=1.8cm,headheight=15pt]{geometry}
\usepackage{amsmath,amssymb,bm,booktabs,array,tabularx,longtable,enumitem,xcolor,tikz,fancyhdr,needspace}
\usepackage{fvextra}
\usepackage[most]{tcolorbox}
\usepackage{hyperref}
\definecolor{navy}{HTML}{1B365D}
\definecolor{tealaccent}{HTML}{006D77}
\definecolor{warnred}{HTML}{9E2A2B}
\definecolor{softbg}{HTML}{F4F7FA}
\definecolor{warnbg}{HTML}{FDF3F2}
\definecolor{tipbg}{HTML}{F0F7F7}
\definecolor{bordergray}{HTML}{CBD5E1}
\hypersetup{unicode=true,colorlinks=true,linkcolor=navy,urlcolor=tealaccent,bookmarksdepth=3,pdftitle={流体力学讲义}}
\newtcolorbox{formulabox}[1][核心公式与基本规律]{enhanced,breakable,colback=softbg,colframe=navy,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newtcolorbox{typebox}[1][题型分析]{enhanced,breakable,colback=tipbg,colframe=tealaccent,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newtcolorbox{warnbox}[1][重点与易错点]{enhanced,breakable,colback=warnbg,colframe=warnred,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newenvironment{prob}[2]{\par\vspace{6pt}\noindent\textbf{\color{navy}#1} \textbf{#2}\par\nopagebreak\vspace{2pt}}{\par\vspace{4pt}}
\newcommand{\sol}{\noindent\textbf{\color{tealaccent}【解】}\ }
\newcommand{\proofbegin}{\noindent\textbf{\color{tealaccent}【证明】}\ }
\newcommand{\dd}{\mathrm{d}}
\newcommand{\ee}{\mathrm{e}}
\newcommand{\vect}[1]{\bm{#1}}
\newcommand{\eps}{\varepsilon}
\newcommand{\blank}[1][2.5cm]{\allowbreak\underline{\hspace{#1}}\allowbreak}
\newcommand{\choicebox}{\hfill(\hspace{1.8em})}
\setlist{itemsep=2pt,parsep=0pt,topsep=3pt}
\setlist[itemize]{leftmargin=1.5em}
\setlist[enumerate]{leftmargin=2em}
\setcounter{tocdepth}{1}
\setcounter{secnumdepth}{0}
\ctexset{section={format=\Large\bfseries\color{navy}},subsection={format=\large\bfseries\color{tealaccent}},subsubsection={format=\normalsize\bfseries}}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small\color{gray}流体力学讲义}
\fancyhead[R]{\small\color{gray}资料整理版}
\fancyfoot[C]{\thepage}
\emergencystretch=2em
\allowdisplaybreaks
\title{\textbf{流体力学讲义}\\[.4em]\large 静力 · 运动 · 能量 · 相似}
\author{课程资料整理版}
\date{2026年11月25日}
\begin{document}
\maketitle
\tableofcontents
\clearpage
'''
preamble=preamble.replace(r'\tableofcontents',r'{\small\tableofcontents}')
if book:
 preamble=preamble.replace('subsection={format=\\large\\bfseries\\color{tealaccent}}','subsection={format=\\large\\bfseries\\color{navy}}')
 body=body.replace(r'\textbf{参考答案。}',r'\textbf{\color{tealaccent}参考答案。}')
if not book:
 body=body.replace(r'\section{八、轮系}',r'\Needspace{6cm}\section{八、轮系}')
if book:
 preamble=preamble.replace('流体力学讲义','流体力学题目与解答').replace('静力 · 运动 · 能量 · 相似','题型 · 条件 · 计算 · 核对')
 body=body.replace(r'\section{解答与自测}',r'\clearpage\section{解答与自测}')
(WORK/'lecture.tex').write_text(preamble+body+'\n\\end{document}\n',encoding='utf8')
for i in range(3):
 p=subprocess.run(['xelatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','lecture.tex'],cwd=WORK,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (WORK/f'xelatex-pass{i+1}.txt').write_bytes(p.stdout)
 if p.returncode:print(p.stdout[-5000:].decode('utf8',errors='replace'));raise SystemExit(p.returncode)
destination = WORK / (name+'-审校预览.pdf')
shutil.copy2(WORK/'lecture.pdf',destination)
aux=(WORK/'lecture.aux').read_text(encoding='utf8')
mapping={m[1]:int(m[2]) for m in re.finditer(r'\\newlabel\{([cCkKpP]-\d+)\}\{\{[^}]*\}\{(\d+)\}',aux)}
(WORK/'pdf_page_map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
print('PDF exported; mapped IDs:',len(mapping))
