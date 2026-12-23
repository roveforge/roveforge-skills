"""Inspect, checkpoint or explicitly rename the current product directory."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:
    sys.exit("需要 PyYAML 才能安全读写项目元数据。请先检查当前 Python 环境。")


FILE = Path(".roveforge/project.yaml")
IDS = {
    "outline_id": ("outline", "document_id"),
    "pm_id": ("vikunja", "project_id"),
    "view_id": ("vikunja", "kanban_view_id"),
    "github_id": ("github", "repository_id"),
}


def repository_name(slug):
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("请核对小写产品标识，如 aura-pro")
    return "roveforge-" + slug


def identity(data):
    fields = {}
    for key in ("name", "slug", "date"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip() or len(value.splitlines()) > 1:
            raise ValueError(f"缺少有效的 {key}")
        fields[key] = value.strip()
    repository_name(fields["slug"])
    if date.fromisoformat(fields["date"]).isoformat() != fields["date"]:
        raise ValueError("请使用 YYYY-MM-DD 日期")
    return fields


def metadata(data):
    product = identity(data)
    product["created_at"] = product.pop("date")
    result = {
        "schema_version": 1,
        "project": product,
        "outline": {},
        "vikunja": {},
        "github": {"owner": "roveforge", "repository": repository_name(product["slug"])},
    }
    for key, (section, field) in IDS.items():
        value = data.get(key)
        if value is not None:
            if key == "outline_id":
                if not isinstance(value, str) or not re.fullmatch(
                    r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", value
                ):
                    raise ValueError("请使用 Outline 返回的文档 UUID")
            elif type(value) is not int or value < 1:
                raise ValueError(f"{key} 需要正整数 ID")
        result[section][field] = value
    if data.get("view_id") and not data.get("pm_id"):
        raise ValueError("记录看板前先确认 Vikunja 项目 ID")
    return result


class ProjectLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        if len(mapping) != len(node.value):
            raise ValueError("项目元数据有重复键，请先核对")
        return mapping


def load():
    if FILE.parent.is_symlink() or FILE.is_symlink():
        raise ValueError("项目元数据路径包含符号链接，请核对项目根目录")
    if not FILE.exists():
        return None
    if not FILE.is_file():
        raise ValueError("项目元数据路径必须是普通文件")
    try:
        record = yaml.load(FILE.read_text(encoding="utf-8"), Loader=ProjectLoader)
        if type(record["schema_version"]) is not int or record["schema_version"] != 1:
            raise ValueError("不支持此元数据版本，保留原文件")
        project = record["project"]
        saved = {"name": project["name"], "slug": project["slug"],
                 "date": str(project["created_at"])}
        record["project"]["created_at"] = saved["date"]
        for key, (section, field) in IDS.items():
            saved[key] = record[section][field]
        if metadata(saved) != record:
            raise ValueError("项目元数据与预期字段或仓库不符，保留原文件")
        return saved
    except (yaml.YAMLError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("项目元数据格式错误或字段不全，保留原文件") from exc


def merge(saved, data):
    if not isinstance(data, dict):
        raise ValueError("输入应为 JSON 对象")
    merged = data.copy()
    for key, value in (saved or {}).items():
        if value is not None:
            proposed = data.get(key)
            if proposed is not None and (type(proposed) != type(value) or proposed != value):
                raise ValueError(f"{key} 与已关联项目冲突，请先核对，禁止重新创建")
            merged[key] = value
    return merged


def save(data):
    saved = load()
    if not isinstance(data, dict) or not data.get("slug"):
        raise ValueError("保存前请提供已确认的产品标识 slug")
    updated = metadata(merge(saved, data))
    if saved and updated == metadata(saved):
        return {"changed": False, "path": str(FILE)}
    FILE.parent.mkdir(exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=FILE.parent,
                                      delete=False)
    path = Path(tmp.name)
    try:
        with tmp:
            yaml.safe_dump(updated, tmp, allow_unicode=True, sort_keys=False)
            tmp.flush()
            os.fsync(tmp.fileno())
        if load() != saved:
            raise ValueError("项目元数据已变化，请重新读取")
        if saved:
            os.replace(path, FILE)
        else:
            os.link(path, FILE)
    finally:
        path.unlink(missing_ok=True)
    if metadata(load()) != updated:
        raise ValueError("写后校验失败，请复核元数据")
    return {"changed": True, "path": str(FILE)}


def directory_plan(slug):
    root = Path.cwd()
    if root == root.parent:
        raise ValueError("不能将文件系统根目录作为产品目录")
    target = root.with_name(repository_name(slug))
    status = "matched" if target == root else "choice"
    if status == "choice":
        try:
            target.lstat()  # A dangling symlink also occupies the name.
            status = "occupied"
        except FileNotFoundError:
            pass
        except OSError:
            status = "unknown"
        if status == "choice" and (Path(".git").is_file() or Path(".git").is_symlink()
                                   or Path(".git/worktrees").exists()):
            status = "linked_git"
    return {"target": str(target), "status": status}


def inspect(slug=None):
    saved = load()
    if slug is None:
        slug = (saved or {}).get("slug")
    elif saved and slug != saved["slug"]:
        raise ValueError("产品标识与已关联项目冲突")
    root = Path.cwd().resolve()
    git = shutil.which("git")
    git_root = None
    if git:
        # A sandbox may expose an empty .git directory that masks a parent repo.
        for directory in (root, root.parent):
            result = subprocess.run([git, "-C", str(directory), "rev-parse", "--show-toplevel"],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                git_root = Path(result.stdout.strip()).resolve()
                break
    files = [".gitignore", "README.md", "AGENTS.md", "skills-lock.json"]
    return {
        "root": str(root), "identity": saved,
        "directory": directory_plan(slug) if slug is not None else None,
        "git_available": bool(git), "git_root": str(git_root) if git_root else None,
        "inside_parent_repo": git_root is not None and git_root != root,
        "existing": [f for f in files if Path(f).exists()],
        "permission_hints": [p for p in (".", ".git", ".agents", ".agents/skills", ".roveforge")
                             if Path(p).exists() and not os.access(p, os.W_OK)],
        "skill_files": sorted(p.parent.name for p in Path(".agents/skills").glob("*/SKILL.md")),
        "unrecorded_ids": [key for key in IDS if not (saved or {}).get(key)],
    }


def rename(data):
    if not isinstance(data, dict) or not data.get("slug") or data.get("root") != str(Path.cwd()):
        raise ValueError("请核对预览时的 root 和 slug")
    current = inspect(data["slug"])
    plan = current["directory"]
    if plan["status"] != "choice" or current["inside_parent_repo"]:
        raise ValueError("不能安全改名，请重新检查目录及 Git 边界")
    source, target = Path(current["root"]), Path(plan["target"])
    # Only a sibling rename. Never nest in an existing directory or copy/delete.
    result = subprocess.run(["mv", "--no-copy", "--no-clobber", "--no-target-directory",
                             "--", str(source), str(target)])
    if result.returncode or os.path.lexists(source) or not target.samefile("."):
        raise ValueError("未能确认改名成功，请核对新旧路径")
    return {"changed": True, "root": str(target)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("inspect", "save", "rename"))
    parser.add_argument("--slug", help="只读检查时使用的候选产品标识")
    parser.add_argument("--confirmed", action="store_true")
    args = parser.parse_args()
    try:
        if args.operation == "inspect":
            result = inspect(args.slug)
        elif not args.confirmed or args.slug is not None:
            parser.error("写入须经用户确认后使用 --confirmed，并从标准输入提供 JSON")
        elif args.operation == "rename":
            result = rename(json.load(sys.stdin))
        else:
            result = save(json.load(sys.stdin))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        sys.exit(f"项目检查点操作失败：{error}")
