"""Reconcile a single document's recorded checks. Does not grant approval."""

import json
import sys

COMMON = ("完整性", "正确性", "一致性", "明确性", "可执行性",
          "可验证性", "可追溯性", "规范性", "时效性")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def evidence(value):
    # A status or placeholder by itself is not supporting material.
    return present(value) and value.strip().casefold() not in {
        "通过", "未通过", "未核实", "待修改", "待复查", "待补充", "待验证",
        "不适用", "无", "-", "todo", "tbd", "n/a",
    }


def assess(data):
    if not isinstance(data, dict) or not all(isinstance(data.get(k), list)
                                             for k in ("required", "checks", "issues")):
        raise ValueError("需要 required、checks 和 issues 数组")
    blockers = []
    if data.get("full_text") is not True:
        blockers.append("未核实全文")
    if data.get("rules_verified") is not True:
        blockers.append("未核实适用规范")
    if not data["required"]:
        blockers.append("缺少阶段及专用必需项")

    required = set(COMMON)
    for key in data["required"]:
        if not present(key) or key.strip() in required:
            raise ValueError("必需项 ID 为空或重复")
        required.add(key.strip())

    seen = set()
    for item in data["checks"]:
        if not isinstance(item, dict) or not present(item.get("id")):
            raise ValueError("缺少检查项 ID")
        key = item["id"].strip()
        if key in seen:
            raise ValueError(f"检查项重复：{key}")
        seen.add(key)
        result = item.get("result")
        if result not in ("通过", "未通过", "未核实", "不适用"):
            raise ValueError(f"检查结果无效：{key}")
        if not evidence(item.get("evidence")):
            blockers.append(f"{key} 缺少依据")
        if result != "通过" and not (result == "不适用" and key not in required):
            blockers.append(f"{key} {result}")
    blockers.extend(f"缺少检查记录：{key}" for key in sorted(required - seen))

    for issue in data["issues"]:
        if not isinstance(issue, dict) or not present(issue.get("detail")):
            raise ValueError("缺少问题说明")
        level = issue.get("level")
        if level == "优化建议":
            continue
        if level not in ("P0", "P1", "P2", "P3"):
            raise ValueError("缺陷级别无效")
        if (issue.get("recheck_result") != "通过"
                or not all(evidence(issue.get(k)) for k in ("fix", "recheck"))):
            blockers.append(f"{level} 待整改或复查：{issue['detail']}")
    return {"ready_for_acceptance": not blockers, "blockers": blockers}


if __name__ == "__main__":
    try:
        print(json.dumps(assess(json.load(sys.stdin)), ensure_ascii=False))
    except ValueError as error:
        sys.exit(f"无法核对检查记录：{error}")
