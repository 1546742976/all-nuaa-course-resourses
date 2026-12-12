"""核对正式题册的 PDF 页与网站题号，导入独立维护的补充题册。"""
import json
import re
from collections import defaultdict
import pymupdf

BOOK_ID = re.compile(r"^([PC]-\d+)(?!\d)", re.I)
GROUP = re.compile(r"^## ([^｜\n]+)｜([^\n]+)$", re.M)
ITEM = re.compile(r"^### (S-[^\s]+)$", re.M)


def sections(text, pattern):
    matches = list(pattern.finditer(text))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield match, text[match.end():end].strip()


def add_supplements(course):
    path = course.folder / "补充题册.md"
    if not path.exists():
        return []
    course.files.append(path.name)
    text = path.read_text("utf-8-sig")
    legacy = ""
    if course.folder.name in {"机械设计基础", "计算机网络"}:
        marker = re.search(r"^## 现有网页练习[ \t]*$", text, re.M)
        if marker:
            legacy, text = text[marker.end():], text[:marker.start()]
            if re.search(r"^## ", legacy, re.M):
                raise ValueError(f"{path}：现有网页练习须放在补充题组之后")
    groups, seen = [], set()
    for head, body in sections(text, GROUP):
        key, kind = head.groups()
        if key not in course.notes or (key, kind) in seen:
            raise ValueError(f"{path}：考点不存在或题组重复 {key} {kind}")
        seen.add((key, kind))
        ids = []
        for item, content in sections(body, ITEM):
            qid = item[1]
            stem, marker, answer = content.partition("**参考答案：**")
            if qid in course.questions or not marker or not stem.strip() or not answer.strip():
                raise ValueError(f"{path}：题号、题干或答案有误 {qid}")
            note = course.notes[key]
            course.questions[qid] = dict(id=qid, title=note["title"], chapter=note["chapter"],
                origin="supplement", kind=kind, knowledge=key, keys=[key],
                source=f"自编补充 · 讲义 {key}", type="short_answer", options=[], answer="",
                stem=course.material(stem.strip()), analysis=course.material(answer.strip()))
            if kind == "选择":
                parts = re.split(r"([A-D])\.\s*", stem.strip())
                labels = parts[1::2]
                correct = re.match(r"([A-D]+)[。．、，.]", answer.strip())
                if len(labels) < 2 or labels != list("ABCD"[:len(labels)]) or not correct or not set(correct[1]) <= set(labels):
                    raise ValueError(f"{path}：选择题选项或答案有误 {qid}")
                course.questions[qid].update(
                    type="single_choice" if len(correct[1]) == 1 else "multi_choice",
                    stem=course.material(parts[0].strip()),
                    options=[course.material(part.strip().rstrip("；")) for part in parts[2::2]],
                    answer=correct[1])
            ids.append(qid)
        if len(ids) not in (2,3):
            raise ValueError(f"{path}：{key} {kind} 应新增 2–3 题，实际 {len(ids)}")
        groups.append(dict(topic=key, kind=kind, questions=ids))
    if not groups or sum(len(g["questions"]) for g in groups) != len(re.findall("^### ",text,re.M)):
        raise ValueError(f"{path}：存在未识别的题目")
    if legacy:
        legacy_items = list(sections(legacy, re.compile(r"^### 沿用 ([A-Za-z0-9-]+)$", re.M)))
        if not legacy_items or len(legacy_items) != len(re.findall(r"^### ", legacy, re.M)):
            raise ValueError(f"{path}：存在未识别的沿用题")
        for head, body in legacy_items:
            qid = head[1]
            first, marker, remainder = body.partition("<!-- 沿用题干 -->")
            stem, answer_marker, analysis = remainder.partition("<!-- 沿用解析 -->")
            meta_line = re.search(r"^元数据：(.*)$", first, re.M)
            if qid in course.questions or not marker or not answer_marker or not meta_line:
                raise ValueError(f"{path}：沿用题号或内容有误 {qid}")
            meta = json.loads(meta_line[1])
            key = meta["knowledge"]
            if key not in course.notes or not stem.strip() or not analysis.strip():
                raise ValueError(f"{path}：沿用题缺少知识点、题干或答案 {qid}")
            note = course.notes[key]
            course.questions[qid] = dict(id=qid, title=meta["title"], chapter=note["chapter"],
                origin="original", kind=meta["kind"], knowledge=key, keys=[key],
                source=f"{path.name} · 沿用网页题（{meta['old_source']}）", type=meta["type"],
                options=[course.material(x) for x in meta["options"]], answer=meta["answer"],
                stem=course.material(stem.strip()), analysis=course.material(analysis.strip()))
    return groups


def compact(text):
    return re.sub(r"\s+", "", text).casefold()


