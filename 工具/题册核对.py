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


def lecture_index(folder, notes):
    """页码取自正式讲义书签，确保纸质路线与网页使用同一编号。"""
    path = folder / "讲义.pdf"
    expected = {k for k in notes if re.fullmatch(r"[KC]-\d+", k)}
    found = {}
    with pymupdf.open(path) as doc:
        for _, title, page in doc.get_toc():
            match = re.match(r"([KC]-\d+)｜", title)
            if not match:
                continue
            key = match[1]
            if key in found or key not in expected or not 1 <= page <= len(doc):
                raise ValueError(f"{path} 知识点书签和讲义不符 {title} 第 {page} 页")
            notes[key]["pdfPage"] = found[key] = page
    if expected != found.keys():
        raise ValueError(f"{path} 缺少讲义书签 {expected - found.keys()}")
    return found


def pdf_index(folder, questions, exact=False):
    path = folder / "题目与解答.pdf"
    if not path.exists():
        return None
    by_id, by_title = defaultdict(list), defaultdict(list)
    for q in questions.values():
        if q["source"] in ("期末填空与单选.md","讲义.md"):
            continue
        gid = BOOK_ID.match(q["id"])
        if gid:
            by_id[gid[1].upper()].append(q)
        if q.get("solutionGroup"):
            by_id[q["solutionGroup"]].append(q)
        by_title[compact(q["title"])].append(q)
    main_source = folder / "题目与解答.md"
    notes = set()
    if main_source.exists():
        notes.update(re.findall(r"^#{2,4} ([^\n]+)\s*\n<!-- 题册资料说明 -->",
                                main_source.read_text(encoding="utf-8-sig"), re.M))
    supplement = folder / "补充题册.md"
    if supplement.exists():
        notes.update(re.findall(r"^## ([^\n]+)$", supplement.read_text(encoding="utf-8-sig"), re.M))
    with pymupdf.open(path) as doc:
        rows = [dict(page=i+1, headings=[], idsInText=sorted(set(re.findall(r"\b[PC]-\d+",p.get_text()))))
                for i,p in enumerate(doc)]
        mapped=set()
        for level,title,page in doc.get_toc():
            if not 1 <= page <= len(rows):
                continue
            gid=BOOK_ID.match(title.strip())
            if exact:
                qid = title.split("｜", 1)[0].strip()
                matches = [questions[qid]] if qid in questions and level >= 4 else []
            else:
                matches=by_id.get(gid[1].upper(),[]) if gid else by_title.get(compact(title),[])
            item=dict(title=title,level=level,questions=[q["id"] for q in matches])
            rows[page-1]["headings"].append(item)
            for q in matches:
                q.setdefault("pdfPage",page)
                mapped.add(q["id"])
        return dict(pages=rows,mappedWebQuestions=len(mapped),
                    unmatchedWebQuestions=sorted({q["id"] for group in by_title.values() for q in group}-mapped),
                    unmatchedNumberedHeadings=[dict(page=r["page"],title=h["title"]) for r in rows
                        for h in r["headings"] if (h["level"] >= 4 if exact else BOOK_ID.match(h["title"])) and h["title"] not in notes and not h["questions"]])
