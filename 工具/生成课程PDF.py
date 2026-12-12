# -*- coding: utf-8 -*-
"""通用 Markdown→PDF 导出器（XeLaTeX + markdown-it-py + PyMuPDF）。

用法:
  python md2pdf.py <源.md> <输出.pdf> [--title 标题] [--subtitle 副标题]
    [--version 版本] [--header 页眉] [--date 日期] [--workdir 临时目录]

- 图片：相对源文件目录解析；SVG 转 PDF，PNG/JPG/PDF 直接嵌入。
- 数学：保护 $..$、$$..$$、\\(..\\)、\\[..\\]；不改写公式内容。
- 原始 LaTeX：```{=latex} / ```latex / ```tex 围栏直通。
- 代码：verbatim。
- 表格：longtable，可跨页。
- 锚点：<a id="X"></a> → \\label/\\hypertarget；[t](#x) → \\hyperref；
  [t](#C-0001) 等稳定 ID 可用。
- 不读取外部文件、不写外部、无 shell-escape（与仓库既有脚本一致）。
"""
from pathlib import Path
import re, sys, subprocess, shutil, argparse
from urllib.parse import unquote

from markdown_it import MarkdownIt

# ---------------- 数学保护 ----------------
MATH_RE = re.compile(r'\$\$.*?\$\$|(?<!\\)\$[^$\n]+?(?<!\\)\$|\\\[.*?\\\]|\\\(.*?\\\)', re.S)

def protect_math(source, store):
    def rep(m):
        key = f'ZZMATH{len(store):05d}ZZ'
        store[key] = m.group(0)
        return key
    return MATH_RE.sub(rep, source)

