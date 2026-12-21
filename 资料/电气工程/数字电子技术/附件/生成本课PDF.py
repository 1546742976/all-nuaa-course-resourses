"""用仓库的 Markdown 转换器编排本课。默认先生成讲义，再用讲义书签生成题册。
依赖与 工具/生成课程PDF.py 一致。只在本目录的构建临时文件夹运行 XeLaTeX。
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pymupdf
from markdown_it import MarkdownIt

COURSE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(COURSE.parents[2] / "工具"))
import 生成课程PDF as pdf
from 考前题册 import ITEM, read_book

DATE = "2026年12月22日"
VERSION = "2026 秋 · 03302160"
STYLE = r"""
\usepackage{multicol}
\setlength\columnsep{15pt}
\setlength\parindent{0pt}
\setlength\parskip{3.5pt}
\setlength{\abovedisplayskip}{4pt}
\setlength{\belowdisplayskip}{4pt}
\setlength{\abovedisplayshortskip}{3pt}
\setlength{\belowdisplayshortskip}{3pt}
\ctexset{section={beforeskip=3pt,afterskip=7pt},subsubsection={format=\normalsize\bfseries\color{navy},beforeskip=3pt,afterskip=3pt}}
\definecolor{inkgray}{HTML}{43586B}
\renewcommand{\headrule}{\hbox to\headwidth{\color{bordergray}\leaders\hrule height .45pt\hfill}}
\newcommand{\chapindex}[1]{\par\addvspace{4pt}{\color{tealaccent}\bfseries #1}\par\nobreak}
\newcommand{\pointindex}[3]{\par\noindent\hyperref[#1]{\textcolor{inkgray}{#2}\enspace #3\leaders\hbox to .75em{\hfil.\hfil}\hfill\enspace\textbf{\pageref*{#1}}}\par}
\newenvironment{unitblock}{\par\addvspace{5pt}\noindent\begin{minipage}{\linewidth}\setlength{\parskip}{3.2pt}}{\end{minipage}\par}
\raggedbottom
"""

def directory(source, exam):
    """正文和目录从同一组标题生成，索引回指该考法的第一题或讲义框。"""
    title = "题型目录" if exam else "知识点目录"
    items = [r"\pdfbookmark[0]{" + title + r"}{index}",
             r"{\large\color{navy}\bfseries " + title + r"}\hfill{\small\color{inkgray} 点击条目跳转}\par",
             r"\begin{multicols}{2}\raggedcolumns\setlength{\parskip}{1.3pt}",
             r"\fontsize{9.3pt}{12.4pt}\selectfont" if not exam else r"\setlength{\parskip}{.65pt}\fontsize{9.0pt}{10.8pt}\selectfont"]
    n = 0
    for text in source.splitlines():
        if text.startswith("## "):
            items.append(r"\chapindex{"+pdf.esc(text[3:])+"}")
        elif text.startswith("### "):
            code, name = text[4:].split("｜", 1)
            ref = f"exercise-{n}" if exam else code.lower()
            items.append(r"\pointindex{"+ref+"}{"+code+"}{"+pdf.esc(name)+"}")
        elif ITEM.match(text):
            n += 1
    return "\n".join(items) + "\n" + r"\end{multicols}\clearpage" + "\n"

def cover(title, source, exam):
    if exam:
        part = pdf.exam_cover(exam[0], COURSE, exam[1])
        part = part.replace(r"\noindent{\LARGE\bfseries\color{navy}__TITLE__}\par",
                            r"{\centering\LARGE\bfseries\color{navy}__TITLE__\par}")
        part = part.replace("看懂条件，掌握核心方法","从化简、译码到触发器与计数").replace("独立做变式，限时检查得分","从级联、移位到 555 综合自测")

        part = part.replace(r"\arraystretch}{1.32}",r"\arraystretch}{1.22}")
        part = part.replace(r"\begingroup\small", r"\begingroup\fontsize{9.4pt}{12pt}\selectfont")
        part = part.replace(r"\hspace{1em}\allowbreak ", r"\hspace{.65em}\allowbreak ")
        part = part.replace("先读指定知识点，再跟着第一题写一遍。练习和自测先遮住解答，写完再核对。","带做题跟着写，独立练习遮住解答。自测计时后再核对，错题先查条件再重做。")
        part = part.replace("__TITLE__",title).replace("__VERSION__",VERSION).replace("__DATE__",DATE)
        return part + r"\clearpage" + "\n" + directory(source,True)
    return (r"{\centering\LARGE\color{navy}\bfseries " + title + r"\par}" + "\n"
            + r"{\centering\small\color{inkgray}" + VERSION + r"\qquad " + DATE + r"\par}"
            + r"\medskip{\color{tealaccent}\hrule}\medskip" + "\n" + directory(source,False))

def blocks(body, exam):
    """每个条目、题干与解答整体放置，将章名和考法标题放进首个条目。"""
    body = re.sub(r'\\Needspace\{\d+pt\}', '', body)
    body=body.replace('longtable','tabular').replace(r'\endhead','')
    marker = r"\subsubsection{" if exam else r"\pdfbookmark[2]{"
    out, prefix, serial = [], "", 0
    for bit in re.split(r'(?=\\(?:section\{|subsection\{|subsubsection\{|pdfbookmark\[2\]\{))',body):
        bit = bit.strip()
        if bit.startswith(r"\section{"):
            prefix += bit + "\n"
        elif bit.startswith(r"\subsection{"):
            head = re.match(r'\\subsection\{(.+?)\}',bit)[1]
            serial += 1
            prefix += (r"\pdfbookmark[2]{"+head+"}{method-"+str(serial)+"}\n"
                       +r"\begin{typebox}["+head+r"]"+"\n")
        elif bit.startswith(marker):
            if exam:
                if r"\begin{typebox}" in prefix:
                    first, bit = bit.split("\n", 1)

                    prefix += r"\vspace{-2pt}"+first+r"\vspace{-2pt}\end{typebox}"+"\n"
                bit = re.sub(r'(?m)^\\noindent\\textbf\{\\color\{navy\}考点\}.*$',
                             lambda m:r"{\small\color{inkgray}"+m[0]+r"\par}",bit)

            else:
                bit = bit.replace(r"\colorbox{tipbg}",r"\colorbox{tealaccent!8!white}")
            out.append("\\begin{unitblock}\n"+prefix+bit+"\n\\end{unitblock}")
            prefix = ""
        elif bit:
            prefix += bit + "\n"
    assert not prefix.strip() and out, prefix
    return "\n".join(out)

def render(name):
    path=COURSE/(name+".md")
    source=path.read_text(encoding="utf-8")
    title=source.splitlines()[0][2:]
    exam=read_book(path) if name=="题目与解答" else None
    if exam:
        source = source.splitlines()[0] + "\n\n" + exam[1]
    work=COURSE/"附件"/"构建临时"/name
    work.mkdir(exist_ok=True,parents=True)
    ctx=dict(math={},raw={},md_dir=COURSE,work=work,warnings=[],n_img=0,seen_h1=[None],
             exam=bool(exam),exam_source=exam[1] if exam else "")
    md=MarkdownIt("commonmark",{"html":True}).enable("table").enable("strikethrough")
    body=pdf.convert(md,source,ctx)
    if not exam:
        # 封面各知识点各自建立目标，避免同章条目回到章首。
        body=re.sub(r'\\hypertarget\{k-\d+\}\{\}\\label\{k-\d+\}', '', body)
        body=re.sub(r'(\\pdfbookmark\[2\]\{K-(\d+).+?\}\{box-k-\d+\})',
                    lambda m: m[1]+r'\phantomsection\label{k-'+m[2]+'}',body)
    body=re.sub(r'(?m)^.*?\\subsubsection\{(?:P-|S-K-).*$',lambda m:m[0].replace(r'$\cdot$','·'),body)
    if ctx["warnings"]:
        raise RuntimeError(ctx["warnings"])
    assert not re.search(r'\\(?:input|include|write|openout|read|catcode|csname|directlua|usepackage|immediate)\b',body)
    head=pdf.PREAMBLE.partition(r"\begin{document}")[0].replace("__HEADER_L__",title).replace("__HEADER_R__",VERSION)
    tex=(head.replace("enhanced,breakable,", "enhanced,") + STYLE
         + r"\hypersetup{pdftitle={"+title+r"},pdfsubject={03302160}}"+"\n"
         +r"\begin{document}"+"\n"+cover(title,source,exam)+blocks(body,exam)+"\n"+r"\end{document}")
    (work/"lecture.tex").write_text(tex,encoding="utf8")
    for i in range(3):
        p=subprocess.run(["xelatex","-no-shell-escape","-interaction=nonstopmode","-halt-on-error","lecture.tex"],
                         cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (work/f"pass{i+1}.txt").write_bytes(p.stdout)
        if p.returncode:
            raise RuntimeError(p.stdout.decode("utf8",errors="replace")[-1400:])
    report=(work/"lecture.log").read_text(encoding="utf-8",errors="replace")
    for line in report.splitlines():
        if re.search(r'Overfull|Missing character|undefined references|multiply defined',line):
            print(line[:150])
    with pymupdf.open(work/"lecture.pdf") as doc:
        toc=doc.get_toc()
        print(name,"页数",len(doc),"书签",len(toc))
        expected=re.findall(r"^#### ([\w-]+)｜" if exam else r"^### (K-\d+)｜",source,re.M)
        actual=[t.split("｜")[0] for _,t,_ in toc if t.startswith(("P-", "S-K-") if exam else "K-")]
        assert expected==actual, (len(actual),len(expected),actual[:3])
    shutil.copyfile(work/"lecture.pdf",COURSE/(name+".pdf"))

if __name__=="__main__":
    for book in sys.argv[1:] or ("讲义","题目与解答"):
        if book not in ("讲义","题目与解答"):
            raise SystemExit("参数为 讲义 或 题目与解答")
        render(book)
