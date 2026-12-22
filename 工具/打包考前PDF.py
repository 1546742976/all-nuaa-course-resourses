"""为 GitHub Pages 复制已接入热点图的课程双册，保持与本地一致的相对路径。"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def copy_books(root=ROOT):
    catalog = json.loads((root / "practice/data/catalog.json").read_text(encoding="utf-8"))
    dest = root / "site"
    if not dest.is_dir() or dest.is_symlink():
        raise ValueError("请先在仓库根目录创建 site 站点目录")
    count = 0
    for course in catalog:
        if not course.get("finalTitle"):
            continue
        parts = ("资料", course["discipline"], course["title"])
        if any(not p or p in (".", "..") or "/" in p or "\\" in p or ":" in p for p in parts):
            raise ValueError("课程目录名无效")
        for name in ("讲义.pdf", "题目与解答.pdf"):
            rel = Path(*parts, name)
            source, target = root / rel, dest / rel
            if source.resolve() != source or target.resolve() != target:
                raise ValueError(f"课程路径不能包含符号链接 {rel}")
            with source.open("rb") as file:
                if file.read(5) != b"%PDF-":
                    raise ValueError(f"PDF 文件格式错误 {rel}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            count += 1
    print(f"已打包 {count} 份课程 PDF")
    return count


if __name__ == "__main__":
    copy_books()