# ---------------- LaTeX 转义 ----------------
SYMBOLS = {
    '≤': r'$\le$', '≥': r'$\ge$', '→': r'$\to$', '←': r'$\leftarrow$',
    '⇒': r'$\Rightarrow$', '⇔': r'$\Leftrightarrow$', '↔': r'$\leftrightarrow$',
    'π': r'$\pi$', 'λ': r'$\lambda$', 'θ': r'$\theta$', 'μ': r'$\mu$',
    '△': r'$\triangle$', 'Δ': r'$\Delta$', '∶': ':', '′': r'${}^{\prime}$',
    'γ': r'$\gamma$', '−': r'$-$', '≈': r'$\approx$', '×': r'$\times$',
    '÷': r'$\div$', 'ρ': r'$\rho$', 'η': r'$\eta$', 'β': r'$\beta$',
    'α': r'$\alpha$', 'ω': r'$\omega$', 'ε': r'$\varepsilon$', 'σ': r'$\sigma$',
    'φ': r'$\varphi$', 'χ': r'$\chi$', 'τ': r'$\tau$', '∠': r'$\angle$',
    'δ': r'$\delta$', 'ψ': r'$\psi$', 'κ': r'$\kappa$', 'ξ': r'$\xi$',
    'ζ': r'$\zeta$', 'ν': r'$\nu$', 'ι': r'$\iota$', 'ο': 'o',
    '∞': r'$\infty$', '±': r'$\pm$', '∓': r'$\mp$', '·': r'$\cdot$',
    '⋅': r'$\cdot$', '…': r'$\dots$', '⋯': r'$\cdots$', '‥': r'$\dots$',
    '≠': r'$\ne$', '≡': r'$\equiv$', '≈': r'$\approx$', '∼': r'$\sim$',
    '∝': r'$\propto$', '⊂': r'$\subset$', '⊃': r'$\supset$',
    '⊆': r'$\subseteq$', '⊇': r'$\supseteq$', '∈': r'$\in$', '∉': r'$\notin$',
    '∩': r'$\cap$', '∪': r'$\cup$', '∅': r'$\emptyset$', '∀': r'$\forall$',
    '∃': r'$\exists$', '¬': r'$\neg$', '∧': r'$\wedge$', '∨': r'$\vee$',
    '⊕': r'$\oplus$', '⊗': r'$\otimes$', '⊥': r'$\perp$', '∥': r'$\parallel$',
    '‖': r'$\|$', '√': r'$\surd$', '∫': r'$\int$', '∑': r'$\sum$',
    '∏': r'$\prod$', '∂': r'$\partial$', '∇': r'$\nabla$', 'ℝ': r'$\mathbb{R}$',
    'ℤ': r'$\mathbb{Z}$', 'ℕ': r'$\mathbb{N}$', 'ℚ': r'$\mathbb{Q}$',
    'ℂ': r'$\mathbb{C}$', '°': r'$^\circ$', '′': r'$\prime$',
    '₀': r'$_{0}$','₁': r'$_{1}$','₂': r'$_{2}$','₃': r'$_{3}$','₄': r'$_{4}$',
    '₅': r'$_{5}$','₆': r'$_{6}$','₇': r'$_{7}$','₈': r'$_{8}$','₉': r'$_{9}$',
    'ₙ': r'$_{n}$','ₘ': r'$_{m}$','ₖ': r'$_{k}$','ₐ': r'$_{a}$','ₑ': r'$_{e}$',
    'ᵢ': r'$_{i}$','ⱼ': r'$_{j}$','ₓ': r'$_{x}$','ₜ': r'$_{t}$','ₚ': r'$_{p}$',
    'ₕ': r'$_{h}$','ₛ': r'$_{s}$','ₗ': r'$_{l}$','ᵣ': r'$_{r}$','₀': r'$_{0}$',
    '²': r'$^{2}$','³': r'$^{3}$','¹': r'$^{1}$','⁰': r'$^{0}$','⁴': r'$^{4}$',
    '⁵': r'$^{5}$','⁶': r'$^{6}$','⁷': r'$^{7}$','⁸': r'$^{8}$','⁹': r'$^{9}$',
    '⁻': r'$^{-}$','⁺': r'$^{+}$','ⁿ': r'$^{n}$','ⁱ': r'$^{i}$',
    'Ⅰ': 'I','Ⅱ': 'II','Ⅲ': 'III','Ⅳ': 'IV','Ⅴ': 'V',
    '①': r'\textcircled{1}','②': r'\textcircled{2}','③': r'\textcircled{3}',
    '④': r'\textcircled{4}','⑤': r'\textcircled{5}','⑥': r'\textcircled{6}',
    '⑦': r'\textcircled{7}','⑧': r'\textcircled{8}','⑨': r'\textcircled{9}',
    '⑩': r'\textcircled{10}',
    '\xa0': ' ', '​': '', '‌': '', '‍': '', '﻿': '',
    '“': '“', '”': '”', '‘': '‘', '’': '’',
}
ESC = {'&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
       '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
       '\\': r'\textbackslash{}'}

def esc(s):
    s = s.replace('Ⅰ', 'I')
    out = []
    for c in s:
        out.append(ESC.get(c, c))
    s = ''.join(out)
    for c, v in SYMBOLS.items():
        s = s.replace(c, v)
    return s

# ---------------- 行内 ----------------
def strip_tags(s):
    return re.sub(r'<[^>]+>', '', s)

