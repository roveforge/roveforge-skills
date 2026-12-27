"""Reconcile a single document's recorded checks. Does not grant approval."""

import argparse
import json
import sys

COMMON = ("完整性", "正确性", "一致性", "明确性", "可执行性",
          "可验证性", "可追溯性", "规范性", "时效性")
CONCEPT_PRD = ("PRD", "PRD-USER", "PRD-SCOPE", "PRD-AC", "PRD-POC", "RTM", "RISK")
CONDITIONAL = ("MRD", "UXD")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def evidence(value):
    # A status or placeholder by itself is not supporting material.
    return present(value) and value.strip().casefold() not in {
        "通过", "未通过", "未核实", "待修改", "待复查", "待补充", "待验证",
        "待确认", "待定", "待核实", "不适用", "无", "-", "—", "–", "todo", "tbd", "n/a",
    }


def requirement_checks(data):
    """Expand the independently confirmed scope into paired review records."""
    ids = data.get("requirements")
    if not isinstance(ids, list) or not ids:
        raise ValueError("需要非空的首版需求编号数组 requirements")
    seen = set()
    for key in ids:
        if not evidence(key) or key.strip() in seen:
            raise ValueError("首版需求编号无效或重复")
        key = key.strip()
        seen.add(key)
        yield f"需求/{key}"
        yield f"追溯/{key}"


def assess(data, *, concept_prd=False):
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

    pairs = set()
    if concept_prd:
        pairs.update(requirement_checks(data))
        required.update(CONCEPT_PRD)
        required.update(pairs)
    elif "requirements" in data:
        raise ValueError("核对首版需求编号时请使用 --concept-prd")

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
        if concept_prd:
            if key.startswith(("需求/", "追溯/")) and key not in pairs:
                blockers.append(f"超出已核实的首版需求范围：{key}")
            if key in CONDITIONAL and key not in required and result == "通过":
                blockers.append(f"{key} 已适用，须纳入 required")
    # Exclusions need a recorded decision, but do not have to pass.
    expected = required.union(CONDITIONAL) if concept_prd else required
    blockers.extend(f"缺少检查记录：{key}" for key in sorted(expected - seen))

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
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--concept-prd", action="store_true", help="复核完整的 Concept PRD 记录")
    args = parser.parse_args()
    try:
        result = assess(json.load(sys.stdin), concept_prd=args.concept_prd)
        print(json.dumps(result, ensure_ascii=False))
    except ValueError as error:
        sys.exit(f"无法核对检查记录：{error}")
