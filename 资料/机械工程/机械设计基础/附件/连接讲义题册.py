"""为两份已导出的机械设计资料补充跨册编号跳转。

先在同一目录放置讲义.pdf 和题目与解答.pdf，再执行：
    python 连接讲义题册.py <两份 PDF 所在目录>
脚本只链接本册没有、另一册存在的 C/K/P 命名目标；已有链接不覆盖。
"""
from pathlib import Path
import re
import sys
import pymupdf as pdf

root = Path(sys.argv[1]).resolve()
paths = {name: root / (name + '.pdf') for name in ('讲义', '题目与解答')}
for path in paths.values():
    if not path.is_file():
        raise FileNotFoundError(path)

# Freeze destination sets before writing either document.
with pdf.open(paths['讲义']) as lecture, pdf.open(paths['题目与解答']) as exercise:
    names = {
        '讲义': set(lecture.resolve_names()),
        '题目与解答': set(exercise.resolve_names()),
    }

for name, other in (('讲义', '题目与解答'), ('题目与解答', '讲义')):
    with pdf.open(paths[name]) as doc:
        targets = {x.lower() for x in names[other] - names[name]
                   if re.fullmatch(r'[ckp]-\d+', x, re.I)}
        added = 0
        for index in range(len(doc)):
            page = doc[index]
            ids = set()
            for word in page.get_text('words'):
                ids.update(m.group().lower() for m in re.finditer(r'(?<![A-Za-z0-9])[CKP]-\d+(?![0-9])', word[4], re.I))
            candidates = []
            for target in sorted(ids & targets):
                for rect in page.search_for(target.upper()):
                    label = page.get_textbox(rect).strip()
                    if re.fullmatch(re.escape(target.upper()) + r'[，。；：、）】〉》]*', label.upper()):
                        candidates.append((target, rect))
            existing = [a['from'] for a in page.get_links()]
            for target, rect in candidates:
                if any(rect.intersects(a) for a in existing):
                    continue
                before = {a['xref'] for a in page.get_links()}
                page.insert_link({'kind': pdf.LINK_GOTOR, 'from': rect,
                                  'file': 'target.pdf', 'page': -1, 'to': target})
                page = doc.reload_page(page)
                new = [a for a in page.get_links() if a['xref'] not in before]
                if len(new) != 1:
                    raise RuntimeError(f'{name} 第 {index+1} 页无法识别新链接：{target}')
                filename = pdf.get_pdf_str(other + '.pdf')
                doc.xref_set_key(new[0]['xref'], 'A/F',
                                 f'<</Type/Filespec/F {filename}/UF {filename}>>')
                existing.append(rect)
                added += 1
        temporary = root / (name + '-链接临时.pdf')
        doc.save(temporary, garbage=3, deflate=True)
    temporary.replace(paths[name])
    print(f'{name}: 新增跨册编号链接 {added}')