def inline(tokens, ctx):
    r = []
    links = []
    math = ctx['math']
    raw = ctx['raw']
    for pos, t in enumerate(tokens or []):
        typ = t.type
        if typ == 'text':
            r.append(esc(t.content))
        elif typ in ('softbreak', 'hardbreak'):
            r.append('\n')
        elif typ == 'code_inline':
            r.append(r'\texttt{' + esc(t.content) + '}')
        elif typ == 'strong_open':
            r.append(r'\textbf{')
        elif typ == 'em_open':
            r.append(r'\emph{')
        elif typ in ('strong_close', 'em_close'):
            r.append('}')
        elif typ == 's_open':
            r.append(r'\sout{')
        elif typ == 's_close':
            r.append('}')
        elif typ == 'link_open':
            href = t.attrGet('href') or ''
            if href.startswith('#'):
                anchor = unquote(href[1:])
                if re.fullmatch(r'[A-Za-z][\w-]*', anchor):
                    links.append(('anchor', anchor))
                    r.append(r'\hyperref[' + anchor + r']{')
                else:
                    links.append(('plain', None))
            elif href.startswith(('http://', 'https://', 'mailto:')):
                links.append(('url', href))
                safe = re.sub(r'([%#&_])', lambda m: '\\'+m.group(1), href)
                r.append(r'\href{' + safe + '}{')
            else:
                links.append(('plain', None))
        elif typ == 'link_close':
            kind, val = links.pop() if links else ('plain', None)
            if kind in ('anchor', 'url'):
                r.append('}')
        elif typ == 'image':
            src = t.attrGet('src') or ''
            alt = t.content or ''
            img = render_image(src, ctx)
            r.append(img)
        elif typ in ('html_inline',):
            r.append(html_inline(t.content))
        else:
            r.append(esc(t.content))
    return ''.join(r)

def html_inline(s):
    # 保留锚点，转换少量常见内联标签
    anchors = re.findall(r'<a\s+id="([^"]+)"\s*>', s)
    out = ''
    for aid in anchors:
        out += r'\hypertarget{' + aid + r'}{}\label{' + aid + '}'
    if re.fullmatch(r'\s*<a\s+id="[^"]+"\s*>\s*(</a>)?\s*', s):
        return out
    s2 = s
    s2 = re.sub(r'<br\s*/?>', r'\\newline ', s2)
    s2 = re.sub(r'<sup>(.*?)</sup>', lambda m: r'$^{'+m.group(1)+'}$', s2, flags=re.S)
    s2 = re.sub(r'<sub>(.*?)</sub>', lambda m: r'$_{'+m.group(1)+'}$', s2, flags=re.S)
    s2 = re.sub(r'<strong>(.*?)</strong>', lambda m: r'\textbf{'+m.group(1)+'}', s2, flags=re.S)
    s2 = re.sub(r'<b>(.*?)</b>', lambda m: r'\textbf{'+m.group(1)+'}', s2, flags=re.S)
    s2 = re.sub(r'<em>(.*?)</em>', lambda m: r'\emph{'+m.group(1)+'}', s2, flags=re.S)
    s2 = re.sub(r'<i>(.*?)</i>', lambda m: r'\emph{'+m.group(1)+'}', s2, flags=re.S)
    s2 = re.sub(r'<code>(.*?)</code>', lambda m: r'\texttt{'+m.group(1)+'}', s2, flags=re.S)
    s2 = re.sub(r'</?(u|kbd|mark|small|big|span)[^>]*>', '', s2)
    s2 = re.sub(r'<a\s+id="[^"]+"\s*>', '', s2)
    s2 = re.sub(r'</a>', '', s2)
    if re.search(r'<(html|head|body|table|img|iframe|script|style|form|input|button|meta|link|title|h1|h2|ol|li|label|caption|tr|th|td|audio|div|p)', s2, re.I):
        # 整块 HTML 已在 html_block 处理；行内残留直接去标签
        pass
    s2 = strip_tags(s2)
    return out + esc(s2)

