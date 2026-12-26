"""Group a complete Vikunja tasks_list snapshot without changing any project data."""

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


def group(snapshot, stage, project, view):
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
            if title.strip() == f"完成{STAGES[stage]}阶段评审":
                review.append(dict(item, column=column))
            else:
                columns[column].append(item)

    for items in columns.values():
        items.sort(key=lambda item: (-item["priority"], item["id"]))
    complete = (bool(columns["已完成"]) and not any(columns[c] for c in COLUMNS[:-1])
                and not unclassified)
    return dict(stage=stage, columns=columns, review=review,
                unclassified=unclassified, regular_complete=complete)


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
