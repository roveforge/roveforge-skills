"""Classify verified launch results without reading or changing project state."""

import json
import sys

from plan import SKILLS


REQUIRED_CHECKS = {
    "github_private": "GitHub 私有仓库",
    "outline": "Outline 主页和五阶段路线图",
    "vikunja": "Vikunja 看板、标签和初始任务",
    "links": "项目 ID 与三方互链",
    "local": "本地 Git、远端关联和基础文件",
    "first_push": "首次提交及推送",
}
SETTINGS = {"has_issues": "Issues", "has_wiki": "Wiki"}


def report(checks):
    if not isinstance(checks, dict) or not isinstance(checks.get("skills", {}), dict):
        raise ValueError("复核结果和 skills 均应为 JSON 对象")
    blocking, follow_up = [], []
    for key, label in REQUIRED_CHECKS.items():
        value = checks.get(key)
        if value is not True:
            blocking.append(label + ("未完成" if value is False else "未核实"))

    for key, label in SETTINGS.items():
        value = checks.get(key)
        if value is not False:
            follow_up.append(("关闭 GitHub " if value is True else "核实 GitHub ") + label)

    for name in SKILLS:
        state = checks.get("skills", {}).get(name)
        if state == "unpublished":
            follow_up.append(f"{name} 尚未发布，发布后可安装")
        elif state == "missing":
            blocking.append(f"{name} 已发布，待安装")
        elif state != "installed":
            blocking.append(f"{name} 可用性未核实")

    return {"status": "部分完成" if blocking else "立项完成",
            "blocking": blocking, "follow_up": follow_up}


if __name__ == "__main__":
    try:
        print(json.dumps(report(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except ValueError as error:
        sys.exit(f"无法判定立项状态：{error}")