def render_image(src, ctx):
    if not src:
        return ''
    src = unquote(src)
    if src.startswith(('http://', 'https://', 'data:')):
        return ''  # 不下载外链图片
    md_dir = ctx['md_dir']
    p = (md_dir / src).resolve()
    if not p.exists():
        # 容错：文件名匹配
        alt = md_dir / '附件' / '图示' / p.name
        if alt.exists():
            p = alt
        else:
            ctx['warnings'].append(f'图片缺失: {src}')
            return r'\emph{[图片缺失：' + esc(src) + r']}'
    work = ctx['work']
    ext = p.suffix.lower()
    ctx['n_img'] += 1
    target = work / f'figure-{ctx["n_img"]:03d}.pdf'
    try:
        if ext == '.svg':
            import pymupdf
            with pymupdf.open(str(p)) as d:
                rect = d[0].rect
                target.write_bytes(d.convert_to_pdf())
                w = rect.width or 1; h = rect.height or 1
        elif ext in ('.png', '.jpg', '.jpeg', '.pdf', '.gif', '.bmp', '.tif', '.tiff'):
            import pymupdf
            with pymupdf.open(str(p)) as d:
                rect = d[0].rect
                target.write_bytes(d.convert_to_pdf())
                w = rect.width or 1; h = rect.height or 1
        else:
            ctx['warnings'].append(f'未知图片格式: {src}')
            return r'\emph{[未知图片格式：' + esc(src) + r']}'
    except Exception as e:
        ctx['warnings'].append(f'图片处理失败 {src}: {e}')
        return r'\emph{[图片处理失败：' + esc(src) + r']}'
    ratio = h / w if w else 0.5
    need = min(8.0, 16.7 * ratio) + 1.4
    name = target.name
    return (r'\Needspace{' + f'{need:.2f}' + r'cm}\begin{center}\includegraphics[width=.96\linewidth,height=8cm,keepaspectratio]{'
            + name + r'}\end{center}')

# ---------------- 表格 ----------------
def table_widths(ncols, head_text):
    # 每列 p{} 两侧均有 tabcolsep，先预留列间距，避免宽表越过页边。
    total = 17.0 - 0.43 * ncols
    w = total / ncols
    return [round(w, 2)] * ncols

