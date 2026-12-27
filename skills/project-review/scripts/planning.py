"""Propose only missing tasks for a confirmed next stage. Never write or start work."""

from review import STAGES, fields, ids, outline_url, positive, present, rows, run


def task_specs(plan, title):
    specs = {}
    for item in rows(plan, "tasks"):
        key = item["key"]
        if (not fields(item, "key", "title", "deliverable", "criteria") or key.strip() != key
                or key == "RV" or key in specs or item["title"].strip() == title
                or not isinstance(item["depends"], list) or not all(map(present, item["depends"]))):
            raise ValueError("请核实常规任务编号、标题、交付物、判据和依赖，保留 RV 给唯一评审任务")
        specs[key] = item
    if not specs:
        raise ValueError("下一阶段需要常规任务")
    ready = set()
    while len(ready) < len(specs):
        available = {k for k, t in specs.items() if set(t["depends"]) <= ready}
        if not available - ready:
            raise ValueError("任务有循环或未知依赖")
        ready.update(available)
    specs["RV"] = dict(title=title, depends=list(specs), deliverable="阶段评审报告（SRR）",
                       criteria="核实所有到期交付物、负责人结论、遗留事项和批准基线")
    return specs


def reconcile(plan, snapshot, label, specs):
    if snapshot.get("complete") is not True:
        raise ValueError("先核对所有任务页及原映射")
    mapped = dict(plan["task_ids"])
    if plan.get("review_task_id") is not None:
        mapped["RV"] = plan["review_task_id"]
    if "RV" in plan["task_ids"] or not mapped.keys() <= specs.keys():
        raise ValueError("常规任务映射异常，评审 ID 必须单列")
    ids(list(mapped.values()))
    found = {}
    for task in rows(snapshot, "tasks"):
        key = task["key"]
        if (not positive(task["pm_id"]) or task["pm_id"] != plan["pm_id"]
                or task["stage"] != label or task["plan"] != plan["number"]
                or key not in specs or key in found or not positive(task["id"])):
            raise ValueError("候选任务重复或与项目、阶段、计划不符")
        found[key] = task["id"]
    ids(list(found.values()))
    if not mapped.items() <= found.items():
        raise ValueError("已有映射与回读任务冲突，禁止补建")
    return mapped, found


def planning(data):
    stages = list(STAGES)
    current = data["current"]
    index = stages.index(current) + 1
    result = {"pending": [], "can_switch": False}
    if data.get("archive_verified") is not True:
        return dict(result, action="核对批准与归档，保留当前阶段")
    if current == "DVT":
        return dict(result, action="核实最终交付、基线和遗留事项，研发收尾")
    target = stages[index]
    result["next_stage"] = target
    if data.get("plan_confirmed") is not True:
        return dict(result, action="待规划，等待负责人确认整体计划")
    plan = data["plan"]
    if (plan["stage"] != target or not positive(plan["pm_id"]) or not fields(plan, "number")
            or not outline_url(plan["url"])
            or not isinstance(plan["task_ids"], dict) or plan.get("rules_verified") is not True
            or plan.get("carryover_verified") is not True):
        raise ValueError("核实相邻阶段、计划入口、任务映射、锁定规范及承接清单")
    label = f"{index + 1:02} · {target} {STAGES[target]}"
    specs = task_specs(plan, f"完成{STAGES[target]}阶段评审")
    mapped, found = reconcile(plan, data["task_snapshot"], label, specs)
    for key, item in specs.items():
        if key in found:
            continue
        dependency = "、".join(item["depends"]) or "计划已确认"
        description = (f"计划 {plan['number']} · 任务 {key} · {plan['url']}\n\n"
                       f"前置　{dependency}。交付　{item['deliverable']}。验收　{item['criteria']}")
        result["pending"].append(dict(key=key, title=item["title"], description=description,
                                      label=label, column="待办"))
    result["task_ids"] = {k: v for k, v in found.items() if k != "RV"}
    result["review_task_id"] = found.get("RV")
    result["backfill"] = [key for key in found if key not in mapped]
    result["can_switch"] = mapped.keys() == specs.keys() and data.get("readback_verified") is True
    result["action"] = "可同步阶段，首项任务仍待用户选择" if result["can_switch"] else "补齐并复核建项和计划映射"
    return result


if __name__ == "__main__":
    run(planning)
