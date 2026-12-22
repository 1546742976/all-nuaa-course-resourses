"""从当前课程目录生成导图、大纲、讲义和练习数据。"""
import hashlib
import base64
import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from 考前题册 import read_book, import_book, check_plan, history_links

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "practice"
ANCHOR = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']\s*></a>', re.I)
ID = re.compile(r'\b[PKC]-\d+(?:[a-z]\b)?', re.I)
HEAD = re.compile(r'^(#{2,6})\s+(.+)$', re.M)
ANSWER = re.compile(r'(?:^[ \t]*|(?=\*\*(?:答|解|证明|参考|说明))|(?=【(?:解|答|证明)】))(?:#{3,6} |[*]{1,2})?(?:【[^】\n]*(?:答|解|证明|推导|核算|课件结果)[^】\n]*】|(?:课件答案要点|整理补解|整理推导|原页解法转写|解题要点|参考说明|来源答案|原资料解释|原资料解答|原答要点|原页解法|答案提示|参考答案|说明|解答|答案|解法|解析|解题过程|解题思路|证明|解|答)(?=[（(。：:*　 \n])(?:[（(][^）)\n]*[）)])?[。:：]?(?:\*\*)?[：:]?)', re.M)
SUB = re.compile(r'^(?:(?:#{4,6} |\*\*)第\s*(\d+)\s*题|(\d+)[.．、]\s+)', re.M)
LINK = re.compile(r'(!?)\[([^\]\n]*)\]\(([^)\n]+)\)')
# TeX 中的方括号和坐标、程序中的下标及函数调用都可能形似 Markdown 链接。
PROTECTED = re.compile(r'^\x60{3}[^\n]*\n[\s\S]*?^\x60{3}[ \t]*$|'
                       r'\x60[^\x60\n]*\x60|(?<!\\)\$\$[\s\S]+?(?<!\\)\$\$|'
                       r'(?<!\\)\$[^$\n]+?(?<!\\)\$', re.M)
ASSET_TYPES = {'.svg','.png','.jpg','.jpeg','.webp','.gif'}
def slug(s):
    return hashlib.sha256(s.encode()).hexdigest()[:14]

def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n','utf8')

def blocks(text, pattern):
    matches = list(pattern.finditer(text))
    for i, m in enumerate(matches):
        yield m, text[m.end():matches[i+1].start() if i+1<len(matches) else None].strip()

def heading_parts(text):
    # A heading inside a fenced code sample is never a section boundary.
    masked = re.sub(r'^\x60{3}[^\n]*\n[\s\S]*?^\x60{3}[ \t]*$',lambda m:' '*len(m[0]),text,flags=re.M)
    matches=list(HEAD.finditer(masked))
    for i,m in enumerate(matches):
        yield len(m[1]), ANCHOR.sub('',m[2]).strip(), text[m.end():matches[i+1].start() if i+1<len(matches) else None].strip()