# ---------------- 主转换 ----------------
def convert(md, source, ctx):
    math = ctx['math']
    raw = ctx['raw']
    # 保护原始 latex 围栏
    def protect_raw(m):
        key = f'ZZRAW{len(raw):05d}ZZ'
        raw[key] = m.group(1)
        return '\n\n' + key + '\n\n'
    source = re.sub(r'```(?:\{=latex\}|latex|tex)\s*\n(.*?)\n```', protect_raw, source, flags=re.S)
    source = protect_math(source, math)

    tokens = md.parse(source)
    out = []
    pending = []
    hlevel = 0
    skip_heading = False
    ncols = 0
    in_table_head = False
    table_head_collect = []
    seen_h1 = ctx['seen_h1']
    box_kind = None
    resume_box = None
    boxed_heading = False
    next_heading_space = None

    i = 0
    N = len(tokens)
    while i < N:
        t = tokens[i]
        typ = t.type
        if typ == 'html_block':
            # 提取锚点
            for m in re.finditer(r'<a\s+id="([^"]+)"\s*>\s*(?:</a>)?', t.content):
                pending.append(m.group(1))
            # 可选的分页提示只影响紧随其后的标题，不显示在正文。
            space_hint = re.search(r'<!--\s*needspace:(\d{1,3})pt\s*-->', t.content)
            if space_hint:
                next_heading_space = max(1, min(600, int(space_hint.group(1))))
            # 忽略其余 HTML 块
            i += 1; continue
        if typ == 'heading_open':
            hlevel = int(t.tag[1:])
            heading_text = tokens[i+1].content if i+1 < N and tokens[i+1].type == 'inline' else ''
            if box_kind is not None:
                out.append('\\end{' + box_kind + '}\n')
                box_kind = None
            if hlevel == 1:
                skip_heading = True
                if not seen_h1[0]:
                    seen_h1[0] = strip_tags(heading_text)
            elif hlevel == 3 and re.match(r'^[KP]-\d+', heading_text):
                skip_heading = True
                boxed_heading = True
                box_kind = 'knowledgebox' if heading_text.startswith('K-') else 'typebox'
                ident = re.match(r'^[KP]-\d+', heading_text).group().lower()
                label = esc(heading_text)
                required_space = (str(next_heading_space) + 'pt') if next_heading_space is not None else ('170pt' if box_kind == 'knowledgebox' else '120pt')
                out.append('\n\\Needspace{' + required_space + '}\n\\pdfbookmark[2]{' + label + '}{box-' + ident + '}\n')
                out.append('\\begin{' + box_kind + '}[' + label + ']\n')
            else:
                skip_heading = False
                lvl = {2: 'section', 3: 'subsection', 4: 'subsubsection'}.get(hlevel, 'paragraph')
                required_space = (str(next_heading_space) + 'pt') if next_heading_space is not None else ('220pt' if hlevel == 2 else '85pt')
                out.append('\n\\Needspace{' + required_space + '}\n\\' + lvl + '{')
            next_heading_space = None
        elif typ == 'heading_close':
            if boxed_heading:
                for aid in pending:
                    out.append(r'\hypertarget{' + aid + r'}{}\label{' + aid + '}\n')
                pending.clear()
                boxed_heading = False
            elif not skip_heading:
                out.append('}\n')
                for aid in pending:
                    out.append(r'\hypertarget{' + aid + r'}{}\label{' + aid + '}\n')
                pending.clear()
            skip_heading = False
        elif typ == 'inline':
            if not skip_heading:
                out.append(inline(t.children, ctx))
                # 锚点可能附着在标题内
                for aid in list(pending):
                    pass
        elif typ == 'paragraph_open':
            out.append('\n')
        elif typ == 'paragraph_close':
            out.append('\n\n')
        elif typ in ('bullet_list_open', 'ordered_list_open'):
            out.append('\n\\begin{' + ('itemize' if typ == 'bullet_list_open' else 'enumerate') + '}\n')
            if typ == 'ordered_list_open' and t.attrGet('start'):
                try:
                    out.append(r'\setcounter{enumi}{' + str(int(t.attrGet('start')) - 1) + '}\n')
                except Exception:
                    pass
        elif typ in ('bullet_list_close', 'ordered_list_close'):
            out.append('\n\\end{' + ('itemize' if typ == 'bullet_list_close' else 'enumerate') + '}\n')
        elif typ == 'list_item_open':
            out.append('\\item ')
        elif typ == 'list_item_close':
            out.append('\n')
        elif typ == 'blockquote_open':
            out.append('\n\\begin{quote}\n')
        elif typ == 'blockquote_close':
            out.append('\n\\end{quote}\n')
        elif typ == 'hr':
            out.append('\n\\medskip\\hrule\\medskip\n')
        elif typ == 'fence':
            info = (t.info or '').strip()
            if info in ('{=latex}', 'latex', 'tex'):
                out.append('\n' + t.content + '\n')
            else:
                out.append('\n\\begin{verbatim}\n' + t.content + '\\end{verbatim}\n')
        elif typ == 'code_block':
            out.append('\n\\begin{verbatim}\n' + t.content + '\\end{verbatim}\n')
        elif typ == 'table_open':
            if box_kind is not None:
                out.append('\\end{' + box_kind + '}\n')
                resume_box, box_kind = box_kind, None
            # 计算列数 + 表头文本
            j = i + 1; ncols = 0; head = []
            while j < N and tokens[j].type != 'tr_close':
                if tokens[j].type == 'th_open': ncols += 1
                if tokens[j].type == 'inline': head.append(tokens[j].content)
                j += 1
            widths = table_widths(ncols, ' '.join(head))
            out.append('\n\\begin{longtable}{' + ''.join('p{' + str(w) + 'cm}' for w in widths) + '}\n\\toprule\n')
        elif typ == 'table_close':
            out.append('\\bottomrule\n\\end{longtable}\n')
            if resume_box is not None:
                j = i + 1
                while j < N:
                    if tokens[j].type == 'html_block':
                        j += 1
                    elif (tokens[j].type == 'paragraph_open' and j + 2 < N and tokens[j + 1].type == 'inline' and re.fullmatch(r'<a\s+id="[^"]+"\s*>\s*</a>', tokens[j + 1].content.strip()) and tokens[j + 2].type == 'paragraph_close'):
                        j += 3
                    else:
                        break
                if j < N and tokens[j].type not in ('heading_open', 'table_open'):
                    box_kind = resume_box
                    out.append('\\begin{' + box_kind + '}[续]\n')
                if j >= N or tokens[j].type != 'table_open':
                    resume_box = None
        elif typ == 'thead_close':
            out.append('\n\\midrule\n\\endhead\n')
        elif typ in ('thead_open', 'tbody_open', 'tbody_close', 'tr_open', 'th_open', 'td_open'):
            pass
        elif typ in ('th_close', 'td_close'):
            if i + 1 < N and tokens[i+1].type != 'tr_close':
                out.append(' & ')
        elif typ == 'tr_close':
            out.append(' \\\\\n')
        else:
            # 未知 token：不崩溃
            pass
        i += 1

    if box_kind is not None:
        out.append('\\end{' + box_kind + '}\n')
    # 处理数学还原
    body = ''.join(out)
    body = body.replace(r'\textbf{第', r'\textbf{\color{navy}第')
    body = body.replace(r'\textbf{【', r'\textbf{\color{tealaccent}【')
    body = re.sub(r'(?m)^讲解：([^\n]+)$', lambda m: r'\noindent\colorbox{tipbg}{\parbox{.96\linewidth}{\textbf{讲解：}' + m.group(1) + '}}', body)
    for key, val in math.items():
        if key in body:
            body = body.replace(key, val)
    for key, val in raw.items():
        if key in body:
            v = val.replace(r'\textwidth', r'\linewidth')
            v = re.sub(r'\\subsection(?=[*{])', r'\\subsubsection', v)
            v = re.sub(r'\\section(?=[*{])', r'\\subsection', v)
            body = body.replace(key, v)
    # 数学保护 token 可能落在转义之外，需在转义前就已保护；此处兜底还原
    leftovers = re.findall(r'ZZ(?:MATH|RAW)\d{5}ZZ', body)
    for key in set(leftovers):
        body = body.replace(key, math.get(key, raw.get(key, '')))
    return body

