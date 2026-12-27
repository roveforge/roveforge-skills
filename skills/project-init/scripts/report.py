"""Classify verified launch results without reading or changing project state."""

import json
import sys

from concept import TASKS, valid_id


REQUIRED_CHECKS = {
    "github_private": "GitHub 私有仓库",
    "outline": "Outline 主页和五阶段路线图",
    "concept_plan": "Concept 计划内容、确认依据和主页入口",
    "vikunja": "Vikunja 看板、标签和初始任务",
    "links": "项目 ID 与三方互链",
    "local": "本地 Git、远端关联和基础文件",
    "first_push": "首次提交及推送",
}
SETTINGS = {"has_issues": "Issues", "has_wiki": "Wiki"}
CAPABILITIES = {
    "project-work": "标准任务推进与交付",
    "project-docs": "正式文档验收及依赖该结论的批准",
    "project-review": "阶段批准和转换",
    "git-commit": "提交与推送（含首次交付）",
}


def report(checks):
    if not isinstance(checks, dict) or not isinstance(checks.get("skills", {}), dict):
        raise ValueError("复核结果和 skills 均应为 JSON 对象")
    blocking, follow_up, paused = [], [], []
    for key, label in REQUIRED_CHECKS.items():
        value = checks.get(key)
        if value is not True:
            blocking.append(label + ("未完成" if value is False else "未核实"))

    for key, label in SETTINGS.items():
        value = checks.get(key)
        if value is not False:
            follow_up.append(("关闭 GitHub " if value is True else "核实 GitHub ") + label)

    mapped = checks.get("task_ids")
    review = checks.get("review_task_id")
    if (not isinstance(mapped, dict) or mapped.keys() != TASKS.keys() - {"RV"}
            or not valid_id(review) or not all(valid_id(i) for i in mapped.values())
            or len(set(mapped.values()) | {review}) != len(TASKS)):
        blocking.append("回查三项常规任务和单列的评审任务 ID，核实唯一映射")

    skills = checks.get("skills", {})
    for name, capability in CAPABILITIES.items():
        state = skills.get(name)
        if state == "installed":
            continue
        paused.append(capability)
        if state == "unpublished":
            follow_up.append(f"{name} 尚未发布，发布后可安装")
        elif state == "missing":
            blocking.append(f"{name} 已发布，待安装")
        elif state == "incompatible":
            blocking.append(f"{name} 版本不兼容，核对适用版本")
        else:
            blocking.append(f"{name} 可用性未核实")

    if checks.get("rules_verified") is not True:
        # A verified unpublished dependency is a follow-up, never permission to accept documents.
        if skills.get("project-docs") == "unpublished" and checks.get("rules_verified") is False:
            follow_up.append("project-docs 发布后补锁规范")
        else:
            blocking.append("核实阶段规范版本、固定来源和适用清单")
        if CAPABILITIES["project-docs"] not in paused:
            paused.append(CAPABILITIES["project-docs"])

    return {"status": "部分完成" if blocking else "立项完成",
            "blocking": blocking, "follow_up": follow_up, "paused": paused}


if __name__ == "__main__":
    try:
        print(json.dumps(report(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except ValueError as error:
        sys.exit(f"无法判定立项状态：{error}")