class Course:
    def __init__(self, folder, cid, data):
        self.folder,self.cid,self.data=folder,cid,data
        self.notes,self.questions,self.issues,self.duplicates={},{},[],[]
        self.parents={}
        self.files=[]
        self.refs=[]
        self.links={}
        self.figure_cache={}
        self.exam_edition=False
    def embedded_figures(self, text):
        """将本课程可编辑题图转为网页内嵌图，不保留额外附件。"""
        if r'\begin{tikzpicture}' not in text or not (
                self.exam_edition or self.folder.name in {'机械设计基础', '大学物理'}):
            return text
        def render(match):
            block=match[1]
            pictures=re.findall(r'\\begin\{tikzpicture\}[\s\S]*?\\end\{tikzpicture\}',block)
            if not pictures:
                layout=re.sub(r'\\(?:Needspace|needspace)\{[^{}]*\}|\\(?:par|newpage|clearpage|pagebreak)\b','',block)
                if not layout.strip():
                    return ''
                return match[0]
            return '\n\n'.join(render_picture(source) for source in pictures)
        def render_picture(source):
            digest=hashlib.sha256(source.encode('utf8')).hexdigest()
            if digest not in self.figure_cache:
                import pymupdf
                document=('\\documentclass[tikz,border=3pt]{standalone}\n'
                          '\\usepackage{ctex,amsmath,amssymb,bm}\n'
                          '\\definecolor{navy}{HTML}{1B365D}\n'
                          '\\definecolor{tealaccent}{HTML}{006D77}\n'
                          '\\usetikzlibrary{arrows.meta,arrows,positioning,calc,shapes,decorations.pathmorphing}\n'
                          '\\begin{document}\n'+source+
                          '\n\\end{document}\n')
                # 图的前导、内容或导出精度变化时都需重新编译。缓存不进入发布目录。
                folder_cache=ROOT/'tmp'/'课程题图库'
                folder_cache.mkdir(parents=True,exist_ok=True)
                fingerprint=hashlib.sha256(('png-2x\n'+document).encode('utf8')).hexdigest()
                target=folder_cache/(fingerprint+'.png')
                png=target.read_bytes() if target.is_file() else b''
                if not (png.startswith(b'\x89PNG\r\n\x1a\n') and png.endswith(b'IEND\xaeB\x60\x82')):
                    png=compile_png(document,pymupdf)
                    with tempfile.NamedTemporaryFile(dir=folder_cache,delete=False) as out:
                        out.write(png)
                    Path(out.name).replace(target)
                self.figure_cache[digest]=base64.b64encode(png).decode('ascii')
            return '![题图](data:image/png;base64,'+self.figure_cache[digest]+')'
        def compile_png(document,pymupdf):
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)
                (folder/'figure.tex').write_text(document,encoding='utf8')
                result=subprocess.run(['xelatex','-no-shell-escape','-halt-on-error',
                                       '-interaction=nonstopmode','figure.tex'],
                                      cwd=folder,stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT,timeout=60)
                if result.returncode:
                    raise ValueError(self.folder.name+'题图生成失败：'+
                                     result.stdout.decode('utf8',errors='replace')[-1200:])
                log=(folder/'figure.log').read_text('utf8',errors='replace')
                if 'Missing character:' in log:
                    raise ValueError(self.folder.name+'题图缺字 '+log[log.index('Missing character:'):][:150])
                with pymupdf.open(folder/'figure.pdf') as doc:
                    return doc[0].get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False).tobytes('png')
        return re.sub(r'^```(?:\{=latex\}|latex|tex)[ \t]*\r?\n([\s\S]*?)^```[ \t]*$',
                      render,text,flags=re.M)
    def material(self,text):
        def replace(m):
            image,label,url=m.groups()
            if image and re.fullmatch(r'data:image/png;base64,[A-Za-z0-9+/=]+',url):
                return m[0]
            u=urlsplit(unquote(url.strip('<>')))
            if not image:
                if u.path in ('讲义.md','题目与解答.md') and u.fragment:
                    return f'[{label}](?course={self.cid}&ref={u.fragment.upper()})'
                if u.scheme in ('https','http'): return m[0]
                return label
            path=self.folder/u.path
            if u.netloc=='raw.githubusercontent.com' and '/资料/' in u.path:
                path=ROOT/'资料'/u.path.split('/资料/',1)[1]
                pinned=re.fullmatch(r'/1546742976/all-nuaa-course-resourses/([a-fA-F0-9]{40})/(资料/.+)',u.path)
                if not path.is_file() and pinned and path.suffix.lower() in ASSET_TYPES:
                    asset=slug(u.path)+path.suffix.lower()
                    out=self.data/'assets'/asset
                    if not out.exists():
                        ref=pinned[1]+':'+pinned[2]
                        out.write_bytes(subprocess.check_output(['git','show',ref],cwd=ROOT))
                    return f'![{label}](data/assets/{asset})'
            if not path.resolve().is_relative_to((ROOT/'资料').resolve()) or not path.is_file() or path.suffix.lower() not in ASSET_TYPES:
                raise ValueError(f'{self.folder.name} 图片缺失：{url}')
            asset=slug(path.relative_to(ROOT).as_posix())+path.suffix.lower()
            self.links[asset]=path
            return f'![{label}](data/assets/{asset})'
        parts = []
        start = 0
        for match in PROTECTED.finditer(text):
            parts.extend((LINK.sub(replace, ANCHOR.sub('', text[start:match.start()])), match[0]))
            start = match.end()
        parts.append(LINK.sub(replace, ANCHOR.sub('', text[start:])))
        return self.embedded_figures(''.join(parts)).strip()
    def lecture(self,text):
        self.exam_edition = '｜考前讲义' in text.split('\n', 1)[0]
        stack=[]
        pending=[]
        for level,title,raw in heading_parts(text):
            while stack and stack[-1][0]>=level: stack.pop()
            explicit=ID.search(title)
            key=explicit[0].upper() if explicit else (pending[-1].upper() if pending else 'n-'+slug('/'.join([s[2] for s in stack]+[title])))
            pending=re.findall(r'<a (?:id|name)="([^"]+)"></a>\s*$',raw)
            if key in self.notes: key+='-'+slug(title)
            parent=stack[-1][1] if stack else None
            self.parents[key]=parent
            self.notes[key]=dict(title=title,chapter=stack[0][2] if stack else title,text=self.material(raw))
            stack.append((level,key,title))
        if not self.notes:
            self.notes['overview']=dict(title='讲义',chapter='讲义',text=self.material(text))
        if self.exam_edition:
            # 旧版的多个锚点可能指向同一个知识点，不把别名算成新增考点。
            groups = re.finditer(r'(?m)^((?:<a id="[\w-]+"></a>\s*)+)### ([KC]-\d+)｜', text)
            known = set(self.notes)
            for match in groups:
                key = match[2]
                for raw in ANCHOR.findall(match[1]):
                    alias = raw.upper()
                    if (alias == key or alias in self.notes[key].get('aliases', [])
                            or not re.fullmatch(r'[KCP]-\d+',alias)):
                        continue
                    if alias in known:
                        raise ValueError(f'{self.folder.name} 讲义别名冲突 {alias}')
                    known.add(alias)
                    self.notes[key].setdefault('aliases', []).append(alias)
    def add(self,qid,title,raw,chapter,meta,file):
        if qid in self.questions:
            self.duplicates.append(f'{file} · {qid}'); return
        ans=ANSWER.search(raw)
        marked=re.search(r'^\*\*(?:课件答案(?:框架)?|整理核对|原答(?:与整理复核)?|整理补充|原页图和解法转写|整理思路，非原课件标准答案)[。：:]?\*\*',raw,re.M)
        if marked and (not ans or marked.start()<ans.start()):
            ans=marked
        if not ans and self.folder.name=='初等数论':
            ans=re.search(r'^【整理说明】',raw,re.M)
        if not ans:
            ref=re.search(r'同\s*(P-\d+)\s*第\s*(\d+)\s*题',raw)
            if ref: self.refs.append((qid,ref[1]+'-'+ref[2],chapter,meta,file))
            else:
                self.issues.append(f'{file} · {qid} {title}：未分离题干和解答')
                k='reading-'+qid
                self.parents[k]='reading'
                self.notes.setdefault('reading',dict(title='题册原文 · 待整理',chapter='题册原文',text='以下条目保留原文，尚未拆成独立练习。'))
                self.notes[k]=dict(title=title,chapter='题册原文',text=self.material(raw))
            return
        stem=raw[:ans.start()].strip() or title
        solution=raw[ans.start():].strip()
        keys=list(dict.fromkeys(k.upper() for k in ID.findall(meta+' '+raw+' '+chapter) if k.upper() in self.notes))
        if not keys:
            keys=[k for k,n in self.notes.items() if n['title']==chapter][:1]
        ch=self.notes[keys[0]]['chapter'] if keys else chapter
        if file=='章节测验.md':
            ch=chapter
        q=dict(id=qid,title=title,source=file,chapter=ch,knowledge=keys[0] if keys else '',keys=keys,
               type='short_answer',kind='自评',stem=self.material((meta+'\n\n' if meta else '')+stem),
               analysis=self.material(solution),options=[],answer='')
        opts=re.split(r'(?<![A-Za-z])([A-H])[.．]\s*',q['stem'])
        answer=re.match(r'(?:\*|【|】|[:：。]|\s|解答|答案|参考|解|答|选|应选|正确选项为|（[^）]+）)*([A-H](?:[、,，]?[A-H])*)(?=[。；\s*]|$)',solution)
        letters=opts[1::2]
        if (answer and len(letters)>=2 and letters==list('ABCDEFGH'[:len(letters)])
                and not re.search('更正|原答有误|答案有误|答案冲突',solution)):
            key=''.join(re.findall('[A-H]',answer[1]))
            if set(key)<=set(letters):
                q.update(type='single_choice' if len(key)==1 else 'multi_choice',kind='选择',
                         stem=opts[0],options=[o.strip() for o in opts[2::2]],answer=key)
        self.questions[qid]=q
    def book(self,path):
        self.files.append(path.name)
        text=path.read_text('utf-8-sig')
        if path.stem=='期末填空与单选':
            for _,ch,body in heading_parts(text):
                for m,raw in blocks(body,re.compile(r'^\*\*(\d+)　(填空|单选)\*\*',re.M)):
                    self.add('exam-'+m[1],ch+' · '+m[2],raw,ch,'',path.name)
            return
        chapter='课程练习'
        context=''
        chunks=re.split(r'(?=^#{2,3} )',text,flags=re.M)
        paired={}
        if self.folder.name=='机械设计基础':
            answers=re.search(r'^## 解答与自测\n([\s\S]*?)(?=^## )',text,re.M)
            if answers:
                paired={m[1]:body for m,body in blocks(answers[1],re.compile(r'^### (\d+)．.*$',re.M))}
        for chunk in chunks:
            head,_,raw=chunk.partition('\n')
            title=ANCHOR.sub('',head).lstrip('# ').strip()
            gid=ID.match(title)
            if head.startswith('## ') and not (gid and gid[0][0].upper() in 'PC'):
                chapter=title; context=raw.strip().split('\n\n')[0]; continue
            if not head.startswith(('## ','### ')): continue
            raw=ANCHOR.sub('',raw).strip()
            if not raw and not gid:
                continue
            if raw.startswith('<!-- 题册资料说明 -->'):
                key = 'reading-' + (gid[0].upper() if gid else 'q-'+slug(path.stem+'/'+chapter+'/'+title))
                self.parents[key] = None
                self.notes[key] = dict(title=title, chapter=chapter,
                                       text=self.material(raw.removeprefix('<!-- 题册资料说明 -->').strip()))
                continue
            stable = re.match(r'<!-- 原题号：([a-zA-Z0-9-]+) -->\s*', raw)
            if stable:
                self.add(stable[1],title,raw[stable.end():],chapter,'',path.name)
                continue
            if chapter=='解答与自测' and paired: continue
            number=re.match(r'(\d+)．',title)
            if chapter.startswith('试题（自编') and number and number[1] in paired:
                raw+='\n\n**参考答案：** '+paired[number[1]]
            qid=gid[0].upper() if gid else 'q-'+slug(path.stem+'/'+chapter+'/'+title)
            if self.folder.name=='大学物理' and qid in {f'C-{i}' for i in range(21101,21109)}:
                if int(qid[2:]) % 2:
                    from 物理试卷 import add_paper
                    add_paper(self,title,qid,chapter)
                continue
            # 原卷第 1—34 题连续编号，答案内的步骤会重新从 1 编号。
            exam_ranges={'K-3430':(1,10),'K-3431':(11,20),'K-3432':(21,26),'K-3433':(27,34)}
            if self.folder.name=='机械设计基础' and qid in exam_ranges:
                first,last=exam_ranges[qid]
                numbers='|'.join(map(str,range(first,last+1)))
                items=list(blocks(raw,re.compile(r'^('+numbers+r')[.．] ',re.M)))
                if [int(m[1]) for m,_ in items]!=list(range(first,last+1)):
                    raise ValueError(f'{title} 原卷题号不连续')
                for m,body in items:
                    body=re.sub(r'(?=【(?:原)?参考答案】)', '\n',body,count=1)
                    body=re.sub(r'^(!\[第(?:27题机构演化|28题参考答案|29题参考答案))',r'**参考答案：**\n\n\1',body,flags=re.M)
                    self.add(qid+'-'+m[1],title+' · 第'+m[1]+'题',body,chapter,qid,path.name)
                continue
            subs=list(SUB.finditer(raw))
            # Numbered solution steps are not independent questions.
            explicit=[m for m in subs if m[1]]
            if explicit or (len(subs)>1 and ANSWER.search(raw[subs[0].end():subs[1].start()])):
                parts=[m for m in subs if m[1] or re.match(r'同 P-',raw[m.end():])] if explicit else subs
                meta=raw[:parts[0].start()].strip()
                for i,m in enumerate(parts):
                    body=raw[m.start():parts[i+1].start() if i+1<len(parts) else None]
                    self.add(qid+'-'+(m[1] or m[2]),title,body,chapter,meta,path.name)
            else:
                self.add(qid,title,raw,chapter,context if '本节对应讲义' in context else '',path.name)
    def finish(self):
        for qid,target,ch,meta,file in self.refs:
            if target not in self.questions:
                self.issues.append(f'{file} · {qid}：引用 {target} 待核对');continue
            q=self.questions[target]
            keys=[k for k in ID.findall(ch+' '+meta) if k in self.notes] or q['keys']
            self.duplicates.append(f'{file} · {qid} → {target}')
            self.questions[qid]=dict(q,id=qid,chapter=self.notes[keys[0]]['chapter'] if keys else ch,
                knowledge=keys[0] if keys else '',keys=keys,source=f'{file} · 引用 {target}')
        for asset,src in self.links.items(): shutil.copyfile(src,self.data/'assets'/asset)

    def embedded(self,text):
        for key,note in list(self.notes.items()):
            body=note['text']
            for i,m in enumerate(re.finditer(r'^\*\*自检[^\n]*?\*\*(.+?)\*\*答案提示[：:]\*\*(.+)$',body,re.M),1):
                self.add(key+'-check-'+str(i),note['title'],m[1]+'\n**答案：** '+m[2],note['chapter'],key,'讲义.md')
            if '保留来源答案' in note['title']:
                for m in re.finditer(r'^\|\s*(\d+)\s*\|([^|]+)\|([^|]+)\|([^|]*)\|',body,re.M):
                    self.add(key+'-'+m[1],note['title'],m[2]+'\n**来源答案：** '+m[3]+m[4],note['chapter'],key,'讲义.md')
        # Join page continuations inside each source, then align the choices to its numbered answer key.
        for m,body in blocks(text,re.compile(r'^### (S\d+)｜.*$',re.M)):
            cleaned=re.sub(r'^#### .*?$|^来源：S\d+，PDF 第.*?$|^核对提示：.*?$', '',ANCHOR.sub('',body),flags=re.M)
            offset=0
            for i,ans in enumerate(re.finditer(r'参考答案[：:\s]*\n?((?:\s*\d+\s*[.．、]\s*[A-H]+[；;，,。\s]*)+)',cleaned),1):
                keys=dict(re.findall(r'(\d+)\s*[.．、]\s*([A-H]+)',ans[1]))
                prompts=list(blocks(cleaned[offset:ans.start()],re.compile(r'^\s*(\d+)\s*[.．、]\s*',re.M)))
                offset=ans.end()
                for number,stem in prompts[-len(keys):]:
                    if number[1] not in keys or not re.search(r'^\s*A[\.．、\s]',stem,re.M):continue
                    stem=re.sub(r'^\s*([A-H])[\.．、\s]+',r'\1. ',stem,flags=re.M)
                    self.add(f'{m[1]}-{i}-{number[1]}',m[1]+' 选择题',stem+'\n**答案：** '+keys[number[1]],m[1],'', '讲义.md')