PREAMBLE = r'''\documentclass[zihao=5,a4paper,UTF8,fontset=fandol]{ctexart}
\usepackage[top=2.0cm,bottom=2.0cm,left=1.8cm,right=1.8cm,headheight=15pt]{geometry}
\usepackage{amsmath,amssymb,bm,booktabs,array,tabularx,longtable,enumitem,xcolor,tikz,fancyhdr,needspace,ulem}
\usepackage[most]{tcolorbox}
\usepackage{hyperref}
\usetikzlibrary{arrows.meta,arrows,positioning,calc,shapes,shapes.geometric,decorations.pathmorphing,decorations.pathreplacing,fit,backgrounds,intersections}
\definecolor{navy}{HTML}{1B365D}
\definecolor{tealaccent}{HTML}{006D77}
\definecolor{warnred}{HTML}{9E2A2B}
\definecolor{softbg}{HTML}{F4F7FA}
\definecolor{warnbg}{HTML}{FDF3F2}
\definecolor{tipbg}{HTML}{F0F7F7}
\definecolor{bordergray}{HTML}{CBD5E1}
\hypersetup{unicode=true,colorlinks=true,linkcolor=navy,urlcolor=tealaccent,bookmarksdepth=3}
\newtcolorbox{formulabox}[1][核心公式与基本规律]{enhanced,breakable,colback=softbg,colframe=navy,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newtcolorbox{typebox}[1][题型分析]{enhanced,breakable,colback=tipbg,colframe=tealaccent,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newtcolorbox{warnbox}[1][重点与易错点]{enhanced,breakable,colback=warnbg,colframe=warnred,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newtcolorbox{knowledgebox}[1][知识点]{enhanced,breakable,colback=softbg,colframe=navy,title=#1,fonttitle=\bfseries,boxrule=.6pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
\newenvironment{prob}[2]{\par\vspace{6pt}\noindent\textbf{\color{navy}#1}\ \textbf{#2}\par\nopagebreak\vspace{2pt}}{\par\vspace{4pt}}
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
\fancyhead[L]{\small\color{gray}__HEADER_L__}
\fancyhead[R]{\small\color{gray}__HEADER_R__}
\fancyfoot[C]{\thepage}
\emergencystretch=2em
\allowdisplaybreaks
\sloppy
\begin{document}
\thispagestyle{empty}
\begin{center}
\vspace*{2cm}
{\Huge\bfseries __TITLE__\par}
\vspace{0.6cm}
{\Large __SUBTITLE__\par}
\vspace{0.4cm}
{\large __VERSION__\par}
\vspace{0.3cm}
__DATE__\par
\end{center}
\clearpage
{\small\tableofcontents}
\clearpage
'''

