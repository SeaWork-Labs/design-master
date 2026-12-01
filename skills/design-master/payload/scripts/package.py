# -*- coding: utf-8 -*-
"""打包技能包为 zip（结构：顶层目录/SKILL.md，与平台原始包一致）。

用法：python package.py <技能目录> <输出zip路径>
"""
import os
import sys
import zipfile

# 不应进入包的文件/目录
EXCLUDE_NAMES = {"__pycache__", ".DS_Store", "output", "out_edge1", "out_edge2",
                 ".git", ".idea", ".vscode"}
EXCLUDE_EXT = {".pyc", ".pyo", ".tmp", ".log"}


def package(skill_dir, out_zip):
    skill_dir = os.path.abspath(skill_dir)
    parent = os.path.dirname(skill_dir)
    top = os.path.basename(skill_dir)

    if not os.path.exists(os.path.join(skill_dir, "SKILL.md")):
        raise SystemExit("✗ 技能目录内未找到 SKILL.md: %s" % skill_dir)

    n = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(skill_dir):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_NAMES]
            for f in sorted(files):
                if f in EXCLUDE_NAMES or os.path.splitext(f)[1].lower() in EXCLUDE_EXT:
                    continue
                full = os.path.join(root, f)
                rel = os.path.relpath(full, parent)     # 保留顶层目录名
                z.write(full, rel.replace(os.sep, "/"))
                n += 1
    size = os.path.getsize(out_zip)
    print("✓ 已打包 %d 个文件 → %s (%.1f KB)" % (n, out_zip, size / 1024.0))
    return out_zip


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("用法: python package.py <技能目录> <输出zip>")
    package(sys.argv[1], sys.argv[2])