def generate(data, probability):
    from 考点分布 import final_map, final_metadata
    data.mkdir(parents=True,exist_ok=True)
    (data/'assets').mkdir(exist_ok=True)
    catalog=[];audit=[]
    for path in sorted((ROOT/'资料').glob('*/*/讲义.md')):
        folder=path.parent
        if folder.parent.name=='待整理': continue
        text=path.read_text('utf-8-sig')
        # Existing source identifiers survive renames. Persist an explicit ID for a new course without numbered topics.
        explicit=folder/'网站编号.txt'
        first=re.search(r'^### (?:<a [^>]+></a>)?([KC]-\d+)',text,re.M)
        cid=explicit.read_text('utf8').strip() if explicit.exists() else ('course-'+(first[1].lower() if first else slug(folder.name)))
        if folder.name=='概率论与数理统计' or first and first[1]=='K-44000': cid='probability'
        if any(c['id']==cid for c in catalog) or not re.fullmatch('[a-z0-9-]+',cid): raise ValueError(f'{folder.name} 课程编号冲突：{cid}')
        c=Course(folder,cid,data)
        c.lecture(text)
        books=[p for p in sorted(folder.glob('*.md')) if re.search('题目与解答|填空与单选',p.stem)]
        source = folder / '题目与解答.md'
        book = read_book(source) if source.is_file() else None
        if book:
            plan, groups = import_book(c, book)
        elif cid=='probability':
            bank=probability(folder)
            c.notes.update(bank['notes'])
            c.questions={q['id']:dict(q,keys=[q['knowledge']]) for q in bank['questions']}
            c.files=[p.name for p in books]
            c.duplicates.extend(q['id']+' · '+q['source'] for q in c.questions.values() if '参见' in q['source'])
        else:
            for p in books:c.book(p)
            if not books:
                c.embedded(text)
            quizzes=folder/'章节测验.md'
            if quizzes.is_file():
                c.book(quizzes)
        c.finish()
        from 题册核对 import add_supplements, pdf_index, lecture_index
        if book:
            check_plan(plan, c.questions, c.notes)
            lecture_pages = lecture_index(folder, c.notes)
            coverage = [g for g in groups if any(c.questions[q]['origin']=='supplement' for q in g['questions'])]
        else:
            for q in c.questions.values():
                q['origin']='original'
        pdf=pdf_index(folder,c.questions,exact=bool(book))
        if not book:
            coverage=add_supplements(c)
        if not book and folder.parent.name != '生物学':
            # Render a shared exercise once, retaining every topic and historical ID.
            unique = {}
            for q in sorted(c.questions.values(), key=lambda item: bool(re.search(r'参见 P-|引用 [PC]-', item['source']))):
                signature = (q['stem'].strip(), q['analysis'].strip(), q['type'],
                             tuple(q.get('options', [])), q.get('answer', ''))
                first = unique.setdefault(signature, q)
                if first is q:
                    continue
                first.setdefault('aliases', []).append(q['id'])
                first['keys'] = list(dict.fromkeys(first['keys'] + q['keys']))
                del c.questions[q['id']]
        if pdf:
            # Supplements printed in a course booklet have their stable ID in the bookmark.
            aliases = {alias: q['id'] for q in c.questions.values() for alias in q.get('aliases', [])}
            mapped = set()
            for row in pdf['pages']:
                for heading in row['headings']:
                    ids = [aliases.get(id, id) for id in heading['questions']]
                    first = heading['title'].split('｜', 1)[0]
                    if first in c.questions and first.startswith('S-'):
                        ids.append(first)
                        c.questions[first]['pdfPage'] = row['page']
                    heading['questions'] = list(dict.fromkeys(ids))
                    mapped.update(heading['questions'])
            pdf['mappedWebQuestions'] = len(mapped)
            pdf['unmatchedWebQuestions'] = sorted({aliases.get(id, id) for id in pdf['unmatchedWebQuestions']} - mapped)
        questions=list(c.questions.values())
        counts=Counter()
        for q in questions:
            if not q['keys']:
                key='book-'+slug(q['chapter'])
                c.notes.setdefault(key, dict(title='题册 · '+q['chapter'],chapter=q['chapter'],text=''))
                q.update(keys=[key],knowledge=key)
            ancestors=set()
            for key in q['keys']:
                while key and key not in ancestors:
                    ancestors.add(key)
                    key=c.parents.get(key)
            counts.update(ancestors)
        outline=[dict(id=k,title=n['title'],chapter=n['chapter'],parent=c.parents.get(k),count=counts[k]) for k,n in c.notes.items()]
        save(data/(cid+'-outline.json'),outline)
        save(data/(cid+'-notes.json'),c.notes)
        payload = dict(title=folder.name,questions=questions)
        if book:
            payload['studyPlan'] = plan
            if getattr(c, 'passages', None):
                payload['passages'] = c.passages
            history, old_courses = history_links(folder, c.questions, c.notes)
            if history:
                payload['historicalRefs'] = history
        save(data/(cid+'.json'),payload)
        catalog.append(dict(id=cid,title=folder.name,discipline=folder.parent.name,file=cid+'.json',count=len(questions),
                            partial=bool(c.issues) or folder.name=='大学物理' or folder.name=='机械设计基础' or folder.name=='软件工程'))
        heatmap = final_map(folder, c.notes, questions)
        if heatmap:
            save(data / (cid + '-final.json'), heatmap)
            catalog[-1].update(final_metadata(folder))
        audit.append(dict(course=folder.name,files=c.files,pdf=pdf, supplementGroups=coverage,identified=len(questions)+len(c.issues),
                          published=len(questions),pending=c.issues,references=c.duplicates))
        if book:
            audit[-1]['examGroups'] = groups
            audit[-1]['lecturePages'] = lecture_pages
            audit[-1]['historicalRefs'] = len(history)
            if old_courses:
                catalog[-1]['previousIds'] = old_courses
    save(data/'catalog.json',catalog)
    save(data/'audit.json',audit)
    print(f'{len(catalog)} 门课程，{sum(c["count"] for c in catalog)} 道练习')