def esc_title(s):
    # 标题里保留中文，转义少量字符
    return s.replace('&', r'\&').replace('%', r'\%').replace('#', r'\#').replace('_', r'\_')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--title'); ap.add_argument('--subtitle', default='')
    ap.add_argument('--version', default='资料整理版')
    ap.add_argument('--header', default='')
    ap.add_argument('--date', default='2026年11月30日')
    ap.add_argument('--workdir')
    args = ap.parse_args()

    src = Path(args.src).resolve()
    out = Path(args.out).resolve()
    text = src.read_text(encoding='utf8')
    md_dir = src.parent

    # 预提取第一个 h1 作为标题
    m = re.search(r'^#\s+(.*)$', text, re.M)
    auto_title = strip_tags(m.group(1)).strip() if m else src.stem
    title = args.title or auto_title

    work = Path(args.workdir) if args.workdir else (md_dir / '附件' / '构建临时' / (out.stem + '_md2pdf'))
    work.mkdir(parents=True, exist_ok=True)

    md = MarkdownIt('commonmark', {'html': True}).enable('table').enable('strikethrough')
    ctx = {'math': {}, 'raw': {}, 'md_dir': md_dir, 'work': work,
           'warnings': [], 'n_img': 0, 'seen_h1': [None]}
    body = convert(md, text, ctx)

    header_l = args.header or title
    pre = PREAMBLE
    pre = pre.replace('__HEADER_L__', esc_title(header_l))
    pre = pre.replace('__HEADER_R__', esc_title(args.version))
    pre = pre.replace('__TITLE__', esc_title(title))
    pre = pre.replace('__SUBTITLE__', esc_title(args.subtitle))
    pre = pre.replace('__VERSION__', esc_title(args.version))
    pre = pre.replace('__DATE__', esc_title(args.date))
    # 安全：禁止从正文注入
    assert not re.search(r'\\(?:input|include|write|openout|read|catcode|csname|directlua|usepackage|immediate)\b', body), 'unsafe body'
    (work / 'lecture.tex').write_text(pre + body + '\n\\end{document}\n', encoding='utf8')

    ok = False
    for i in range(3):
        p = subprocess.run(['xelatex', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'lecture.tex'],
                           cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (work / f'xelatex-pass{i+1}.txt').write_bytes(p.stdout)
        if p.returncode != 0:
            print(p.stdout[-6000:].decode('utf8', errors='replace'))
            raise SystemExit(f'xelatex failed pass {i+1}')
    produced = work / 'lecture.pdf'
    if not produced.exists():
        raise SystemExit('no PDF produced')
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(produced, out)
    print('OK', out, 'images=', ctx['n_img'])
    for w in ctx['warnings']:
        print('WARN', w)

if __name__ == '__main__':
    main()
