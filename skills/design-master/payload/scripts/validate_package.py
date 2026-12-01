#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验技能包 frontmatter 是否满足开放平台上传要求。

平台报错原文（缺一即解析失败）：
    缺少 Skill 版本号 (version)
    缺少 Skill 中文展示名 (display_name)
    缺少 Skill 英文展示名 (display_name_en)
    缺少 Skill 中文描述 (description_zh)
    缺少 Skill 英文描述 (description_en)

用法：
    python validate_package.py <技能目录或zip>
"""
import os
import re
import sys
import zipfile
import tempfile
import shutil

# 平台硬性要求的字段（key -> 中文名）
REQUIRED = [
    ("version", "Skill 版本号"),
    ("display_name", "Skill 中文展示名"),
    ("display_name_en", "Skill 英文展示名"),
    ("description_zh", "Skill 中文描述"),
    ("description_en", "Skill 英文描述"),
]

# 本地 skill-creator 规范仍要求的字段
LOCAL_REQUIRED = [
    ("name", "技能名"),
    ("description", "技能描述"),
]


def parse_frontmatter(text):
    """解析 YAML frontmatter，返回 (dict, error, block)。极简解析，避免依赖 pyyaml。"""
    if not text.startswith("---"):
        return None, "SKILL.md 开头不是 '---'，没有 YAML frontmatter", None
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not m:
        return None, "frontmatter 格式非法（缺少结束的 '---'）", None
    block = m.group(1)

    data = {}
    for raw in block.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if raw[:1] in (" ", "\t", "-"):
            # 续行 / 列表项：并入上一个 key
            if not data:
                continue
            last = list(data.keys())[-1]
            val = data[last]
            if isinstance(val, list):
                val.append(raw.strip())
            else:
                data[last] = [val, raw.strip()]
            continue
        if ":" not in raw:
            continue
        key, _, val = raw.partition(":")
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        if val:
            data[key] = val
        else:
            data[key] = []
    return data, None, block


def check_skill_dir(root):
    """检查一个技能目录，返回 (ok, [问题], [信息])。"""
    problems, notes = [], []
    skill_md = os.path.join(root, "SKILL.md")
    if not os.path.exists(skill_md):
        return False, ["未找到 SKILL.md"], notes

    text = open(skill_md, encoding="utf-8").read()
    fm, err, block = parse_frontmatter(text)
    if err:
        return False, [err], notes

    # YAML 严格校验：平台解析失败的主因是未加引号的值里含 ': ' 等 YAML 保留符
    if block is not None:
        try:
            import yaml
            try:
                yaml.safe_load(block)
            except yaml.YAMLError as e:
                problems.append("YAML 语法错误（平台会解析失败）：%s" % str(e).replace("\n", " "))
        except ImportError:
            for raw in block.splitlines():
                m2 = re.match(r"^([A-Za-z_][\w-]*):\s+(.+)$", raw)
                if m2 and ": " in m2.group(2):
                    v = m2.group(2)
                    if not (v.startswith('"') or v.startswith("'") or v.startswith("[")
                            or v.startswith("{")):
                        problems.append(
                            "字段 %s 的值内含 ': ' 且未加引号，YAML 会解析失败，请给值加双引号" % m2.group(1))

    for key, label in REQUIRED:
        val = fm.get(key)
        if not val:
            problems.append("缺少 %s (%s)，请在 SKILL.md frontmatter 中填写" % (label, key))
        elif isinstance(val, str) and not val.strip():
            problems.append("%s (%s) 为空" % (label, key))

    for key, label in LOCAL_REQUIRED:
        if not fm.get(key):
            problems.append("缺少本地规范要求的 %s (%s)" % (label, key))

    name = fm.get("name", "")
    if name and not re.match(r"^[a-z0-9-]+$", str(name)):
        problems.append("name '%s' 必须是小写字母/数字/连字符（hyphen-case）" % name)
    if name and ("--" in str(name) or str(name).startswith("-") or str(name).endswith("-")):
        problems.append("name '%s' 不能以连字符开头/结尾或含连续连字符" % name)

    desc = fm.get("description", "")
    if desc and ("<" in str(desc) or ">" in str(desc)):
        problems.append("description 不能包含尖括号 (< 或 >)")

    # 结构检查
    for sub in ("experts", "scripts"):
        p = os.path.join(root, sub)
        if not os.path.isdir(p):
            notes.append("提示：缺少 %s/ 目录" % sub)
        elif not os.listdir(p):
            notes.append("提示：%s/ 目录为空" % sub)

    # SKILL.md 里引用的相对路径是否存在
    for m in re.finditer(r"<skill-directory>/([A-Za-z0-9_./-]+)", text):
        rel = m.group(1)
        if not os.path.exists(os.path.join(root, rel.replace("/", os.sep))):
            problems.append("SKILL.md 引用了不存在的文件：<skill-directory>/%s" % rel)

    return not problems, problems, notes


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    tmp = None
    try:
        if zipfile.is_zipfile(target):
            tmp = tempfile.mkdtemp(prefix="skillval_")
            with zipfile.ZipFile(target) as z:
                z.extractall(tmp)
            # 找到含 SKILL.md 的那一层
            root = None
            for dirpath, dirnames, filenames in os.walk(tmp):
                if "SKILL.md" in filenames:
                    root = dirpath
                    break
            if root is None:
                print("✗ zip 内未找到 SKILL.md")
                return 1
            print("校验 zip: %s" % target)
            print("技能目录: %s" % os.path.relpath(root, tmp))
        else:
            root = target
            print("校验目录: %s" % target)

        ok, problems, notes = check_skill_dir(root)

        for n in notes:
            print("  · %s" % n)
        if ok:
            print("✓ 校验通过：平台要求的 5 个字段齐全，本地规范字段也齐全")
            return 0
        print("✗ 校验未通过，共 %d 项：" % len(problems))
        for p in problems:
            print("   - %s" % p)
        return 1
    finally:
        if tmp and os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
