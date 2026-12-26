"""检查所有课程、题号、导图数量、站内链接及图片，失败时阻止发布。"""
import base64
import binascii
import json
import re
import wave
from collections import Counter
from pathlib import Path
from 雅思阅读专练 import validate as validate_ielts_reading
from 考前题册 import check_plan, DAYS, PHASES, read_book, history_links

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "practice/data"


def load(name):
    return json.loads((DATA / name).read_text("utf8"))


def validate_plan(c, bank, notes, audit):
    cid = c["id"]
    path = ROOT / "资料" / c["discipline"] / c["title"] / "题目与解答.md"
    source = read_book(path) if path.exists() else None
    if not source:
        assert "studyPlan" not in bank, (cid, "题库与题册版本不符")
        return
    questions = {q["id"]: q for q in bank["questions"]}
    history, old_courses = history_links(path.parent, questions, notes)
    assert history == bank.get("historicalRefs", {}) and len(history) == audit.get("historicalRefs", 0), (cid, "旧题号去向")
    assert old_courses == c.get("previousIds", []), (cid, "旧课程号")
    assert "studyPlan" in bank, (cid, "题库缺少学习路线，请从当前源稿重新生成")
    plan = bank["studyPlan"]
    assert plan == source[0], (cid, "网页与题册路线不一致")
    assert [(s["day"], s["phase"]) for s in plan] == [(d, p) for d in DAYS for p in PHASES]
    check_plan(plan, questions, notes)
    groups = audit["examGroups"]
    keys = {k for k in notes if re.fullmatch(r"[KC]-\d+", k)}
    legacy = [alias for key in keys for alias in notes[key].get("aliases", [])]
    assert len(legacy) == len(set(legacy)), (cid, "讲义别名重复")
    assert not set(legacy).intersection(set(notes) | set(questions)), (cid, "讲义别名与现用编号冲突")
    assert keys == {g["topic"] for g in groups} == audit["lecturePages"].keys(), (cid, "考点覆盖")
    for k in keys:
        assert notes[k]["text"].strip() and notes[k]["pdfPage"] == audit["lecturePages"][k] > 0, (cid, k)
        for explanation in re.findall(r"^讲解：(.+)$", notes[k]["text"], re.M):
            content = re.sub(r"\$[^$]*\$", "", explanation)
            assert 2 <= len(re.findall("[。！？]", content)) <= 3 and len(re.findall(r"[\u3400-\u9fff]", content)) <= 60, (cid, k, "短讲解")
    assert not audit["pending"] and not audit["references"], (cid, "待核对题或重复引用")
    assert audit["published"] == audit["identified"] == len(questions), (cid, "整理题量")
    pdf = audit["pdf"]
    assert pdf and pdf["mappedWebQuestions"] == len(questions), (cid, "题册页码")
    assert not pdf["unmatchedNumberedHeadings"] and not pdf["unmatchedWebQuestions"], (cid, "题册书签")
    pages = [(qid, p["page"]) for p in pdf["pages"] for h in p["headings"] for qid in h["questions"]]
    assert pages == [(qid, q["pdfPage"]) for qid, q in questions.items()], (cid, "题序或页码与 PDF 不同")
    assert [qid for g in groups for qid in g["questions"]] == list(questions), (cid, "考法与题序")
    for g in groups:
        assert 2 <= len(g["questions"]) <= 3 and g["method"].strip(), (cid, g)
        for idx, qid in enumerate(g["questions"]):
            q = questions[qid]
            assert q["method"] == g["method"] and q["knowledge"] == g["topic"] == q["keys"][0], (cid, qid)
            assert set(q["keys"]) <= keys and q["source"].strip(), (cid, qid, "考点或题源")
            assert q["role"] == ("带做", "独立练习", "综合提分")[idx], (cid, qid, "题目次序")


def validate_listening(questions):
    audio = DATA.parent / "audio" / "english-iv"
    clips = {q["id"] for q in questions if q["analysis"].startswith("听力原文")}
    assert clips and all(re.fullmatch(r"P-\d+", k) for k in clips), "听力题号错误"
    assert clips == {p.stem for p in audio.glob("*.wav")}, "听力题与录音未一一对应"
    for key in clips:
        with wave.open(str(audio / (key + ".wav")), "rb") as f:
            assert f.getnchannels() == 1 and f.getsampwidth() == 2, (key, "语音格式")
            assert f.getnframes() > 2 * f.getframerate(), (key, "录音过短")
            samples = f.readframes(f.getnframes())
            assert len(samples) == 2 * f.getnframes() and any(samples), (key, "录音不完整")


