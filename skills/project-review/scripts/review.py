"""Read-only cross-checks for starting a review and presenting owner decisions."""

import json
import re
import sys
import uuid

STAGES = {"Concept": "产品定义", "PoC": "概念验证", "Design": "系统设计",
          "EVT": "工程验证", "DVT": "设计验证"}
COLUMNS = ("待办", "进行中", "待验收", "已完成")
STAGE_CONTENT = {"Concept": {"PRD", "RTM", "RISK"}, "PoC": {"POC"},
                 "Design": {"SAD", "TP", "TC"}, "EVT": {"EVT"}, "DVT": {"DVT", "RTM", "UM"}}


def positive(value):
    return type(value) is int and value > 0


def present(value):
    return isinstance(value, str) and value.strip().upper() not in (
        "", "待确认", "待核实", "未核实", "待补充", "待定", "-", "—", "TODO", "TBD", "N/A", "无"
    )


def fields(record, *keys):
    return isinstance(record, dict) and all(present(record.get(k)) for k in keys)


def document_id(value):
    return isinstance(value, str) and str(uuid.UUID(value)) == value


def outline_url(value):
    return isinstance(value, str) and bool(re.fullmatch(r"https://kb\.roveforge\.cn/doc/[^\s/?#]+(?:#[^\s]+)?", value))


def rows(data, key):
    items = data[key]
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError(f"{key} 需要对象数组")
    return items


def ids(values):
    if not isinstance(values, list) or not all(positive(i) for i in values) or len(set(values)) != len(values):
        raise ValueError("任务 ID 必须是互不重复的正整数")
    return set(values)


def entry(data):
    plan, board, delivery = data["plan"], data["board"], data["delivery"]
    if (plan["stage"] not in STAGES or not positive(plan["pm_id"]) or not fields(plan, "number")
            or board["stage"] != plan["stage"] or not isinstance(plan["task_ids"], dict)
            or not all(present(key) and key == key.strip() for key in plan["task_ids"])):
        raise ValueError("请核实项目、阶段、计划编号和任务映射")
    blockers = []
    for key, label in (("identity_verified", "项目及平台归属"), ("pages_verified", "完整分页"),
                       ("scope_verified", "原计划及交付范围"), ("rules_verified", "锁定规范"),
                       ("evidence_verified", "验收依据"), ("review_verified", "唯一评审任务")):
        if delivery.get(key) is not True:
            blockers.append(f"{label}未核实")
    columns = board["columns"]
    if (set(columns) != set(COLUMNS) or board["unclassified"] != [] or board.get("regular_complete", True) is not True
            or any(columns[c] != [] for c in COLUMNS[:-1])):
        blockers.append("存在未完成、未分类任务或看板列异常")
    done = ids([t["id"] for t in rows(columns, "已完成")])
    planned = ids(list(plan["task_ids"].values()))
    if not planned or planned != done or planned != ids(delivery["delivered_ids"]):
        blockers.append("常规任务缺失或验收交付未全部核实")
    review = rows(board, "review")
    rid = plan.get("review_task_id")
    if (not positive(rid) or rid in planned or len(review) != 1
            or not positive(review[0]["id"]) or review[0]["id"] != rid):
        blockers.append("评审任务缺失、重复或与计划不符")
    column = review[0]["column"] if len(review) == 1 else None
    status = delivery["stage_status"]
    if delivery["project_status"] != "研发中":
        blockers.append("先核实项目状态")
    if status in ("进行中", "待评审") and column == "待办":
        if board.get("can_offer_review", True) is not True:
            blockers.append("看板交接检查尚未通过")
        action = "等待确认开始评审"
    elif (status, column) in (("评审中", "进行中"), ("待验收", "待验收")):
        action = "沿用原评审"
    else:
        blockers.append("核对原评审进度、整改或暂缓记录，禁止重复启动")
        action = "只读核对"
    return ("只读核对" if blockers else action), blockers


