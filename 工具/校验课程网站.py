"""检查所有课程、题号、导图数量、站内链接及图片，失败时阻止发布。"""
import base64
import binascii
import json
import re
from collections import Counter
from pathlib import Path
from 课程网站 import EXCLUDED_COURSES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "practice/data"


def load(name):
    return json.loads((DATA / name).read_text("utf8"))


def validate(c):
    cid = c["id"]
    notes = load(cid + "-notes.json")
    outline = load(cid + "-outline.json")
    questions = load(c["file"])["questions"]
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
    actual = {(c["discipline"], c["title"]) for c in courses}
    expected = {(p.parent.parent.name, p.parent.name) for p in (ROOT/"资料").glob("*/*/讲义.md") if p.parent.parent.name != "待整理" and (p.parent.parent.name, p.parent.name) not in EXCLUDED_COURSES}
    assert actual == expected, actual ^ expected
    for course in courses:
        validate(course)
    print(f"通过：{len(courses)} 门课程、{sum(c['count'] for c in courses)} 道练习")
