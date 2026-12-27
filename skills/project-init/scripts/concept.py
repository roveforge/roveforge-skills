"""Build the initial Concept record and reconcile verified Vikunja identities offline."""

import re
from urllib.parse import urlsplit

TITLE = "01 · Concept 产品定义阶段计划"
LOG = "06 · 研发管理记录"
TASKS = {
    "T1": ("明确产品定位与目标用户", "立项计划确认",
           "PRD 的定位与用户章节", "说明为谁解决什么问题，给出典型场景、来源和成功结果。仅验收本章。"),
    "T2": ("梳理核心需求与产品边界", "T1 验收",
           "PRD 的核心需求与范围章节", "列明首版必做、暂缓、排除项及依据，核对依赖和限制。仅验收本章。"),
    "T3": ("编写产品需求规格说明书（PRD）", "T1、T2 验收",
           "完整 PRD、初始 RTM 和 RISK",
           "逐条核实需求判据、追溯、风险及实际章节链接。全文复查通过，负责人验收后转待批准。"),
    "RV": ("完成产品定义阶段评审", "T1 至 T3 验收，产品特有条件已确认",
           "07 · 阶段评审 → Concept 的 SRR",
           "核实交付物与证据，记录负责人结论、遗留事项、责任及复查安排。阶段获批后首次批准的文档才定为 V1.0。"),
}


def single_line(value, field):
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1:
        raise ValueError(f"{field} 应为单行非空文本")
    return value.strip()


def rules_text(rules, installed, confirmed):
    if not isinstance(rules, dict):
        raise ValueError("rules 应为规范来源对象")
    version = single_line(rules["version"], "规范版本") if "version" in rules else "版本待核实"
    commit = rules.get("commit")
    if "commit" in rules and (not isinstance(commit, str) or not re.fullmatch("[0-9a-f]{40}", commit)
                              or commit == "0" * 40):
        raise ValueError("规范来源需要固定的完整 Git 提交 ID")
    if rules.get("verified") is not True or not commit or "version" not in rules or (confirmed and not installed):
        return (f"未锁定 · {version} · {commit or '来源待核实'}。"
                "核实规范和 project-docs 前暂停正式文档验收及依赖该结论的批准。")
    state = "已锁定" if confirmed else "拟锁定"
    url = f"https://github.com/roveforge/roveforge-skills/tree/{commit}/skills/project-docs/references"
    return f"{state} · {version} · [固定修订 {commit}]({url}) · common/、prd/、log/、srr/"


def valid_id(value):
    return type(value) is int and value > 0


def reconcile(snapshot, project_id, stage, number):
    """Match the plan's saved IDs against all candidate tasks, never titles or columns."""
    if not isinstance(snapshot, dict) or snapshot.get("complete") is not True or not project_id:
        raise ValueError("先核实项目并完整回查任务和计划映射")
    mapped, tasks = snapshot.get("mapped"), snapshot.get("tasks")
    if not isinstance(mapped, dict) or not isinstance(tasks, list):
        raise ValueError("需要原计划 mapped 和完整候选 tasks")
    if not mapped.keys() <= TASKS.keys() or not all(valid_id(i) for i in mapped.values()):
        raise ValueError("请核对原计划任务编号和 ID")
    found = {}
    for task in tasks:
        if (not isinstance(task, dict) or not valid_id(task.get("id"))
                or not valid_id(task.get("pm_id")) or task["pm_id"] != project_id
                or task.get("stage") != stage or task.get("plan") != number):
            raise ValueError("请核对候选任务的 ID、项目、阶段和计划归属")
        key, task_id = task.get("key"), task["id"]
        if (not isinstance(key, str) or key not in TASKS or key in found
                or task_id in found.values() or mapped.get(key, task_id) != task_id):
            raise ValueError("任务编号或 ID 重复、未知或与计划冲突")
        found[key] = task_id
    if not mapped.keys() <= found.keys():
        raise ValueError("原计划任务 ID 未全部回查，禁止补建")
    return found


