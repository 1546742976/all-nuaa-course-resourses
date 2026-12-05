"""按原卷连续题号裁出题面与配套解答，保留题图、选项及跨页推导。"""
import re

import pymupdf


def exam_images(path, dest, prefix, solution, count):
    pattern = re.compile(r"^第\s*(\d+)\s*题" if solution else r"^(\d+)\.")
    starts = []
    with pymupdf.open(path) as doc:
        for page in doc:
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    text = "".join(span["text"] for span in line["spans"])
                    match = pattern.match(text)
                    if match and line["bbox"][0] < 80:
                        starts.append((int(match[1]), page.number, line["bbox"][1] - 2))
        if [row[0] for row in starts] != list(range(1, count + 1)):
            raise ValueError(f"{path}：未找到完整连续题号")
        starts.append((count + 1, len(doc) - 1, 795))
        result = []
        for (number, first, top), (_, last, bottom) in zip(starts, starts[1:]):
            images = []
            for pg in range(first, last + 1):
                clip = pymupdf.Rect(24, top if pg == first else 50, 572, bottom if pg == last else 795)
                if clip.height < 5:
                    continue
                pix = doc[pg].get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip)
                if pix.color_topusage()[0] > 0.9998:
                    continue
                name = f"{prefix}-{number}-{pg+1}.png"
                pix.save(dest / name)
                images.append(f"![{'原卷解答' if solution else '原卷题面'}第{pg+1}页](data/assets/{name})")
            if not images:
                raise ValueError(f"{path}：第{number}题裁图为空")
            result.append("\n\n".join(images))
    return result


def add_paper(course, title, gid, chapter):
    index = (int(gid[2:]) - 21101) // 2
    prefix = 14 + index
    count = 23 if index == 0 else 26
    directory = course.folder / "原始资料" / "大学物理" / "materials"
    paper, solutions = sorted(directory.glob(f"{prefix}_*.pdf"))
    if "解答" in paper.name or "解答" not in solutions.name:
        raise ValueError(f"{gid}：试卷和答案文件未配对")
    dest = course.data / "assets"
    stems = exam_images(paper, dest, gid + "-q", False, count)
    answers = exam_images(solutions, dest, gid + "-a", True, count)
    for number, (stem, answer) in enumerate(zip(stems, answers), 1):
        qid = f"{gid}-{number}"
        course.questions[qid] = dict(id=qid,title=f"{title} · 第{number}题",
            chapter=chapter,source=f"{paper.stem} · 配套解答第{number}题",
            keys=[],knowledge="",type="short_answer",kind="原卷自评",
            stem=stem,analysis=answer,options=[],answer="",solutionGroup=f"C-{int(gid[2:])+1}")
