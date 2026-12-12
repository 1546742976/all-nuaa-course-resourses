"""从课程 Markdown 和 PDF 书签生成静态练习数据。"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import quote, unquote
import os

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "practice"
MATERIAL = ROOT / "资料"
ANCHOR = re.compile(r'<a id="[^"]+"></a>')
PART = re.compile(r'^\*\*第\s*(\d+)\s*题（(.+?)）。\*\*', re.M)


def sections(text, heading):
    """Yield heading matches with their body, stopping at the next peer."""
    matches = list(re.finditer(heading, text, re.M))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield match, text[match.end():end].strip()


def media(text, folder, label):
    def resolve(match):
        path = (folder / unquote(match[2])).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file():
            raise ValueError(f"{label} 图片缺失或路径无效：{match[2]}")
        url = quote(Path(os.path.relpath(path, WEB)).as_posix())
        return f"![{match[1]}]({url})"
    return re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', resolve, text)


def read_notes(folder):
    text = (folder / "讲义.md").read_text("utf8")
    notes = {}
    for chapter, body in sections(text, r'^## (.+)$'):
        for heading, content in sections(body, r'^### (K-\d+)｜(.+)$'):
            key, title = heading.groups()
            if key in notes:
                raise ValueError(f"重复知识点 {key}")
            notes[key] = dict(chapter=chapter[1], title=title,
                              text=media(ANCHOR.sub('', content).strip(), folder, key))
    return notes


def question(folder, notes, key, qid, title, kind, origin, stem, solution):
    if key not in notes or not notes[key]["text"] or not stem.strip() or not solution.strip():
        raise ValueError(f"{qid} 缺少题干、解答或知识点 {key}")
    return dict(id=qid, subject=folder.name, chapter=notes[key]["chapter"],
                knowledge=key, title=title, kind=kind, source=origin,
                type="fill_blank" if kind == "填空" else "short_answer",
                stem=media(stem.strip(), folder, qid), options=[],
                answer="", analysis=media(solution.strip(), folder, qid))


def choices(q):
    parts = re.split(r'([A-H])\.\s+', q["stem"])
    letters = parts[1::2]
    if len(letters) < 2 or letters != list("ABCDEFGH"[:len(letters)]):
        raise ValueError(f"{q['id']} 选项不完整")
    q["stem"] = parts[0].strip()
    q["options"] = [s.strip().rstrip("；") for s in parts[2::2]]
    if q["id"] == "P-44039-1":
        # 原稿把提问放在最后一个选项之后。
        tail = "哪些不是统计量。"
        if q["options"][-1].endswith(tail):
            q["options"][-1] = q["options"][-1][:-len(tail)].strip()
            q["stem"] += "哪些不是统计量？"
    analysis = q["analysis"]
    if "更正】" in analysis:
        result = re.search(r'所以不是无偏估计的是 ([A-H、]+)。', analysis)
    else:
        result = re.search(r'】\*\*\s*(?:选\s*)?([A-H](?:、[A-H])*)。|仅 ([A-H]) 对', analysis)
    if not result:
        raise ValueError(f"{q['id']} 缺少可核对的选择答案")
    key = next(x for x in result.groups() if x).replace("、", "")
    if not set(key) <= set(letters):
        raise ValueError(f"{q['id']} 答案超出选项")
    q.update(answer=key, type="multi_choice" if len(key) > 1 else "single_choice")


def probability(folder):
    notes = read_notes(folder)
    text = ANCHOR.sub('', (folder / "题目与解答.md").read_text("utf8"))
    questions = []
    references = {}
    for section, body in sections(text, r'^## (K-\d+).*$'):
        for group, items in sections(body, r'^### (P-\d+)｜(.+)$'):
            gid, title = group.groups()
            meta = re.search(r'^对应 (K-\d+)。题型：(.+?)；题量：(\d+)。.*?来源：(.+)$', items, re.M)
            parts = list(PART.finditer(items))
            if (not meta or meta[1] != section[1] or len(parts) != int(meta[3])
                    or [int(p[1]) for p in parts] != list(range(1, len(parts) + 1))):
                raise ValueError(f"{gid} 知识点、题量或小题序号不匹配")
            for i, part in enumerate(parts):
                qid = f"{gid}-{part[1]}"
                raw = items[part.end():parts[i+1].start() if i+1 < len(parts) else None]
                answer = re.search(r'^\*\*【[^】]+】\*\*', raw, re.M)
                reference = re.fullmatch(r'同 (P-\d+) 第 (\d+) 题：.+见该题。', raw.strip())
                if reference and not answer:
                    target = f"{reference[1]}-{reference[2]}"
                    references[qid] = target
                    questions.append(question(folder, notes, meta[1], qid, title, meta[2],
                                              f"{part[2]}｜{meta[4]}｜参见 {target}", raw, raw))
                    continue
                if not answer or not raw[answer.end():].strip():
                    raise ValueError(f"{qid} 缺少解答")
                q = question(folder, notes, meta[1], qid, title, meta[2],
                             f"{part[2]}｜{meta[4]}", raw[:answer.start()], raw[answer.start():])
                if meta[2] == "选择":
                    choices(q)
                questions.append(q)
    if (not questions or len({q["id"] for q in questions}) != len(questions)
            or len(questions) != len(PART.findall(text))
            or len({q["id"].rsplit("-", 1)[0] for q in questions}) != len(re.findall(r'^### ', text, re.M))):
        raise ValueError("题组重复或存在未识别的小题")
    by_id = {q["id"]: q for q in questions}
    for qid, target in references.items():
        if target not in by_id or target in references:
            raise ValueError(f"{qid} 引用题 {target} 无完整解答")
        for field in ("stem", "analysis", "type", "options", "answer"):
            by_id[qid][field] = by_id[target][field]
    return dict(title=folder.name, notes=notes, questions=questions)


def management_sample():
    folder = MATERIAL / "管理学" / "管理学"
    from 课程网站 import Course
    from 考前题册 import read_book, import_book
    book = read_book(folder / "题目与解答.md")
    if book:
        course = Course(folder, "sample", WEB / "data")
        course.lecture((folder / "讲义.md").read_text("utf-8-sig"))
        import_book(course, book)
        q = next(iter(course.questions.values()))
        return dict(title=folder.name, notes={k: course.notes[k] for k in q["keys"]}, questions=[q])
    notes = read_notes(folder)
    text = ANCHOR.sub('', (folder / "题目与解答.md").read_text("utf8"))
    group, body = next(sections(text, r'^### (P-\d+)｜(.+)$'))
    meta, stem, solution = body.split("\n\n", 2)
    key = re.search(r'讲义\.md#(k-\d+)', meta)[1].upper()
    if not solution.startswith("**参考答案。**") or not solution.split("**", 2)[-1].strip():
        raise ValueError(f"{group[1]} 缺少参考答案")
    q = question(folder, notes, key, group[1], group[2], "简答",
                 meta.split("简答。")[-1], stem, solution)
    return dict(title=folder.name, notes={key: notes[key]}, questions=[q])


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--management-sample", type=Path, help="导出管理学验证样题到指定文件")
    args = parser.parse_args()
    if args.management_sample:
        dump(args.management_sample, management_sample())
    else:
        from 课程网站 import generate
        from tempfile import TemporaryDirectory
        import shutil
        with TemporaryDirectory() as staging:
            data = Path(staging) / "data"
            generate(data, probability)
            destination = WEB / "data"
            shutil.copytree(data, destination, dirs_exist_ok=True)
            for old in destination.rglob("*"):
                if old.is_file() and not (data / old.relative_to(destination)).exists():
                    old.unlink()