def validate_ielts(bank):
    """核对本班两套阅读、原词判分和第二天的校内百分制自测。"""
    passages = bank.get("passages", {})
    questions = {q["id"]: q for q in bank["questions"]}
    distribution = {}
    for name, passage in passages.items():
        text = passage["text"]
        labels = re.findall(r"^\*\*([A-Z])\*\*\s+", text, re.M)
        assert labels and labels == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(labels)]), (name, "阅读段落标记")
        distribution[name] = 0
    for qid, q in questions.items():
        name = q.get("passage")
        if not name:
            assert not q.get("exactAnswer") and not re.match(r"阅读 R\d+。", q["stem"]), (qid, "缺共用原文")
            continue
        assert name in passages and q["chapter"] == passages[name]["title"], (qid, "题目与原文不对应")
        assert q["stem"].startswith("阅读 " + name + "。"), (qid, "原文编号")
        distribution[name] += 1
        if q["type"] == "fill_blank":
            answer = q.get("exactAnswer", "")
            assert answer and answer in q["analysis"], (qid, "原词与解析不一致")
            pattern = r"(?<!\w)" + re.escape(answer) + r"(?!\w)"
            assert re.search(pattern, passages[name]["text"], re.I), (qid, "原文中缺完整答案")
            if "ONE WORD ONLY" in q["stem"]:
                assert len(answer.split()) == 1, (qid, "限填一个词")
        else:
            assert q["type"] in ("single_choice", "multi_choice") and q["answer"], (qid, "阅读题无法自动判分")
            assert not q.get("exactAnswer"), (qid, "选项题混用原词")
    expected = {f"R{i}": amount for i, amount in enumerate([13, 13, 14] * 2, 1)}
    assert distribution == expected, ("两套阅读题量", distribution)
    test = next(step for step in bank["studyPlan"] if step["day"] == "第二天" and step["phase"] == "限时自测")
    items = [questions[qid] for qid in test["ids"]]
    assert len(items) == 42, "自测须含 40 道阅读题和两篇写作"
    assert [q.get("passage") for q in items[:40]] == ["R4"] * 13 + ["R5"] * 13 + ["R6"] * 14, "自测阅读顺序"
    for i, q in enumerate(items[:40], 1):
        assert q["title"] == f"自测·阅读 {i:02d}（1.5 分）", (q["id"], "阅读题序或单题分值")
    for q, title, mark, size in zip(items[40:], ["小作文", "大作文"], [15, 25], [150, 250]):
        assert q["title"] == f"自测·{title}（{mark} 分）", (q["id"], "作文分值")
        assert f"Write at least {size} words." in q["stem"], (q["id"], "作文词数提示")


def validate(c, audit):
    cid = c["id"]
    notes = load(cid + "-notes.json")
    outline = load(cid + "-outline.json")
    bank = load(c["file"])
    questions = bank["questions"]
    validate_plan(c, bank, notes, audit)
    if cid == "english-iv":
        validate_listening(questions)
    if cid == "ielts-integrated-1":
        validate_ielts(bank)
    from 考点分布 import final_map, final_metadata
    folder = ROOT / "资料" / c["discipline"] / c["title"]
    finals = final_map(folder, notes, questions)
    assert bool(c.get("finalTitle")) == bool(finals), (cid, "热点图入口")
    if finals:
        assert load(cid + "-final.json") == finals, (cid, "热点图与整理记录不一致")
        assert all(c.get(k) == v for k, v in final_metadata(folder).items()), (cid, "热点图课程名称")
    ids = {q["id"] for q in questions}
    assert len(ids) == len(questions) == c["count"], (cid, "题量或题号重复")
    parents = {row["id"]: row["parent"] for row in outline}
    assert len(parents) == len(outline) and parents.keys() == notes.keys(), (cid, "大纲节点")
    counts = Counter()
    for q in questions:
        assert q["stem"].strip() and q["analysis"].strip(), (cid, q["id"], "缺题干或解答")
        visited = set()
        for k in q["keys"]:
            chain = set()
            while k:
                assert k in notes and k not in chain, (cid, q["id"], k)
                chain.add(k)
                k = parents[k]
            visited.update(chain)
        counts.update(visited)
        if q["type"] in ("single_choice", "multi_choice"):
            assert q["answer"] and set(q["answer"]) <= set("ABCDEFGH"[:len(q["options"])]), (cid, q["id"])
    targets = ids | notes.keys() | {k.removeprefix("reading-") for k in notes}
    aliases = [alias for q in questions for alias in q.get("aliases", [])]
    assert len(aliases) == len(set(aliases)) and not ids.intersection(aliases), (cid, "重复的历史题号")
    targets |= set(aliases) | {k.rsplit("-",1)[0] for k in aliases} | set(bank.get("historicalRefs", {}))
    targets |= {k.rsplit("-",1)[0] for k in ids}
    for row in outline:
        assert counts[row["id"]] == row["count"], (cid, row["id"], "节点题量")
    for k, subject in [*notes.items(), *((q["id"], q) for q in questions)]:
        text = json.dumps(subject, ensure_ascii=False)
        for dest in re.findall(r'&ref=([A-Za-z0-9-]+)', text):
            assert dest in targets, (cid, k, "失效引用", dest)
        for asset in re.findall(r'!\[[^\]\n]*\]\(([^)\n]+)\)', text):
            if asset.startswith("data:image/png;base64,"):
                try:
                    image = base64.b64decode(asset.partition(",")[2], validate=True)
                except (ValueError, binascii.Error):
                    raise AssertionError((cid, k, "内嵌题图编码无效"))
                assert image.startswith(b"\x89PNG\r\n\x1a\n"), (cid, k, "内嵌题图不是 PNG")
            else:
                assert asset.startswith("data/assets/") and (DATA.parent / asset).is_file(), (cid, k, asset)


if __name__ == "__main__":
    courses = load("catalog.json")
    assert len(courses) == len({c["id"] for c in courses})
    names = [key for c in courses for key in [c["id"], *c.get("previousIds", [])]]
    assert len(names) == len(set(names)), "新旧课程号重复"
    actual = {(c["discipline"], c["title"]) for c in courses}
    expected = {(p.parent.parent.name, p.parent.name) for p in (ROOT/"资料").glob("*/*/讲义.md") if p.parent.parent.name != "待整理"}
    assert actual == expected, actual ^ expected
    audits = load("audit.json")
    assert [r["course"] for r in audits] == [c["title"] for c in courses], "核对记录与课程目录不一致"
    for course, audit in zip(courses, audits):
        validate(course, audit)
    passages, extra = validate_ielts_reading(ROOT)
    print(f"另有雅思阅读专练 {passages} 篇、{extra} 题，单独记录进度")
    print(f"通过：{len(courses)} 门课程、{sum(c['count'] for c in courses)} 道练习")
