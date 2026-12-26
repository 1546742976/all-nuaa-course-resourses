"""从整理记录生成热点图。百分比以千分之一为单位保存，避免浮点累加偏差。"""
import re

from 考点预测 import forecast

# 别名只用于显示和搜索，历史目录与公开课程编号不变。
TITLES = {
    "机械设计基础": ("机械设计基础", ["05103400", "机设", "机设基础", "机械设计"]),
    "工程文档编制与管理": ("工程文档编制与管理", ["03103520", "工程文档", "工程文档管理", "方案练习"]),
    "数字电子技术课程设计": ("数字电子技术课程设计", ["数电课设", "数字钟", "数字电路课程设计"]),
    "信号与线性系统Ⅲ（课内实验）": ("信号与线性系统Ⅲ（课内实验）", ["信号实验", "信号与线性系统III（课内实验）", "信号与系统实验", "信号三实验"]),
    "计算机实践": ("计算机实践", ["计软实验", "计算机软件技术基础实验", "数据结构实验", "软件工程实验"]),
    "大学物理实验Ⅰ（2）": ("大学物理实验Ⅰ（2）", ["物理实验二", "大物实验下", "大学物理实验I(2)", "大学物理实验Ⅰ(2)"]),
    "形势与政策（2）": ("形势与政策（2）", ["形势政策", "形策二", "形势与政策(2)"]),
    "安全用电": ("安全用电", ["用电安全", "安全用电-2026秋", "触电预防"]),
    "国际化英语（雅思综合1）": ("国际化英语（雅思综合1）", ["雅思英语", "雅思综合", "雅思综合一", "IELTS", "国际化英语", "12302790"]),
    "数字电子技术": ("数字电路与系统设计", ["数电", "数字逻辑"]),
    "信号与线性系统": ("信号与线性系统Ⅲ", ["信号与线性系统III", "信号三"]),
    "概率论与数理统计": ("概率论与数理统计Ⅱ", ["概率统计", "概率论与数理统计II", "概统"]),
    "电路理论基础": ("电路II（下）", ["电路II（下）", "电路下", "电路Ⅱ（下）"]),
    "大学物理Ⅰ（2）": ("大学物理Ⅰ（2）", ["大物下", "大学物理I(2)", "大学物理下", "振动波动光学量子"]),
    "计算机软件技术基础": ("计算机软件技术基础", ["计软", "软件技术基础", "数据结构与软件工程"]),
    "中国近现代史纲要": ("中国近现代史纲要", ["纲要", "近代史", "史纲"]),
    "高等数学（下）": ("高等数学Ⅱ（2）", ["高数下", "高数Ⅱ下", "高等数学II(2)"]),
    "大学物理": ("大学物理Ⅰ（1）", ["大物上", "大学物理I(1)", "大学物理上"]),
    "解析几何与线性代数": ("解析几何与线性代数", ["解几线代", "线代", "解几与线代"]),
    "C语言程序设计": ("C语言程序设计", ["C语言", "C程序设计"]),
    "大学物理实验Ⅰ（1）": ("大学物理实验Ⅰ（1）", ["大物实验", "物理实验一", "大学物理实验I(1)"]),
    "外国美术史": ("外国美术史", ["西方美术史", "雅典学院"]),
    "科技英语翻译": ("科技英语翻译", ["科技翻译", "科技英语"]),
    "低维科技与科学史漫谈": ("低维科技与科学史漫谈", ["低维科技", "科学史", "纳米表征"]),
    "高等数学（上）": ("高等数学Ⅱ（1）", ["高数上", "高数Ⅱ上", "高等数学II(1)"]),
    "公民素质通论": ("公民素质通论", ["公民素质"]),
    "大学英语IV": ("大学英语IV", ["大英四", "大学英语Ⅳ", "大英IV", "大学英语4"]),
    "大学生职业生涯发展与规划": ("大学生职业生涯发展与规划", ["职业规划", "生涯规划", "职业生涯"]),
    "思想道德与法治": ("思想道德与法治", ["思法", "思修", "思想道德修养与法律基础", "思政法治"]),
    "工程图学Ⅳ": ("工程图学Ⅳ", ["图学", "工程制图", "工程图学IV", "工程图学4", "机械制图"]),
}


