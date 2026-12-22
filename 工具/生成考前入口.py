"""从本地题库和两份课程 PDF 生成可离线打开的考前目录。"""
import json
from html import escape
from pathlib import Path
from urllib.parse import quote
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'practice/data'


def read(name):
    return json.loads((DATA / name).read_text('utf8'))


def link(folder, file, caption, page=None):
    path = folder / file
    if not path.is_file():
        raise FileNotFoundError(path)
    href = quote(path.relative_to(ROOT).as_posix()) + (f'#page={page}' if page else '')
    return f'<a href="{href}">{escape(caption)}</a>'


def main():
    courses, disciplines = [], []
    for info in read('catalog.json'):
        book = read(info['file'])
        if not book.get('studyPlan'):
            continue
        topic = info['discipline']
        if topic not in disciplines:
            disciplines.append(topic)
        title = info['title']
        search = " ".join([title, *info.get('searchNames', [])])
        folder = ROOT / '资料' / topic / title
        plan = book['studyPlan']
        numbers = [sum(len(v['ids']) for v in plan[n+1:n+4]) for n in (0, 5)]
        notes = read(info['id'] + '-notes.json')
        items = [link(folder, '讲义.pdf', note['title'] + ' · ' + str(note['pdfPage']), note['pdfPage'])
                 for note in notes.values() if note.get('pdfPage')]
        links = []
        for file, label in [('题目与解答.pdf', '题册'), ('讲义.pdf', '讲义')]:
            with pymupdf.open(folder / file) as doc:
                links.append(link(folder, file, f'{label} · {len(doc)} 页'))
        links.append(link(folder, '整理记录.md', '来源与缺口'))
        if info.get("finalTitle"):
            title = info["finalTitle"] + "（" + title + "）" if title == "数字电子技术" else info["finalTitle"]
            mode = info.get("finalMode", "")
            label = "结课任务" if "任务" in mode else "绪论测评" if "测评" in mode else "复习范围" if "待核" in mode else "期末考点热点图"
            links.append(f'<a href="https://1546742976.github.io/all-nuaa-course-resourses/practice/?heatmap={quote(info["id"])}">{label}（联网）</a>')
            links.append(f'<a href="https://1546742976.github.io/all-nuaa-course-resourses/practice/?course={quote(info["id"])}">在线刷题</a>')
        courses.append(f'''<article data-subject="{escape(topic)}" data-aliases="{escape(search)}"><div><small>{escape(topic)}</small>
<h2>{escape(title)}</h2><p>第一天 {numbers[0]} 题　第二天 {numbers[1]} 题　全册 {info["count"]} 题</p></div>
<nav>{"".join(links)}</nav><details><summary>按知识点跳到讲义页 · {len(items)} 项</summary>
<section>{"".join(items)}</section></details></article>''')
    options = ''.join(f'<option>{escape(s)}</option>' for s in disciplines)
    page = '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>考前两天 · 南航课程速查</title><style>
*{box-sizing:border-box}body{background:#f3f6f7;color:#15334c;margin:0;font:16px/1.55 "Microsoft YaHei",sans-serif}main{max-width:1080px;margin:auto;padding:28px 5%}
h1,h2,p{margin:0}h1{font-size:clamp(26px,4vw,38px);letter-spacing:.03em}h2{font-size:20px;margin:3px 0}p{font-size:14px;color:#415d6b}
header{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-bottom:14px}
a{color:#006967;text-decoration:none}a:hover{text-decoration:underline}form{display:flex;position:sticky;top:0;gap:10px;padding:16px 0;background:#f3f6f7;align-items:center}
input,select{border-radius:6px;border:1px solid #a5bdc2;min-width:0;font:inherit;padding:10px;background:white;color:inherit}
input{flex:1}select{max-width:32%}article{background:white;margin-bottom:12px;display:grid;grid-template-columns:1fr auto;align-items:center;gap:12px;padding:20px 24px;border:1px solid #dbe6e8;border-radius:10px}
nav,section{display:flex;gap:10px;flex-wrap:wrap;align-items:center}nav a{padding:8px 13px;border-radius:6px;font-size:14px;background:#e6f1f1}
nav a:first-child{background:#006665;color:#fff}nav a:last-child{background:transparent;padding:6px}
small,summary{color:#326475;font-size:14px}summary{cursor:pointer}details{grid-column:1/-1}section{padding-top:12px}
section a{padding:6px 10px;font-size:14px;border-radius:4px;background:#f2f7f7}[hidden]{display:none}output{font-size:14px}
@media(max-width:715px){article{grid-template-columns:1fr;padding:16px}nav{gap:6px}nav a{padding:8px}form{gap:6px}select,input{font-size:14px}}
</style></head><body><main><header><h1>考前两天</h1><nav><a href="知识点汇编.pdf">知识点汇编</a><a href="各科题数.csv">逐课统计</a></nav></header>
<p>先开题册第 1 页，按页码查讲义。一天 8 小时，先跟做，再遮住解答独立练。第二天增加变式和 120 分钟自测。</p>
<form onsubmit="return false"><input id="query" type="search" placeholder="查课程或知识点" aria-label="查课程或知识点"><select id="subject" aria-label="学科"><option value="">全部学科</option>__OPTIONS__</select><output></output></form>
__CARDS__
</main><script>
const q=document.querySelector('input'),subject=document.querySelector('select'),rows=[...document.querySelectorAll('article')];
function filter(){
 const normalize=s=>s.normalize("NFKC").toLowerCase().replace(/\\s+/g,"");
 const word=normalize(q.value);let count=0;
 for(const row of rows){
   const course=normalize(row.querySelector('h2').textContent+' '+row.dataset.aliases).includes(word);
   const hits=[...row.querySelectorAll('section a')].filter(a=>{a.hidden=!course&&!normalize(a.textContent).includes(word);return !a.hidden});
   row.hidden=!!(subject.value&&row.dataset.subject!==subject.value)||(!course&&!hits.length);
   row.querySelector('details').open=!course&&!row.hidden;
   if(!row.hidden)count++;
 }
 document.querySelector('output').textContent=count+' 门';
}
q.oninput=subject.onchange=filter;filter();
</script></body></html>'''
    dest = ROOT / '考前速查.html'
    dest.write_text(page.replace('__OPTIONS__', options).replace('__CARDS__', '\n'.join(courses)), 'utf8')
    print(dest.name, len(courses), '门')


if __name__ == '__main__':
    main()
