"""按课堂、题型和整份历史卷分别计算至少出现一次的概率与期望得分份额。

模型输入写在各课整理记录里。内部保留有理数，输出均以 0.1 个百分点为一单位。
"""
from fractions import Fraction as Q
from math import prod
import re

OTHER = "待分配"
GROUP_HEADER = "板块|题组|次数|卷面占比|抽取方式|候选组合"
PAPER_HEADER = "学年|是否纳入|卷面映射（按原题号依次列出分值及考点）"
RULE_HEADER = "课堂要求|知识点编号|课次与分秒|课堂依据与边界"
TOPIC_HEADER = "题型代表号|涵盖的知识点"

def _check(test, message):
    if not test:
        raise ValueError("考点预测格式错误 · " + message)


def _table(text, header):
    active = False
    for line in text.splitlines():
        parts = [x.strip() for x in line.strip("|").split("|")]
        if line.startswith("|") and "|".join(parts) == header:
            active = True
        elif active:
            if not line.startswith("|"):
                active = False
            elif not all(re.fullmatch("-{3,}", x) for x in parts):
                _check(len(parts) == len(header.split("|")), line)
                yield parts


def _keys(token, allowed):
    if token == OTHER:
        return [OTHER]
    keys = ["K-" + k for k in token.split("+")]
    _check(len(set(keys)) == len(keys) and set(keys) <= allowed, "组合含重复或不可估的编号 " + token)
    return keys


def _percent(token):
    _check(re.fullmatch(r"\d+(?:\.\d)?%", token), token)
    value = Q(token[:-1]) / 100
    _check(0 < value <= 1, token)
    return value


def _balanced(values, units=1000):
    """整卷先分到章，再在章内分到各点。仅分值使用最大余数法。"""
    _check(0 <= units - sum(int(v * 1000) for v in values.values()) <= len(values), "分值合计错误")
    parts = {k: int(v * 1000) for k, v in values.items()}
    order = sorted(values, key=lambda k: values[k] * 1000 - parts[k], reverse=True)
    for k in order[:units - sum(parts.values())]:
        parts[k] += 1
    return parts


def _rounded(value):
    # 不把很小的非零估计误写为 0，也不把接近 1 写成必然。
    _check(0 <= value <= 1, "概率越界")
    return 1000 if value == 1 else min(999, max(1, int(value * 1000 + Q(1, 2)))) if value else 0


