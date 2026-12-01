# -*- coding: utf-8 -*-
"""从全部已整理 讲义.md 抽取知识点与概念名（仅名，不含讲解），生成 知识点汇编.md。"""
import os, re

REPO='F:/大学/期末速通/all-nuaa-course-resourses'
ROOT=REPO+'/资料'
OUT=os.path.join(REPO,'知识点汇编.md')
SKIP=('历史','原始资料','附件','临时核对','待整理')

# 非知识点的元章节/标题
META = re.compile(
    r'(复盘|回顾|小结|本章来源|章末来源|来源对照|核对手记|核对|来源与附件|来源$|'
    r'范围与核对|范围与|适用范围说明|范围说明|范围$|考试地图|课程要求|教学大纲|学习目标|'
    r'知识地图|全书路线|全书知识|一页速览|课程与考试|阅读说明|阅读|导读|使用与来源|使用|'
    r'练习|综合练习|综合训练|配套|历年试题|真题|原题|精选|详编|补充阅读|'
    r'重点与易错点|重点与常见错误|重点与易错|重点$|易错|常见错误|易错点|'
    r'核对说明|适用条件说明|历史|问题与结果|待办|待处理|未解|'
    r'课程名称|资料整理|整理说明|术语表|符号表|索引|附录|致谢|参考书|参考文献|'
    r'自检|自测|检验|检查|验收|作业|习题|题型|解题|答案|解答|讲评|点评|批注|'
    r'本章|第[一二三四五六七八九十\d]+章之|之[一二三四五六七八九十\d]+|'
    r'^[一二三四五六七八九十\d]+[、.]\s*$|三句话|带走|串联|'
    r'整理记录|整理说明|整理判断|原文|原答|边界说明|说明$|备注|注$|'
    r'补充解题|补充|核对事项|待核对|审校|原件)', re.I)

PROBLEM_TYPE = re.compile(
    r'(名词解释|简答|论述|写作|填空|选择题|判断题|解答题|证明题|计算题|每题|'
    r'\d+\s*分|题型|自编练习|原题与|真题|试题|复习题|练习题|原答案|参考答案|考试图片|历年)', re.I)

SOURCE_UNIT = re.compile(r'(^S\d+|段落\d|〔C-\d|\[C-\d|源段|原文单元)', re.I)

ID_STRIP = re.compile(r'[〔\[]?\s*[KCkcP]-\d+\s*[〕\]]?\s*[｜|]?\s*')

def clean_title(s):
    s = s.strip()
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('**','').replace('*','').replace('`','').replace('{=latex}','')
    s = s.strip().rstrip('：:。.;；，,、')
    s = re.sub(r'\s+', ' ', s)
    return s.strip()

def kp_name(s):
    s = clean_title(s)
    # 去掉 K-xxxx｜ / 〔K-xxxx〕 / [K-xxxx] 等编号，保留纯概念名
    s = ID_STRIP.sub('', s).strip().strip('｜|').strip()
    s = s.strip().rstrip('：:。.;；，,、')
    return re.sub(r'\s+',' ',s).strip()

def is_k(s):
    return re.search(r'\bK-\d+\b', s, re.I) is not None

def extract(p):
    text = open(p, encoding='utf8', errors='replace').read()
    lines = text.split('\n')
    out_chapters = []
    cur_chapter = None
    cur_names = []
    in_fence = False

    def flush():
        nonlocal cur_chapter, cur_names
        if cur_chapter is not None:
            out_chapters.append((cur_chapter, cur_names))
        cur_names = []

    for raw in lines:
        line = raw.rstrip('\r')
        stripped = line.strip()
        if re.match(r'^(```|~~~)', stripped):
            in_fence = not in_fence; continue
        if in_fence: continue
        if re.match(r'^#\s+', line): continue  # 课程名
        m2 = re.match(r'^##\s+(.*)$', line)
        if m2:
            flush(); title = clean_title(m2.group(1))
            cur_chapter = None if META.search(title) else (title or None); continue
        m34 = re.match(r'^#{3,4}\s+(.*)$', line)
        if m34:
            raw_title = m34.group(1); title = clean_title(raw_title)
            if not title: continue
            kid = is_k(raw_title)
            # 排除 C-/P- 单元、题型、源段
            if not kid:
                if re.search(r'\b[CP]-\d+\b', raw_title, re.I): continue
                if re.match(r'^P-\d+', title, re.I): continue
                if SOURCE_UNIT.search(title): continue
                if PROBLEM_TYPE.search(title): continue
                if META.search(title): continue
            else:
                if SOURCE_UNIT.search(title): continue
            name = kp_name(raw_title)
            if not name: continue
            if PROBLEM_TYPE.search(name): continue
            if name in ('名词解释','简答题','论述题','写作题','填空题','选择题','判断题','解答题','证明题','计算题'): continue
            if cur_chapter is not None:
                cur_names.append(name)
            continue
    flush()
    return [(ch, names) for ch, names in out_chapters if ch]

def main():
    tree = {}
    for dp, dn, fn in os.walk(ROOT):
        if any(s in dp.split(os.sep) for s in SKIP): continue
        if '讲义.md' not in fn: continue
        p = os.path.join(dp, '讲义.md')
        rel = os.path.relpath(dp, ROOT).split(os.sep)
        disc = rel[0]; subj = '/'.join(rel[1:]) if len(rel) > 1 else '(未分)'
        tree.setdefault(disc, {})[subj] = extract(p)

    lines = ['# 全库知识点与概念汇编', '',
             '仅列知识点与概念名称，不含讲解、公式推导、例题或解答；按学科→科目→章节分组。K- 编号来自原讲义知识点；不改写任何内容。', '']
    n_subj = 0; n_kp = 0
    for disc in sorted(tree):
        lines.append(f'## {disc}'); lines.append('')
        for subj in sorted(tree[disc]):
            n_subj += 1
            lines.append(f'### {subj}'); lines.append('')
            chapters = tree[disc][subj]
            any_names = False
            for ch, names in chapters:
                seen = []; sset = set()
                for nm in names:
                    key = nm.lower()
                    if key in sset: continue
                    sset.add(key); seen.append(nm)
                if not seen: continue
                any_names = True
                lines.append(f'**{ch}**'); lines.append('')
                for nm in seen:
                    lines.append(f'- {nm}'); n_kp += 1
                lines.append('')
            if not any_names:
                lines.append('- （本科目讲义以章节讲解呈现，未使用独立知识点小节；详见原讲义）'); lines.append('')
    text = '\n'.join(lines).strip() + '\n'
    open(OUT, 'w', encoding='utf8', newline='').write(text)
    print('wrote', OUT, 'subjects', n_subj, 'knowledge-names', n_kp, 'bytes', len(text.encode('utf8')))

if __name__ == '__main__':
    main()