def pdf_index(folder, questions):
    path = folder / "题目与解答.pdf"
    if not path.exists():
        return None
    by_id, by_title = defaultdict(list), defaultdict(list)
    eligible = {}
    for q in questions.values():
        if q["source"] in ("期末填空与单选.md", "讲义.md"):
            continue
        eligible[q["id"]] = q
        gid = BOOK_ID.match(q["id"])
        if gid:
            by_id[gid[1].upper()].append(q)
        if q.get("solutionGroup"):
            by_id[q["solutionGroup"]].append(q)
        # 补充题的 title 通常是讲义考点名，不是该题在 PDF 的书签。
        # 不能因此把题目错误地映射到同名考点页；精确题号或 P 题组仍可匹配。
        if not (q["source"].startswith("自编补充 · 讲义 ") or
                q["source"].startswith("补充题册.md · 沿用网页题")):
            by_title[compact(q["title"])].append(q)
    with pymupdf.open(path) as doc:
        rows = [dict(page=i+1, headings=[], idsInText=sorted(set(re.findall(r"\b[PC]-\d+", page.get_text()))))
                for i, page in enumerate(doc)]
        mapped, recognized, specific = set(), set(), set()
        parent = None
        for level, title, page in doc.get_toc():
            if not 1 <= page <= len(rows):
                continue
            if parent and level <= parent[0]:
                parent = None
            gid = BOOK_ID.match(title.strip())
            sub = re.match(r"^第\s*(\d+)\s*题(?:\b|[｜：:（(\s]|$)", title.strip())
            qid = f"{parent[1]}-{sub[1]}" if parent and sub and level == parent[0] + 1 else None
            child = eligible.get(qid) if qid else None
            if child is not None and child not in parent[2]:
                child = None
            if child is not None:
                matches = [child]
                # 子题与题组跨页时，把 audit 的题号从题组标题移到该子题标题。
                if page != parent[4]:
                    parent[3]["questions"] = [x for x in parent[3]["questions"] if x != qid]
                    item = dict(title=title, level=level, questions=[qid])
                else:
                    item = dict(title=title, level=level, questions=[])
                child["pdfPage"] = page
                specific.add(qid)
                mapped.add(qid)
            else:
                exact = eligible.get(title.strip())
                matches = [exact] if exact else (by_id.get(gid[1].upper(), []) if gid else by_title.get(compact(title), []))
                item = dict(title=title, level=level, questions=[q["id"] for q in matches])
                for q in matches:
                    if exact:
                        q["pdfPage"] = page
                        specific.add(q["id"])
                    else:
                        q.setdefault("pdfPage", page)
                    mapped.add(q["id"])
                if gid:
                    if matches:
                        recognized.add(id(item))
                    parent = (level, gid[1].upper(), matches, item, page)
            rows[page-1]["headings"].append(item)
        # 只修正有精确题号或子题书签的误匹配；保留独立的试题／解答书签。
        for row in rows:
            for heading in row["headings"]:
                group = BOOK_ID.match(heading["title"].strip())
                heading["questions"] = [qid for qid in heading["questions"]
                    if qid not in specific or eligible[qid].get("pdfPage") == row["page"]
                    or (group and eligible[qid].get("solutionGroup") == group[1].upper())]
        return dict(pages=rows,mappedWebQuestions=len(mapped),
                    unmatchedWebQuestions=sorted(set(eligible)-mapped),
                    unmatchedNumberedHeadings=[dict(page=r["page"],title=h["title"]) for r in rows
                        for h in r["headings"] if BOOK_ID.match(h["title"]) and not h["questions"] and id(h) not in recognized])


def bind_supplement_pdf(folder, questions, pdf):
    """补充题加入后仅按精确题号书签关联 PDF；未出现书签的题不猜页码。"""
    if pdf is None:
        return 0
    supplements = {qid: q for qid, q in questions.items()
        if q["source"].startswith("自编补充 · 讲义 ")
        or q["source"].startswith("补充题册.md · 沿用网页题")}
    matches = defaultdict(list)
    for row in pdf["pages"]:
        for heading in row["headings"]:
            qid = heading["title"].strip()
            if qid in supplements:
                matches[qid].append((row["page"], heading))
    existing = {qid for row in pdf["pages"] for h in row["headings"] for qid in h["questions"]}
    added = set()
    for qid, positions in matches.items():
        if len({page for page, _ in positions}) != 1:
            continue  # 同题号书签出现在不同页，不能猜测哪一页。
        page, heading = positions[0]
        supplements[qid]["pdfPage"] = page
        if qid not in heading["questions"]:
            heading["questions"].append(qid)
        if qid not in existing:
            added.add(qid)
    pdf["mappedWebQuestions"] += len(added)
    pdf["unmatchedWebQuestions"] = [qid for qid in pdf["unmatchedWebQuestions"] if qid not in added]
    return len(added)