def forecast(text, points, topics=()):
    marks = {p["key"]: sum(p["score"]) for p in points if p["score"]}
    allowed = set(marks)
    groups, papers, mapping = [], [], {}
    amount = Q()
    used = set()
    for part, name, number, total, rule, alternatives in _table(text, GROUP_HEADER):
        _check(part and name and re.fullmatch(r"[1-9]\d?", number), name + number)
        number, budget = int(number), _percent(total)
        _check(rule in ("课堂", "等权"), rule)
        choices = [_keys(token, allowed) for token in alternatives.split("、")]
        for keys in choices:
            used.update(keys)
        # 复合题候选按各点平均证据计，避免仅因包含更多考点而被放大。
        weights = [
            Q(1) if rule == "等权" else
            Q(sum(marks.get(k, 3) for k in keys), len(keys)) for keys in choices
        ]
        groups.append((part, name, number, budget, list(zip(choices, [w / sum(weights) for w in weights]))))
        amount += budget
    _check((used - {OTHER}) == allowed, "题组与估计项不符 " + str((used - {OTHER}) ^ allowed))
    _check(amount == int(bool(marks)), "题组预算应合计 100%，无估计项时不设预算")
    for year, use, tasks in _table(text, PAPER_HEADER):
        _check(use in ("是", "否") and year not in {p[0] for p in papers}, year)
        exam = []
        for item in tasks.split("、"):
            value, _, keys = item.partition(":")
            _check(re.fullmatch(r"\d+(?:\.\d+)?", value) and Q(value) > 0, item)
            exam.append((Q(value) / 100, _keys(keys, allowed)))
        _check(sum(m for m, _ in exam) == 1, year + " 真题分值不等于 100")
        papers.append((year, use == "是", exam))
    samples = [exam for _, use, exam in papers if use]
    # 取一份完整卷作为一次观察，不把同卷多个小问当作多份卷。
    blend = re.search(r"^\*\*历史卷权重\*\*[ 　]+(\S+)", text, re.M)
    alpha = _percent(blend[1]) if blend else Q()
    _check(not alpha or samples, "未提供可比历史卷")
    _check(not samples or marks, "缺少课堂范围")
    for tag, raw in _table(text, TOPIC_HEADER):
        key = "K-" + tag
        _check(key not in mapping, "题型重复 " + tag)
        mapping[key] = _keys(raw, allowed)
    _check(set(mapping) == {p["key"] for p in topics if p["score"]}, "题型归并表不完整")
    if topics:
        flat = [k for children in mapping.values() for k in children]
        _check(len(flat) == len(allowed) and set(flat) == allowed, "题型须完整且不重复地覆盖已估项")
    def evaluate(keys):
        # 每组可联合考查若干项，先取组内并集。各次抽取按独立情景处理。
        misses, value = [], Q()
        relevant = []
        for _, name, count, budget, choices in groups:
            hit = sum(w for combo, w in choices if keys.intersection(combo))
            if not hit:
                continue
            misses.append((1 - hit) ** count)
            value += budget * sum(w * Q(len(keys.intersection(combo)), len(combo)) for combo, w in choices)
            relevant.append([name, count, _rounded(hit)])
        prob = 1 - prod(misses)
        seen, historical = 0, Q()
        for exam in samples:
            seen += int(any(keys.intersection(combo) for _, combo in exam))
            historical += sum(m * Q(len(keys.intersection(combo)), len(combo)) for m, combo in exam)
        if samples:
            prob = (1 - alpha) * prob + alpha * Q(seen, len(samples))
            value = (1 - alpha) * value + alpha * historical / len(samples)
        return _rounded(prob), value, relevant, seen

    # 先核对老师明确规定的范围。组内任选其一时，只要求并集必然出现。
    rules = []
    all_points = {p["key"]: p for p in points}
    for kind, tokens, source, note in _table(text, RULE_HEADER):
        _check(kind in ("明确考查", "至少一项", "明确排除", "范围说明"), kind)
        _check(note and re.fullmatch(r"F\d+ \d+:[0-5]\d(?:、F\d+ \d+:[0-5]\d)*", source), source)
        keys = _keys(tokens, all_points.keys())
        _check(OTHER not in keys, "课堂要求不能使用待分配")
        if kind == "明确排除":
            for key in keys:
                _check(key not in allowed and all_points[key].get("state") == "范围外", key + " 未按课堂说明排除")
        elif kind in ("明确考查", "至少一项"):
            _check(set(keys) <= allowed, tokens + " 漏列课堂考点")
            if kind == "至少一项":
                _check(len(keys) > 1, "至少一项需要多个备选考点")
            sets = [{key} for key in keys] if kind == "明确考查" else [set(keys)]
            for required in sets:
                covered = any(all(required.intersection(combo) for combo, _ in choices)
                              for _, _, _, _, choices in groups)
                _check(covered, tokens + " 存在整卷漏考的候选组合")
                _check(evaluate(required)[0] == 1000, tokens + " 历史混合与本场要求冲突")
        rules.append(dict(kind=kind, keys=keys, source=source, note=note))

    def project(rows, membership):
        scores, chapters = {}, {}
        for row in rows:
            key = row["key"]
            row.update(probability=None, scoreShare=None)
            chapter = chapters.setdefault(row["chapter"], [])
            if not row["score"]:
                continue
            children = membership.get(key, [key])
            chapter.extend(children)
            probability, value, exposure, seen = evaluate(set(children))
            row.update(probability=probability, exposure=exposure)
            _check(probability > 0 and value > 0, key + " 缺少题组")
            if membership:
                row["members"] = children
            if samples:
                row["pastHits"] = seen
            scores[key] = value
        if scores:
            scores[OTHER] = evaluate({OTHER})[1]
            _check(sum(scores.values()) == 1, "卷面分值合计错误")
            if membership:
                # 先分好的逐点结果直接汇总为题型，两个视图不再分别取整。
                assigned = {r["key"]: r["scoreShare"] for r in points}
                shares = {tag: sum(assigned[k] for k in children) for tag, children in membership.items()}
                shares[OTHER] = result["unassigned"]
            else:
                chapter_totals = {c: sum(scores[k] for k in children)
                                  for c, children in chapters.items() if children}
                amounts = _balanced({**chapter_totals, OTHER: scores[OTHER]})
                shares = {OTHER: amounts[OTHER]}
                for c, children in chapters.items():
                    if children:
                        shares.update(_balanced({k: scores[k] for k in children}, amounts[c]))
            _check(sum(shares.values()) == 1000, "分值合计与整卷不符")
            for row in rows:
                if row["score"]:
                    row["scoreShare"] = shares[row["key"]]
                    _check(row["scoreShare"] > 0, "分值太小，需调整显示精度 " + row["key"])
        summary = []
        for chapter, keys in chapters.items():
            selected = [r for r in rows if r["chapter"] == chapter and r["score"]]
            summary.append(dict(chapter=chapter, probability=evaluate(set(keys))[0] if keys else None,
                                scoreShare=sum(r["scoreShare"] for r in selected) if keys else None))
        return dict(points=rows, chapters=summary, unassigned=shares[OTHER] if scores else None,
                    total=sum(sum(r["score"]) for r in rows if r["score"]))

    result = project(points, {})
    if topics:
        result["topics"] = project(topics, mapping)
    if groups:
        result["model"] = dict(
            groups=[dict(section=section, name=name, count=count, scoreShare=int(budget * 1000))
                    for section, name, count, budget, _ in groups],
            years=[year for year, use, _ in papers if use], historyWeight=_rounded(alpha))
        if rules:
            result["model"]["rules"] = rules
    return result
