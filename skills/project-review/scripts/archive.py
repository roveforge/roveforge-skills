"""Compare final Outline fingerprints to SRR rows and the original review task."""

import re
from datetime import date

from review import STAGES, document_id, fields, positive, rows, run


def fingerprint(record):
    if (not document_id(record["id"]) or not positive(record["revision"])
            or record["format"] != "outline-markdown-utf8-v1"
            or not re.fullmatch("[0-9a-f]{64}", record["sha256"])):
        raise ValueError("请使用完整正文对应的 ID、修订号、格式和 SHA-256")
    return (record["revision"], record["format"], record["sha256"])


def index(records):
    result = {}
    for row in records:
        key = row["id"]
        if key in result:
            raise ValueError("本轮同一文档的批准基线只能登记一次")
        result[key] = fingerprint(row)
    return result


def archive(data):
    decision = data.get("decision")
    if decision not in ("通过", "有条件通过") or data.get("approval_verified") is not True:
        return {"can_close": False, "blockers": ["未核实负责人对本阶段的明确批准"]}
    if (data["stage"] not in STAGES or not positive(data["review_task_id"])
            or not positive(data["round"]) or not fields(data, "approver", "scope", "date")
            or date.fromisoformat(data["date"]).isoformat() != data["date"]):
        raise ValueError("核实阶段、轮次、评审任务、批准人、范围与日期")
    blockers = []
    if data.get("metadata_verified") is not True or data.get("scope_unchanged") is not True:
        blockers.append("逐份核实批准信息、范围、正式版本及最新正文")
    if decision == "有条件通过" and data.get("carryover_verified") is not True:
        blockers.append("补核负责人接受的风险、承接清单及跟踪入口")

    expected = index(rows(data, "documents"))
    saved = index(rows(data, "registered"))
    report = data["report"]
    final = fingerprint(report)
    if not expected or report["id"] in expected or report["id"] in saved:
        raise ValueError("其他交付物不能为空，SRR 自身基线只能登记在原评审任务")
    missing = sorted(expected.keys() - saved.keys())
    if missing:
        blockers.append("报告中尚缺交付物基线")
    for key, value in saved.items():
        if expected.get(key) != value:
            blockers.append(f"{key} 基线有差异，先回查原修订与批准范围")

    task = data.get("task_record")
    if task is None:
        blockers.append("原评审任务尚缺报告基线")
    elif (not positive(task["review_task_id"]) or not positive(task["round"])
          or any(task[k] != data[k] for k in ("stage", "review_task_id", "round", "decision", "approver", "date"))
          or task["id"] != report["id"] or fingerprint(task) != final):
        blockers.append("原评审任务与最终报告或批准记录不一致")
    return {"can_close": not blockers, "missing_document_ids": missing, "blockers": blockers}


if __name__ == "__main__":
    run(archive)
