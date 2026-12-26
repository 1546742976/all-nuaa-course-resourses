"""将一门考前版课程的两份源稿排成可交叉跳转的 PDF。

python 工具/生成考前双册.py 资料/数学/概率论与数理统计 --version "2026 秋 · 08102070" --date 2026-12-22
依赖生成课程PDF.py 使用的环境和 XeLaTeX。只接受仓库内经审查的考前版源稿。
"""
import argparse
import datetime
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pymupdf
from markdown_it import MarkdownIt

import 生成课程PDF as pdf
from 考前题册 import ITEM, read_book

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
\tcbset{coursebreak/.style={breakable}}
\newenvironment{unitblock}{%
  \par\addvspace{5pt}\noindent\begin{minipage}{\linewidth}%
  \setlength{\parskip}{3.2pt}\tcbset{coursebreak/.style={breakable=false}}%
}{\end{minipage}\par}
\raggedbottom
"""

def directory(source, exam, compact=False):
    """正文和目录从同一组标题生成，索引回指该考法的第一题或讲义框。"""
    title = "题型目录" if exam else "知识点目录"
    items = [r"\pdfbookmark[0]{" + title + r"}{index}",
             r"{\large\color{navy}\bfseries " + title + r"}\hfill{\small\color{inkgray} 点击条目跳转}\par",
             r"\begin{multicols}{2}\raggedcolumns\setlength{\parskip}{1.3pt}",
             r"\fontsize{9.3pt}{12.4pt}\selectfont" if not exam else r"\setlength{\parskip}{.65pt}\fontsize{9.0pt}{10.8pt}\selectfont"]
    if compact:
        # 只压缩目录行距，正文和题图保持原尺寸。
        items[-1] = (r"\setlength{\parskip}{.2pt}\linespread{1.02}\fontsize{9pt}{11pt}\selectfont"
                     r"\renewcommand{\chapindex}[1]{\par\addvspace{2pt}{\color{tealaccent}\bfseries #1}\par\nobreak}")
        # 双栏每栏超过 60 条时再收紧约 2% 的目录行距，给章标题留空间。
        entries = sum(s.startswith(("## ", "### ")) for s in source.splitlines())
        if exam and entries > 120:
            items[-1] = items[-1].replace(r"\linespread{1.02}", r"\linespread{1.00}")
        # 机械设计等长目录需给每章标题的段前距和页脚留空。
        if exam and entries > 122:
            items[-1] = items[-1].replace(r"\fontsize{9pt}{11pt}", r"\fontsize{9pt}{10.6pt}")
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

def cover(title, source, exam, course, version, date, goals, compact=False):
    if exam:
        part = pdf.exam_cover(exam[0], course, exam[1])
        part = part.replace(r"\noindent{\LARGE\bfseries\color{navy}__TITLE__}\par",
                            r"{\centering\LARGE\bfseries\color{navy}__TITLE__\par}")
        part = part.replace("看懂条件，掌握核心方法",pdf.esc(goals[0])).replace("独立做变式，限时检查得分",pdf.esc(goals[1]))

        part = part.replace(r"\arraystretch}{1.32}",r"\arraystretch}{1.22}")
        part = part.replace(r"\begingroup\small", r"\begingroup\fontsize{9.4pt}{12pt}\selectfont")
        part = part.replace(r"\hspace{1em}\allowbreak ", r"\hspace{.65em}\allowbreak ")
        part = part.replace("先读指定知识点，再跟着第一题写一遍。练习和自测先遮住解答，写完再核对。","带做题跟着写，独立练习遮住解答。自测计时后再核对，错题先查条件再重做。")
        part = part.replace("__TITLE__",title).replace("__VERSION__",version).replace("__DATE__",date)
        if "共用原文 · " in exam[1]:
            part = part.replace("带做题跟着写，独立练习遮住解答。自测计时后再核对，错题先查条件再重做。",
                                "先看对应阅读原文再作答，遮住解答。限时自测先做阅读，再完成两篇写作。")
            labels = [qid for step in exam[0] for qid in step["ids"] if qid.startswith("P-")]
            if labels and all(re.fullmatch(r"P-\d{6}", qid) and qid[:5] == labels[0][:5] for qid in labels):
                prefix = labels[0][:5]
                part = re.sub(r"(\\hyperref\[exercise-\d+\]\{)" + prefix, r"\1", part)
                part = part.replace("编号后的数字是页码。基础栏查讲义，练习栏点击题号跳到本册对应页。",
                                    "基础栏查讲义。练习题省略前缀 " + prefix + "，编号后的数字是页码。点击题号跳转。")
                part = part.replace(r"\fontsize{9.4pt}{12pt}", r"\fontsize{9.2pt}{11pt}")
                part = part.replace(r"\hspace{.65em}", r"\hspace{.55em}")
        return part + r"\clearpage" + "\n" + directory(source,True,compact)
    return (r"{\centering\LARGE\color{navy}\bfseries " + title + r"\par}" + "\n"
            + r"{\centering\small\color{inkgray}" + version + r"\qquad " + date + r"\par}"
            + r"\medskip{\color{tealaccent}\hrule}\medskip" + "\n" + directory(source,False,compact))

def blocks(body, exam, keep_last=False, keep_topics=False):
    """每个条目、题干与解答整体放置，将章名和考法标题放进首个条目。"""
    body = re.sub(r'\\Needspace\{\d+pt\}', '', body)

    marker = r"\subsubsection{" if exam else r"\pdfbookmark[2]{"
    out, prefix, serial = [], "", 0
    for bit in re.split(r'(?=\\(?:section\{|subsection\{|subsubsection\{|pdfbookmark\[2\]\{))',body):
        bit = bit.strip()
        if bit.startswith(r"\section{"):
            if exam and r"\textbf{共用原文 " in bit:
                shared = re.search(r"共用原文 .*?([A-Z]\d+)\}", bit)
                if shared:
                    bit = bit.replace(r"\textbf{共用原文 ", r"\phantomsection\label{passage-" + shared[1] + r"}\textbf{共用原文 ", 1)
                # 一篇长文服务一组独立题。原文可分页，不能和第一题塞进同一个不可分页的框。
                out.append(r"\clearpage\begingroup\linespread{1.04}\fontsize{10.6pt}{14pt}\selectfont" +
                           "\n" + bit + "\n" + r"\endgroup\clearpage")
            else:
                prefix += bit + "\n"
        elif bit.startswith(r"\subsection{"):
            head = re.match(r'\\subsection\{(.+)\}',bit)[1]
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
            # 转换器已将长表移至知识框之外。保留长表分页和重复表头，
            # 否则多页分位点表被压进一个不可分页的 minipage 会被裁掉。
            whole = prefix + bit
            if exam and r"\textbf{共用原文 " in body:
                whole = re.sub(r"(?m)^阅读 ([A-Z]\d+)。",
                               lambda m: r"\hyperref[passage-" + m[1] + "]{阅读 " + m[1] + r"（第 \pageref*{passage-" + m[1] + "} 页）}。", whole)
            if exam and len(re.findall(r"\b[a-zA-Z]{2,}\b", bit)) > 260:
                whole = r"\linespread{1.03}\fontsize{10.4pt}{13.7pt}\selectfont " + whole
            if r"\begin{longtable}" in whole and whole.count(r"\\") >= 22:
                whole = whole.replace(r"\begin{knowledgebox}[续]", r"\Needspace{110pt}\begin{knowledgebox}[续]")
                out.append(r"\Needspace{180pt}" + whole)
            else:
                whole = whole.replace("longtable", "tabular").replace(r"\endhead", "")
                out.append("\\begin{unitblock}\n" + whole + "\n\\end{unitblock}")
            prefix = ""
        elif bit:
            prefix += bit + "\n"
    assert not prefix.strip() and out, prefix
    if exam and keep_last:
        # 对较短的末组题保留整组空间，避免最后一小题独占一页。
        last = max(i for i, block in enumerate(out) if r"\begin{typebox}" in block)
        out[last] = r"\Needspace{300pt}" + out[last]
    elif not exam and keep_topics and len(out) >= 3:
        # 避免讲义末页只有一个很短的知识框。
        out[-3] = r"\Needspace{330pt}" + out[-3]
    return "\n".join(out)

def check_boxes(doc):
    """正文不能被随后绘制的通栏色块遮挡。文本层和书签仍然存在时也要检出。"""
    for page in doc:
        previous_text = []
        for kind, (x0, y0, x1, y1) in page.get_bboxlog():
            if kind == "fill-text":
                previous_text.append((x0, y0, x1, y1))
            elif kind == "fill-path" and x1 - x0 > page.rect.width * .70 and y1 - y0 > 4:
                for left, top, right, bottom in previous_text:
                    overlap = min(y1, bottom) - max(y0, top)
                    if left < x1 - 2 and right > x0 + 2 and overlap > max(3.1, .26 * (bottom - top)):
                        raise ValueError(f"第 {page.number + 1} 页有色块遮挡文字，检查纵坐标 {top:.1f} pt 附近")


def render(course, name, version, date, goals, compact=False, keep_last=False, keep_topics=False):
    path=course/(name+".md")
    source=path.read_text(encoding="utf-8-sig")
    title=pdf.esc(source.splitlines()[0][2:])
    exam=read_book(path) if name=="题目与解答" else None
    if name=="题目与解答" and not exam:
        raise ValueError("题册需包含考前版标记和学习路线")
    if exam:
        source = source.splitlines()[0] + "\n\n" + exam[1]
    work=course/"附件"/"构建临时"/name
    work.mkdir(exist_ok=True,parents=True)
    ctx=dict(math={},raw={},md_dir=course,work=work,warnings=[],n_img=0,seen_h1=[None],
             exam=bool(exam),exam_source=exam[1] if exam else "")
    md=MarkdownIt("commonmark",{"html":True}).enable("table").enable("strikethrough")
    body=pdf.convert(md,source,ctx)
    if not exam:
        # 封面各知识点各自建立目标，避免同章条目回到章首。
        body=re.sub(r'\\hypertarget\{k-\d+\}\{\}\\label\{k-\d+\}', '', body)
        body=re.sub(r'(\\pdfbookmark\[2\]\{K-(\d+).+?\}\{box-k-\d+\})',
                    lambda m: m[1]+r'\phantomsection\label{k-'+m[2]+'}',body)
    body=re.sub(r'(?m)^.*?\\subsubsection\{(?:P-|S-K-|C-|q-|n-).*$',lambda m:m[0].replace(r'$\cdot$','·'),body)
    if ctx["warnings"]:
        raise RuntimeError(ctx["warnings"])
    assert not re.search(r'\\(?:input|include|write|openout|read|catcode|csname|directlua|usepackage|immediate)\b',body)
    head=pdf.PREAMBLE.partition(r"\begin{document}")[0].replace("__HEADER_L__",title).replace("__HEADER_R__",version)
    # 整块移页的 minipage 内若再用 breakable，tcolorbox 会照上一页剩余的
    # 高度反复切框。仅在 unitblock 内禁止二次切分，长表仍可自行跨页。
    head=head.replace("enhanced,breakable,", "enhanced,coursebreak,").replace("headheight=15pt", "headheight=21pt")
    if "玕" in source:
        head += r"\newCJKfontfamily\rarehan{HaranoAjiMincho-Regular.otf}" + "\n"
    tex=(head + STYLE
         + r"\hypersetup{pdftitle={"+title+r"},pdfsubject={"+version+r"}}"+"\n"
         +r"\begin{document}"+"\n"+cover(title,source,exam,course,version,date,goals,compact)+blocks(body,exam,keep_last,keep_topics)+"\n"+r"\end{document}")
    (work/"lecture.tex").write_text(tex,encoding="utf8")
    for i in range(3):
        p=subprocess.run(["xelatex","-no-shell-escape","-interaction=nonstopmode","-halt-on-error","lecture.tex"],
                         cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (work/f"pass{i+1}.txt").write_bytes(p.stdout)
        if p.returncode:
            raise RuntimeError(p.stdout.decode("utf8",errors="replace")[-1400:])
    report=(work/"lecture.log").read_text(encoding="utf-8",errors="replace")
    if re.search(r"Package tcolorbox Warning:.*overfull", report, re.I):
        raise ValueError(f"{name} 的内容框溢出，请检查 {work / 'lecture.log'}")
    for line in report.splitlines():
        if re.search(r'Overfull|Missing character|undefined references|multiply defined',line):
            print(line[:150])
    with pymupdf.open(work/"lecture.pdf") as doc:
        check_boxes(doc)
        toc=doc.get_toc()
        print(name,"页数",len(doc),"书签",len(toc))
        expected=re.findall(r"^#### ([\w-]+)｜" if exam else r"^### (K-\d+)｜",source,re.M)
        actual=[t.split("｜")[0] for _,t,_ in toc if t.startswith(("P-", "S-K-", "C-", "q-", "n-") if exam else "K-")]
        assert expected==actual, (len(actual),len(expected),actual[:3])
    shutil.copyfile(work/"lecture.pdf",course/(name+".pdf"))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--version", required=True)
    ap.add_argument("--date", type=datetime.date.fromisoformat, required=True)
    ap.add_argument("--book", choices=("讲义", "题目与解答"))
    ap.add_argument("--goal", nargs=2, default=("读懂条件，写出第一步", "独立做变式，限时自查"))
    ap.add_argument("--compact-index", action="store_true", help="减小目录行距，适用于目录仅溢出几行")
    ap.add_argument("--keep-last-group", action="store_true", help="为题册末组短题预留空间")
    ap.add_argument("--keep-last-topics", action="store_true", help="为讲义末尾三个短条目预留空间")
    args = ap.parse_args()
    date = f"{args.date.year}年{args.date.month}月{args.date.day}日"
    for name in ([args.book] if args.book else ("讲义", "题目与解答")):
        render(args.folder.resolve(), name, pdf.esc(args.version), date, args.goal, args.compact_index,
               args.keep_last_group, args.keep_last_topics)


if __name__ == "__main__":
    main()