def field(content, name):
    match = re.search(r"^\*\*" + re.escape(name) + r"\*\*[ 　]+(.+)$", content, re.M)
    return match[1].strip() if match else ""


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
    pages = {q["id"]: q.get("pdfPage") for q in questions}
    points, topics, chapter = [], [], ""
    printed = []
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
        require(len(cells) == 8 and chapter, line)
        label, state, score, chance, share, source, detail, exercise = cells
        k = re.fullmatch(r"\[(K-\d+[a-z]?)\]\(讲义.md#([^)]+)\)\s+(.+)", label)
        p = re.fullmatch(r"\[([\w-]+)\]\((?:题目与解答|补充题册)\.md#([\w-]+)\)", exercise)
        require(k and p and k[1].lower() == k[2] and p[1].lower() == p[2], line)
        key, ref = k[1], p[1]
        require(key in notes and not any(row["key"] == key for row in active) and key in links.get(ref, []), f"{key} → {ref} 关联失效或重复")
        require(detail and source and state in {"估计", "待估", "范围外", "拓展", "任务"}, line)
        marks = None
        if state == "估计":
            require(re.search(r"F\d+ \d+:[0-5]\d", source), f"{key} 缺少录课定位")
            require(re.fullmatch(r"1\s*\+\s*[01]\s*\+\s*[01]\s*\+\s*[012]", score), line)
            require(all(re.fullmatch(r"\d{1,3}\.\d%", v) for v in (chance, share)), line)
            marks = list(map(int, score.split("+")))
        else:
            require(chance == share == score == "—", f"{key} 未估考点不得填百分比")
        printed.append((active, len(active), chance, share))
        lecture, exercise_page = notes[key].get("pdfPage"), pages[ref]
        require(all(type(page) is int and page > 0 for page in (lecture, exercise_page)), f"{key} → {ref} 缺少 PDF 页码")
        active.append(dict(key=key, name=k[3], chapter=chapter, state=state, score=marks,
                           source=source, detail=detail, ref=ref,
                           lecturePage=lecture, exercisePage=exercise_page))
    expected = {k for k in notes if k.startswith("K-")}
    seen = {row["key"] for row in points}
    require(seen == expected, f"知识点不完整 {seen ^ expected}")
    result = dict(date=date[0], **forecast(content, points, topics))
    if result.get("model"):
        for label, name in (("结构依据", "evidence"), ("拟卷假设", "assumptions")):
            value = field(content, label)
            require(value, f"未列明{label}")
            result["model"][name] = value

    def fmt(value):
        return "—" if value is None else f"{value // 10}.{value % 10}%"

    for rows, i, chance, share in printed:
        p = rows[i]
        require((chance, share) == (fmt(p["probability"]), fmt(p["scoreShare"])),
                f"{p['key']} 整卷出现概率或预计分值占比与题组计算不符")
    # 课堂证据、教师口述的卷面分值、任务书评分三者分别呈现。
    summary = field(content, "复习提示")
    if summary:
        result["summary"] = summary
    structure = field(content, "题型与要求")
    if structure:
        result["questionsText"] = structure
    priority = []
    by_key = {p["key"]: p for p in points}
    for k, qid in re.findall(r"^- .+?，见 \[(K-\d+[a-z]?)\]\([^)]+\)，先做 \[([\w-]+)\]\(", content, re.M):
        require(k in by_key and k not in priority and by_key[k]["ref"] == qid, f"无效的优先练习 {k} → {qid}")
        priority.append(k)
    if priority:
        result["priority"] = priority
    for label, name, suffix in (
        ("课程成绩构成", "assessment", "%"),
        ("课堂公布的题型分值", "examStructure", " 分"),
        ("任务书评分", "rubric", " 分"),
        ("教师说明的卷面结构（约）", "outlineShares", "%"),
    ):
        text = field(content, label)
        if text:
            pairs = []
            for entry in text.split(" ｜ "):
                pair = re.fullmatch(r"(.+?) (\d+)" + suffix, entry)
                require(pair and 0 < int(pair[2]) <= 100, entry)
                pairs.append([pair[1], int(pair[2])])
            require(sum(value for _, value in pairs) == 100 and len({key for key, _ in pairs}) == len(pairs), label)
            result[name] = pairs
    return result


def final_metadata(folder):
    title, aliases = TITLES.get(folder.name, (folder.name, []))
    text = (folder / "整理记录.md").read_text(encoding="utf-8-sig")
    legacy = folder.name in ("数字电子技术", "信号与线性系统")
    term = field(text, "课程学期") or ("2026 秋" if legacy else "学期待核")
    mode = field(text, "统计性质") or "期末课堂估计"
    metadata = dict(finalTitle=title, searchNames=aliases, finalTerm=term, finalMode=mode)
    if field(text, "资料覆盖").startswith("部分完成"):
        metadata["partial"] = True
    return metadata
