"""题册的知识点、考法、补题引用和学习路线供印刷与网站共用。"""
import re
from collections import defaultdict

MARKER = "<!-- 考前题册 -->"
TOPIC = re.compile(r"^### ([KC]-\d+)｜(.+)$", re.M)
ITEM = re.compile(r"^#### ([\w-]+)｜(带做|独立练习|综合提分)(?: · (.*))?$", re.M)
SUPPLEMENT = re.compile(r"^\[补题 · ([\w-]+)\]\(补充题册\.md#([\w-]+)\)$", re.M)
DETAILS = re.compile(r"^\*\*考点\*\* (.+?) · \*\*题源\*\* (.+)$", re.M)
DAYS = ("第一天", "第二天")
PHASES = ("基础", "带做与练习", "变式与综合", "限时自测", "错题复盘")


def history_links(folder, questions, notes):
    """读取整理记录中可查的旧号。相关题只作导航，不能继承另一题的分数。"""
    record = folder / "整理记录.md"
    if not record.exists():
        return {}, []
    text = record.read_text(encoding="utf-8-sig")
    section = text.partition("<!-- 旧题入口 -->")[2]
    if not section:
        return {}, []
    section, end, _ = section.partition("<!-- 旧题入口结束 -->")
    if not end:
        raise ValueError(f"{record} 旧题入口表不完整")
    courses = re.findall(r"^旧课程号 \x60([a-z0-9-]+)\x60", section, re.M)
    assigned = set(questions) | set(notes)
    assigned.update(a for q in questions.values() for a in q.get("aliases", []))
    assigned.update(a for n in notes.values() for a in n.get("aliases", []))
    result = {}
    for line in section.splitlines():
        if not line.startswith("| ["):
            continue
        match = re.fullmatch(r"\| \[([\w-]+)\]\((讲义|题目与解答|补充题册)\.md#([\w-]+)\) \| (.+?) \|", line)
        if not match:
            raise ValueError(f"{record} 无效的旧题入口 {line[:60]}")
        target, book, anchor, ids = match.groups()
        if target.lower() != anchor or target not in (notes if book == "讲义" else questions):
            raise ValueError(f"{record} 找不到对应题目或知识点 {target}")
        for qid in ids.split("、"):
            if not re.fullmatch(r"[\w-]+", qid) or qid in result or qid in assigned:
                raise ValueError(f"{record} 旧题号冲突或无效 {qid}")
            result[qid] = target
    return result, courses


