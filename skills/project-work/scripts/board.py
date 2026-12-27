"""Group a read-only Vikunja snapshot and check the evidence for offering review."""

import argparse
import json
import sys
from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:
    sys.exit("需要 PyYAML 读取项目元数据")

STAGES = {"Concept": "产品定义", "PoC": "概念验证", "Design": "系统设计",
          "EVT": "工程验证", "DVT": "设计验证"}
LABELS = {f"{i:02} · {code} {name}": code
          for i, (code, name) in enumerate(STAGES.items(), 1)}
COLUMNS = ("待办", "进行中", "待验收", "已完成")


def integer(value, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError("请核对分页、优先级和 ID 的数值")
    return value


def project_ids():
    record = yaml.safe_load(Path(".roveforge/project.yaml").read_text(encoding="utf-8"))
    if type(record["schema_version"]) is not int or record["schema_version"] != 1:
        raise ValueError("项目元数据版本不支持")
    pm = record["vikunja"]
    return integer(pm["project_id"]), integer(pm["kanban_view_id"])


def tasks(snapshot):
    pages = snapshot if isinstance(snapshot, list) else [snapshot]
    if not pages:
        raise ValueError("缺少任务页")
    total = integer(pages[0]["total"], 0)
    seen = set()
    for number, page in enumerate(pages, 1):
        count = integer(page["total_pages"], 0)
        # Empty responses can describe page 1 of 0.
        if not total and not count:
            count = 1
        if (integer(page["page"]) != number or integer(page["total"], 0) != total
                or count != len(pages) or not isinstance(page["items"], list)):
            raise ValueError("分页不完整或总数变化，请重新读取")
        for task in page["items"]:
            task_id = integer(task["id"])
            if task_id in seen:
                raise ValueError(f"任务 {task_id} 重复，请重新读取")
            seen.add(task_id)
            yield task
    if len(seen) != total:
        raise ValueError("实际任务数与总数不符")


def review_checks(plan, delivery, stage, project, regular, review, complete):
    blockers = []
    if not complete:
        blockers.append("常规任务为空、未完成或存在未分类任务")
    if not plan:
        return blockers + ["缺少阶段计划与任务映射，仅供看板分组"]
    if (not isinstance(plan.get("number"), str) or not plan["number"].strip()
            or plan.get("stage") != stage or integer(plan.get("pm_id")) != project):
        raise ValueError("请核实计划编号、阶段与所属项目")
    review_id = plan.get("review_task_id")
    if len(review) != 1 or review[0]["id"] != review_id:
        blockers.append("需核实唯一评审任务 ID、所属项目及阶段标签")
    elif review[0]["column"] != "待办":
        blockers.append("评审任务已离开待办，核对原评审进度")

    mapping = plan.get("task_ids", {})
    if not isinstance(mapping, dict) or any(not key or key != key.strip() for key in mapping):
        raise ValueError("请提供计划内常规任务编号与 ID 对象")
    planned = {integer(i) for i in mapping.values()}
    if len(planned) != len(mapping) or review_id in planned:
        blockers.append("任务 ID 重复或与评审任务冲突")
    if not planned or regular != planned:
        blockers.append("计划与看板的常规任务范围不一致")
    delivered = delivery.get("delivered_ids", [])
    if not isinstance(delivered, list):
        raise ValueError("请提供已验收且交付完成的任务 ID 数组")
    verified = {integer(i) for i in delivered}
    if len(verified) != len(delivered) or verified != planned:
        blockers.append("逐项核实任务验收和交付记录")
    if delivery.get("project_status") != "研发中" or delivery.get("stage_status") not in ("进行中", "待评审"):
        blockers.append("先核实项目与阶段状态，保留已有进度")
    for key, label in (("scope_verified", "交付范围与计划覆盖"),
                       ("rules_verified", "阶段锁定规范"),
                       ("evidence_verified", "验收依据"),
                       ("review_verified", "唯一评审任务归属")):
        if delivery.get(key) is not True:
            blockers.append(f"{label}未核实")
    return blockers


def group(snapshot, stage, project, view):
    plan, delivery = {}, {}
    if isinstance(snapshot, dict) and "pages" in snapshot:
        plan = snapshot.get("plan", {})
        delivery = snapshot.get("delivery", {})
        if not isinstance(plan, dict) or not isinstance(delivery, dict):
            raise ValueError("计划与交付核实记录均应为对象")
        snapshot = snapshot["pages"]
    review_id = plan.get("review_task_id")
    if review_id is not None:
        integer(review_id)
    columns = {name: [] for name in COLUMNS}
    review, unclassified = [], []
    for task in tasks(snapshot):
        task_id = task["id"]
        if integer(task["project_id"]) != project:
            raise ValueError(f"任务 {task_id} 不属于当前项目")
        buckets = [b["title"] for b in task["buckets"] if integer(b["project_view_id"]) == view]
        if len(buckets) != 1 or buckets[0] not in columns:
            raise ValueError(f"请核实任务 {task_id} 在目标看板中的列")
        column = buckets[0]
        if task["done"] is not (column == "已完成"):
            raise ValueError(f"任务 {task_id} 完成状态与列不符")
        title = task["title"]
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"任务 {task_id} 缺少标题")
        item = dict(id=task_id, title=title, priority=integer(task["priority"], 0))
        stages = {LABELS[label["title"]] for label in task["labels"] or []
                  if label["title"] in LABELS}
        if len(stages) != 1:
            unclassified.append(dict(item, column=column))
        elif stage in stages:
            same_title = title.strip() == f"完成{STAGES[stage]}阶段评审"
            if task_id == review_id or (review_id is None and same_title):
                review.append(dict(item, column=column))
            elif same_title:
                # A second candidate needs reconciliation before any normal delivery.
                unclassified.append(dict(item, column=column))
            else:
                columns[column].append(item)

    for items in columns.values():
        items.sort(key=lambda item: (-item["priority"], item["id"]))
    complete = (bool(columns["已完成"]) and not any(columns[c] for c in COLUMNS[:-1])
                and not unclassified)
    regular = {item["id"] for items in columns.values() for item in items}
    blockers = review_checks(plan, delivery, stage, project, regular, review, complete)
    return dict(stage=stage, columns=columns, review=review,
                unclassified=unclassified, regular_complete=complete,
                can_offer_review=not blockers, review_blockers=blockers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    try:
        result = group(json.load(sys.stdin), args.stage, *project_ids())
        print(json.dumps(result, ensure_ascii=False))
    except (KeyError, TypeError, yaml.YAMLError):
        sys.exit("项目或任务字段缺失、格式不正确，请核对输入")
    except (ValueError, OSError) as error:
        sys.exit(f"无法核对看板：{error}")
