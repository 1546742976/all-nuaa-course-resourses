"""雅思阅读专项的公开数据与校验。默认只读校验。--source 可从本机的背诵稿结构化数据重新导出。"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "practice" / "ielts"
FILE = WEB / "passages.js"
START = 'window.IELTS_PASSAGES = [\n'
TYPES = {
    "标题匹配": 8, "段落匹配": 9, "研究配对": 9, "决议匹配": 9, "人物匹配": 9,
    "时期分类": 9, "项目分类": 9, "句尾配对": 3, "事实判断": 4, "观点判断": 14,
    "句子填空": 10, "摘要填空": 10, "摘要选词": 11, "表格填空": 10, "简答题": 10,
    "单项选择": 12, "五选二": 12, "八选三": 12, "最佳标题": 13, "写作目的": 13,
}
JUDGMENTS = {
    "TF": {"T": ["TRUE", "正确"], "F": ["FALSE", "错误"], "NG": ["NOT GIVEN", "未提及"]},
    "YN": {"Y": ["YES", "与作者一致"], "N": ["NO", "与作者相反"], "NG": ["NOT GIVEN", "未提及"]},
}


def take(obj, *fields):
    return {key: obj[key] for key in fields}


def export_article(r):
    """只选取本练习所需的文字、参考答案和纸书定位。原件、图像、OCR 和个人信息留在本地。"""
    src = take(r, "id", "cn", "en", "unit", "article", "quiz", "n", "gist")
    src["pick"] = take(r["pick"], "rank", "rate", "tie", "note", "w", "features")
    src["source"] = "同题对照" if r["url"] else "按原文推答"
    src["groups"] = []
    for g in r["groups"]:
        row = take(g, "s", "e", "label", "en", "instr")
        row["maxWords"] = int(g["kind"][1]) if g["kind"].startswith("w") else 0
        row["options"] = JUDGMENTS.get(g["kind"], {
            k.upper(): [g["epool"].get(k.upper(), ""), g["pool"].get(k.upper(), "")]
            for k in g["opts"]
        })
        src["groups"].append(row)
    # 相同原句在多个问题间共用。按教材页和版面纵坐标排序，题号顺序不影响阅读顺序。
    fragments = {}
    for q in r["qs"]:
        for pr in q["proof"]:
            z = pr["locs"][0]
            section = z["part"] if re.fullmatch(r"[A-I](?:–[A-I])? 段", z["part"]) else ""
            if r["id"] == "6C" and re.fullmatch("第[一二三四五六]项", z["part"]):
                section = "Resolution " + str("一二三四五六".index(z["part"][1]) + 1)
            fragments.setdefault(pr["en"], (z["p"], z["y"][0], section))
    ordered = sorted(fragments, key=fragments.get)
    idx = {v: i for i, v in enumerate(ordered)}
    src["lines"] = [dict(en=k, page=fragments[k][0], section=fragments[k][2]) for k in ordered]
    src["questions"] = []
    for q in r["qs"]:
        group = next(g for g in src["groups"] if g["s"] <= q["no"] <= g["e"])
        words = group["maxWords"]
        key = q["raw"] if words else q["raw"].upper()
        item = take(q, "no", "code", "page", "en", "zh", "reply", "why", "flag", "words")
        item["key"] = key
        item["topic"] = "K-800%02d" % (5 if key == "NG" else TYPES[group["label"]])
        if q["eopts"]:
            item["options"] = {k: [v, q["options"][k]] for k, v in q["eopts"].items()}
        if q["pair"]:
            first, last = map(int, re.findall(r"\d+", q["pair"]))
            item["together"] = [first, last]
        item["proof"] = [
            dict(line=idx[pr["en"]], zh=pr["zh"],
                 at=[take(z, "p", "part", "zone") for z in pr["locs"]])
            for pr in q["proof"]
        ]
        src["questions"].append(item)
    return src


def check(rows, root=ROOT):
    notes = json.loads((root / "practice/data/ielts-integrated-1-notes.json").read_text("utf8"))
    assert len(rows) == 24 and {r["id"] for r in rows} == {str(j)+k for j in range(1, 9) for k in "ABC"}
    assert sum(r["n"] for r in rows) == 317
    assert sum(len(q["proof"]) for r in rows for q in r["questions"]) == 363
    review = {q["code"] for r in rows for q in r["questions"] if q["flag"] in ("待核", "示例冲突")}
    assert review == {"1B-3", "1C-6", "7B-13"}
    assert sum(r["source"] == "同题对照" for r in rows) == 20
    rates = [float(r["pick"]["rate"].rstrip("%")) for r in rows]
    assert rates == sorted(rates, reverse=True)
    # 保留原题量的条件下，一卷抽 2 篇 13 题和 1 篇 14 题。用权重直接复算边际概率。
    pools = {n: [r["pick"]["w"] for r in rows if r["n"] == n] for n in (13, 14)}
    assert len(pools[13]) == 19 and len(pools[14]) == 5
    for r, rate in zip(rows, rates):
        c, pick = r["id"], r["pick"]
        ws, w = pools[r["n"]], pick["w"]
        assert w == 10 + sum(pick["features"])
        prob = w/sum(ws) if r["n"] == 14 else 2*w*(sum(ws)-w)/(sum(ws)**2 - sum(x*x for x in ws))
        assert abs(100 * prob - rate) < 0.050001, c
        assert pick["rank"] == rates.index(rate) + 1 and pick["tie"] == (rates.count(rate) > 1)
        assert len(r["questions"]) == r["n"] and r["lines"] and r["cn"] and r["en"]
        order = [i for g in r["groups"] for i in range(g["s"],g["e"]+1)]
        assert order == list(range(1, r["n"] + 1))
        for no, q in enumerate(r["questions"], 1):
            assert q["code"] == f"{c}-{no}" and q["no"] == no and q["topic"] in notes
            assert r["quiz"][0] <= q["page"] <= r["quiz"][-1]
            assert all(q[s] for s in ("en","zh","key","reply","why","proof"))
            group = next(g for g in r["groups"] if g["s"] <= no <= g["e"])
            if group["maxWords"]:
                assert len(q["key"].split()) <= group["maxWords"]
            else:
                opts = q.get("options", group["options"])
                assert len(opts) >= 2 and q["key"] in opts, q["code"]
                assert all(len(v) == 2 and bool(v[0]) == bool(v[1]) for v in opts.values())
            if "together" in q:
                i, j = q["together"]
                sub = r["questions"][i-1:j]
                assert group["s"] <= i <= no <= j <= group["e"]
                assert all(t["together"] == [i,j] for t in sub)
                assert len({t["key"] for t in sub}) == j - i + 1
            for pr in q["proof"]:
                assert 0 <= pr["line"] < len(r["lines"]) and r["lines"][pr["line"]]["en"].strip()
                assert pr["zh"] and pr["at"]
                assert all(z["part"] and r["article"][0] <= z["p"] <= r["article"][-1] for z in pr["at"])
    data = json.dumps(rows, ensure_ascii=False)
    assert not re.search(r"(?i)(https?://|data:image|[a-z]:[\\/]|</script|wxid_|cookie=|token=|[?&]sign=|(?<!\d)\d{9,}(?!\d))", data)
    return len(rows), sum(r["n"] for r in rows)


def validate(root=ROOT):
    path = root / "practice/ielts"
    text = (path / FILE.name).read_text("utf8")
    assert text.startswith(START) and text.endswith("\n];\n")
    rows = json.loads(text[len(START)-2:-2])
    for name in ("index.html", "reader.js", "reader.css"):
        assert (path / name).is_file()
    return check(rows, root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.source:
        rows = [export_article(r) for r in json.loads(args.source.read_text("utf8"))]
        print(check(rows))
        FILE.write_text(START + ",\n".join(json.dumps(r, ensure_ascii=False, indent=2) for r in rows) + "\n];\n", encoding="utf8", newline="\n")
    else:
        print(validate())