def sections(text, pattern):
    matches = list(pattern.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        yield match, text[match.end():end].strip()


def read_book(path):
    """补充题只在对应考法下展开一次，旧版源稿继续走原解析器。"""
    text = path.read_text(encoding="utf-8-sig")
    if MARKER not in text:
        return None
    supplement = path.with_name("补充题册.md")
    extra = {}
    if supplement.exists():
        raw = supplement.read_text(encoding="utf-8-sig")
        if MARKER not in raw:
            raise ValueError(f"{supplement} 与主册格式不一致")
        for _, group in sections(raw, TOPIC):
            for item, body in sections(group, ITEM):
                if item[1] in extra:
                    raise ValueError(f"{supplement} 补题重号 {item[1]}")
                extra[item[1]] = item[0] + "\n\n" + body

    def expand(match):
        qid, anchor = match.groups()
        if qid.lower() != anchor.lower() or qid not in extra:
            raise ValueError(f"{path} 补题缺失或重复引用 {qid}")
        return extra.pop(qid)

    text = SUPPLEMENT.sub(expand, text)
    if extra:
        raise ValueError(f"{path} 没有安排考法的补题 {list(extra)}")
    first = re.search(r"^## (?:导论|第一章)(?: |$)", text, re.M)
    if not first:
        raise ValueError(f"{path} 缺少导论或第一章")
    intro, body = text[:first.start()], text[first.start():]
    steps = []
    for line in intro.splitlines():
        if not line.startswith(("| 第一天 ", "| 第二天 ")):
            continue
        day, phase, minutes, content = (s.strip() for s in line.strip("|").split("|"))
        ids = [] if phase == "错题复盘" else content.split("、")
        steps.append(dict(day=day, phase=phase, minutes=int(minutes), ids=ids))
    if [(s["day"], s["phase"]) for s in steps] != [(d, p) for d in DAYS for p in PHASES]:
        raise ValueError(f"{path} 两天路线缺少训练阶段")
    return steps, body.strip()


def parse_item(course, item, body, key, method, chapter):
    qid, role, title = item.groups()
    meta = DETAILS.search(body)
    if not meta:
        raise ValueError(f"{qid} 缺少考点或题源")
    keys = list(dict.fromkeys(re.findall(r"\[([KC]-\d+)\]\(讲义\.md#[^)]*\)", meta[1])))
    if not keys or keys[0] != key or any(k not in course.notes for k in keys):
        raise ValueError(f"{qid} 考点与讲义不符 {keys}")
    before, marker, analysis = body[meta.end():].strip().partition("\n**解答**\n")
    aliases = re.search(r"^<!-- 原号 (.+?) -->$", body, re.M)
    mode = re.search(r"^<!-- 作答 (\w+)(?: ([A-H]+))? -->$", body, re.M)
    exact = re.search(r"^<!-- 原词 ([A-Za-z]+(?:[ -][A-Za-z]+)*) -->$", body, re.M)
    kind = mode[1] if mode else "short_answer"
    answer = mode[2] if mode and mode[2] else ""
    stem = re.sub(r"^<!-- (?:作答|原号|原词) .+? -->$", "", before, flags=re.M).strip()
    if not marker or not stem or not analysis.strip() or qid in course.questions:
        raise ValueError(f"{course.folder.name} 缺少题干、解答或重号 {qid}")
    options = []
    if kind in ("single_choice", "multi_choice"):
        parts = re.split(r"^([A-H])\. +", stem, flags=re.M)
        labels = "".join(parts[1::2])
        if len(labels) < 2 or labels != "ABCDEFGH"[:len(labels)] or not answer or set(answer) - set(labels):
            raise ValueError(f"{qid} 选择题选项与答案不符")
        options = [course.material(option.strip()) for option in parts[2::2]]
        stem = parts[0].strip()
    label = {"single_choice": "单选", "multi_choice": "多选", "fill_blank": "填空"}.get(kind, "自评")
    q = dict(id=qid, title=title or method, chapter=chapter, keys=keys, knowledge=key,
             method=method, role=role, type=kind, kind=label, source=meta[2],
             origin="supplement" if meta[2].startswith("自编") else "original",
             stem=course.material(stem), analysis=course.material(analysis.strip()),
             options=options, answer=answer)
    if exact:
        if kind != "fill_blank" or exact[1] not in analysis:
            raise ValueError(f"{qid} 原词题的答案与解答不一致")
        q["exactAnswer"] = exact[1]
    if aliases:
        q["aliases"] = aliases[1].split()
    course.questions[qid] = q


def import_book(course, book):
    plan, text = book
    course.files.append("题目与解答.md")
    if (course.folder / "补充题册.md").exists():
        course.files.append("补充题册.md")
    grouped = defaultdict(list)
    for chapter, content in sections(text, re.compile(r"^## (.+)$", re.M)):
        intro = TOPIC.split(content, maxsplit=1)[0].strip()
        shared = re.fullmatch(r"\*\*共用原文 · ([A-Z]\d+)\*\*\s*\n([\s\S]+)", intro)
        if "共用原文 · " in intro:
            if not shared:
                raise ValueError(f"{chapter[1]} 共用原文缺少编号或正文")
            passages = course.__dict__.setdefault("passages", {})
            if shared[1] in passages:
                raise ValueError(f"共用原文编号重复 {shared[1]}")
            passages[shared[1]] = dict(title=chapter[1], text=course.material(shared[2].strip()))
        for topic, group in sections(content, TOPIC):
            key, method = topic.groups()
            if (key, method) in grouped:
                raise ValueError(f"考法重复 {key} {method}")
            for item, body in sections(group, ITEM):
                parse_item(course, item, body, key, method, chapter[1])
                if shared:
                    q = course.questions[item[1]]
                    if not q["stem"].startswith("阅读 " + shared[1] + "。"):
                        raise ValueError(f"{item[1]} 引用的原文与章节不一致")
                    if q.get("exactAnswer") and q["exactAnswer"].lower() not in shared[2].lower():
                        raise ValueError(f"{item[1]} 答案不在原文中")
                    q["passage"] = shared[1]
                grouped[key, method].append(item[1])
    if len(course.questions) != len(re.findall(r"^#### ", text, re.M)):
        raise ValueError(f"{course.folder} 存在未分组题目")
    groups = [dict(topic=k, method=method, questions=ids) for (k, method), ids in grouped.items()]
    return plan, groups


def check_plan(plan, questions, notes):
    used = set()
    for day in DAYS:
        if sum(s["minutes"] for s in plan if s["day"] == day) != 480:
            raise ValueError(f"{day} 的学习时间应合计 480 分钟")
    for step in plan:
        ids = step["ids"]
        if step["minutes"] <= 0 or (not ids and step["phase"] != "错题复盘"):
            raise ValueError(f"时间或学习内容有误 {step}")
        if step["phase"] == "基础":
            if set(ids) - notes.keys():
                raise ValueError(f"学习路线知识点缺失 {step}")
        else:
            if set(ids) - questions.keys() or len(ids) != len(set(ids)) or used.intersection(ids):
                raise ValueError(f"路线中存在重复或失效练习 {step}")
            used.update(ids)