def check_documents(data, stage, blockers):
    required = data["required"]
    if (not isinstance(required, list) or not required or not all(present(k) for k in required)
            or len(set(required)) != len(required)):
        raise ValueError("请按计划列出到期的内容代号")
    expected = set(required) | {"SRR"}
    missing = STAGE_CONTENT[stage] - expected
    if missing:
        blockers.append("核实阶段必需内容 " + "、".join(sorted(missing)))
    seen, covered = set(), set()
    for doc in rows(data, "documents"):
        if not document_id(doc["id"]) or doc["id"] in seen:
            raise ValueError("同一文档按实际 UUID 合并记录")
        seen.add(doc["id"])
        sections = doc["sections"]
        if not isinstance(sections, dict) or not sections or not all(map(present, sections.values())):
            raise ValueError("请列明实际章节或子文档位置")
        if "SRR" in sections and (len(sections) != 1 or "SRR" in covered):
            raise ValueError("本轮 SRR 必须单列且唯一")
        covered.update(sections)
        quality = rows(doc, "quality")
        if (not fields(doc, "version") or not outline_url(doc["url"]) or not positive(doc["revision"])
                or not positive(doc["checked_revision"]) or doc["revision"] != doc["checked_revision"]
                or doc.get("full_text") is not True or not quality
                or any(q.get("ready_for_acceptance") is not True or q.get("blockers") != [] for q in quality)):
            blockers.append(f"{doc['id']} 全文、修订或质量复查未通过")
    if covered != expected:
        blockers.append("核对缺失或范围外内容 " + "、".join(sorted(expected ^ covered)))


def assess(data, stage):
    blockers = []
    if data.get("cross_checked") is not True or data.get("scope_unchanged") is not True:
        blockers.append("需核实跨文档证据、实际版本与批准范围")
    check_documents(data, stage, blockers)
    conditions, results = data["conditions"], data["results"]
    if not isinstance(conditions, dict) or not isinstance(results, dict):
        raise ValueError("需要按原条件编号列出预期和复核结果")
    if not conditions or conditions.keys() != results.keys():
        blockers.append("验收条件为空或未一一核实")
    for key, expected in conditions.items():
        item = results.get(key)
        if (not present(key) or not present(expected) or not fields(item, "actual", "evidence")
                or item.get("result") != "通过"):
            blockers.append(f"条件 {key} 未通过或证据不足")
    for issue in rows(data, "issues"):
        if (not fields(issue, "detail", "fix", "recheck") or issue.get("recheck_result") != "通过"):
            blockers.append("存在尚未整改或复验通过的问题")
    risks = rows(data, "risks")
    seen = set()
    for risk in risks:
        if (not fields(risk, "id", "source", "owner", "action", "target", "deadline", "close", "tracking")
                or str(risk.get("level", "")).strip().upper() in ("P0", "P1", "P2", "P3")
                or risk.get("nonblocking") is not True or risk["id"] in seen):
            blockers.append("风险尚未核实为非阻塞或缺少唯一承接记录")
        else:
            seen.add(risk["id"])
    return blockers, bool(risks)


def review(data):
    action, blockers = entry(data)
    options = []
    if action == "沿用原评审" and "assessment" in data:
        blockers, risks = assess(data["assessment"], data["plan"]["stage"])
        options = ["不通过", "暂缓"]
        if not blockers:
            options.insert(0, "有条件通过" if risks else "通过")
    return {"action": action, "blockers": blockers, "owner_options": options}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("输入有重复字段或编号")
    return result


def run(check):
    try:
        result = check(json.load(sys.stdin, object_pairs_hook=unique_object))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (TypeError, KeyError, AttributeError):
        sys.exit("请核对输入字段和格式")
    except ValueError as error:
        sys.exit(f"无法核对记录：{error}")


if __name__ == "__main__":
    run(review)
