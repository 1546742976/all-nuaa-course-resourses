"""从整理记录生成热点图。百分比以千分之一为单位保存，避免浮点累加偏差。"""
import re

# 别名只用于显示和搜索，历史目录与公开课程编号不变。
TITLES = {
    "数字电子技术": ("数字电路与系统设计", ["数电", "数字逻辑"]),
    "信号与线性系统": ("信号与线性系统Ⅲ", ["信号与线性系统III", "信号三"]),
}


def final_map(folder, notes, questions):
    record = folder / "整理记录.md"
    if not record.exists():
        return None
    text = record.read_text(encoding="utf-8-sig")
    match = re.search(r"^### 期末考点分布[ \t]*$", text, re.M)
    if not match:
        return None
    content = re.split(r"^#{1,3} ", text[match.end():], maxsplit=1, flags=re.M)[0]
    def require(ok, message):
        if not ok:
            raise ValueError(f"{folder.name} 期末考点分布 {message}")

    date = re.search(r"20\d\d-\d\d-\d\d", content)
    require(date, "缺少截止日期")
    links = {q["id"]: q["keys"] for q in questions}
    points, topics, chapter = [], [], ""
    active = points
    for line in content.splitlines():
        if line.startswith("#### "):
            chapter = line[5:].strip()
            if chapter.startswith("题型总览 · "):
                active = topics
                chapter = chapter[len("题型总览 · "):]
            else:
                active = points
        if not re.match(r"^\|\s*\[K-", line):
            continue
        cells = [s.strip() for s in line.strip("|").split("|")]
        require(len(cells) == 7 and chapter, line)
        label, state, score, percent, source, detail, exercise = cells
        k = re.fullmatch(r"\[(K-\d+[a-z]?)\]\(讲义.md#([^)]+)\)\s+(.+)", label)
        p = re.fullmatch(r"\[(P-\d+[a-z]?(?:-\d+)*)\]\(题目与解答.md#([^)]+)\)", exercise)
        require(k and p and k[1].lower() == k[2] and p[1].lower() == p[2], line)
        key, ref = k[1], p[1]
        require(key in notes and not any(row["key"] == key for row in active) and key in links.get(ref, []), f"{key} → {ref} 关联失效或重复")
        require(detail and source and state in {"估计", "待估", "范围外", "拓展"}, line)
        marks, share = None, None
        if state == "估计":
            require(re.search(r"F\d+ \d+:[0-5]\d", source), f"{key} 缺少录课定位")
            require(re.fullmatch(r"1\s*\+\s*[01]\s*\+\s*[01]\s*\+\s*[012]", score), line)
            require(re.fullmatch(r"\d+\.\d%", percent), line)
            marks = list(map(int, score.split("+")))
            share = int(percent[:-1].replace(".", ""))
        else:
            require(percent == score == "—", f"{key} 未估考点不得参与分布")
        active.append(dict(key=key, name=k[3], chapter=chapter, state=state, score=marks,
                           share=share, source=source, detail=detail, ref=ref))
    expected = {k for k in notes if k.startswith("K-")}
    seen = {row["key"] for row in points}
    require(seen == expected, f"知识点不完整 {seen ^ expected}")
    def distribution(rows):
        scored = [p for p in rows if p["score"]]
        total = sum(sum(p["score"]) for p in scored)
        if scored:
            require(sum(p["share"] for p in scored) == 1000, "估计占比合计须等于 100.0%")
            def valid_rounding(pairs):
                up, down = [], []
                for weight, share in pairs:
                    whole, rem = divmod(weight * 1000, total)
                    if share == whole:
                        down.append(rem)
                    elif rem and share == whole + 1:
                        up.append(rem)
                    else:
                        return False
                return not up or not down or min(up) >= max(down)

            # 记录可先按章分配末位，再在每章内按余数分配。
            chapters = {}
            for p in scored:
                chapters.setdefault(p["chapter"], []).append((sum(p["score"]), p["share"]))
            chapter_totals = [(sum(w for w, _ in pairs), sum(s for _, s in pairs))
                              for pairs in chapters.values()]
            global_ok = valid_rounding((sum(p["score"]), p["share"]) for p in scored)
            grouped_ok = (valid_rounding(chapter_totals) and
                          all(valid_rounding(pairs) for pairs in chapters.values()))
            require(global_ok or grouped_ok, "权重、占比或最大余数分配有误")
        return dict(total=total, points=rows)

    result = dict(date=date[0], **distribution(points))
    if topics:
        result["topics"] = distribution(topics)
    return result


def final_metadata(folder):
    title, aliases = TITLES.get(folder.name, (folder.name, []))
    return dict(finalTitle=title, searchNames=aliases)