def initial_log(data, number, tasks):
    decisions = data.get("applicability", {})
    if not isinstance(decisions, dict) or not decisions.keys() <= {"MRD", "UXD"}:
        raise ValueError("请分别核对 MRD 和 UXD 的适用依据")
    conditions = []
    for code, title in (("MRD", "市场需求分析"), ("UXD", "用户体验与交互设计")):
        reason = single_line(decisions.get(code, "待负责人确认适用性与依据"), code)
        conditions.append(f"- {code} {title}　{reason}")
    criteria = single_line(data.get("criteria", "首版边界、关键性能指标及验证环境待负责人决定"), "criteria")
    confirmation = single_line(data.get("confirmation", "预览待确认"), "confirmation")
    confirmed = "confirmation" in data
    status = "已确认" if confirmed else "待确认"
    rules = rules_text(data.get("rules", {}), "project-docs" in data.get("installed", []), confirmed)
    conditional_content = "\n".join(conditions)
    section = f"""### {TITLE}

**计划编号**　{number}　**计划状态**　{status}　**负责人**　{data['owner']}　**确认依据**　{confirmation}

**文档验收规范**　{rules}

#### 目标与范围

- 产品目标　{data['goal']}
- 目标用户　{data['audience']}
- 初步范围　{data['scope']}
- 本阶段明确定位、典型场景、首版需求与边界，列出风险和 PoC 验证问题。首次立项无上阶段承接事项。

#### 交付位置与验收条件

- PRD　01 · 产品需求规格说明书。区分必做、暂缓和排除项。逐条明确核心需求与关键性能的条件、判据、单位和验证方法。
- RTM　PRD → 初始需求追溯矩阵。需求编号、来源、判据和计划验证方法双向可查。
- RISK　PRD → 初始风险记录。明确触发、影响、责任人、措施、验证节点和关闭条件。无已识别风险时保留核查范围和依据。
{conditional_content}
- SRR　评审时形成 07 · 阶段评审 → Concept，核对交付范围、评审依据、决定与遗留事项。

条件项适用时随 PRD 交付，排除须有依据。交付时按代号回填实际章节或子文档链接、ID 和修订号。

**产品特有条件**　{criteria}。正式评审前由负责人确认。

**文档验收**　按锁定规范核对全文、通用九项、适用清单和原始证据，P0～P3 全部清零并复查通过后才能提交文档验收。

#### 常规任务

{tasks['T1']}

{tasks['T2']}

{tasks['T3']}

#### 唯一评审任务

{tasks['RV']}"""
    product = f"[{data['name']}]({data['outline_url']})" if "outline_url" in data else data["name"]
    text = f"""**产品**　{product}　**编号**　LOG-001　**版本**　V0.1　**状态**　草稿

**阶段**　Concept　**负责人**　{data['owner']}　**创建日期**　{data['date']}　**更新日期**　{data['date']}

## 阶段计划

{section}

## 修订记录

- V0.1 · {data['date']}　建立 {number}，{confirmation}。"""
    return {"title": LOG, "text": text, "publish": True}, section


def concept(data, stage, plan_url, existing):
    number = single_line(data.get("plan_number", None if plan_url else "P-01"), "plan_number")
    if plan_url and (not re.fullmatch(r"/doc/[^/]+", urlsplit(plan_url).path) or plan_url == data.get("outline_url")):
        raise ValueError("需要阶段计划的实际 Outline 文档或章节链接")
    index = f"[{TITLE}]({plan_url})" if plan_url else TITLE
    mapping = {}
    if "task_snapshot" in data:
        mapping = reconcile(data["task_snapshot"], data.get("pm_id"), stage, number)
    needs_lookup = existing and "task_snapshot" not in data
    pending, lines = [], {}
    for key, (title, dependency, deliverable, criteria) in TASKS.items():
        kind = "评审任务 ID" if key == "RV" else "任务 ID"
        detail = f"前置　{dependency}。交付　{deliverable}。验收　{criteria}"
        state = mapping.get(key, "待核实" if needs_lookup else "待建")
        lines[key] = f"- **{key} · {title}**　{kind}　{state}。{detail}"
        if key not in mapping and not needs_lookup:
            pending.append({"title": title, "label": stage, "column": "待办",
                            "description": f"计划 {number} · 任务 {key} · {index}\n\n{detail}"})
    result = {"number": number, "index": index, "task_ids": {k: v for k, v in mapping.items() if k != "RV"},
              "review_task_id": mapping.get("RV"), "needs_lookup": needs_lookup}
    if not plan_url:
        result["log"], result["section"] = initial_log(data, number, lines)
    return result, pending
