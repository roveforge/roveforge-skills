"""Reconcile a single document's recorded checks. Does not grant approval."""

import argparse
import json
import sys

COMMON = ("完整性", "正确性", "一致性", "明确性", "可执行性",
          "可验证性", "可追溯性", "规范性", "时效性")
CONCEPT_PRD = ("PRD", "PRD-USER", "PRD-SCOPE", "PRD-AC", "PRD-POC", "RTM", "RISK")
CONDITIONAL = ("MRD", "UXD")
STAGES = ("Concept", "PoC", "Design", "EVT", "DVT")
# Full-document checks, conditional content, and the plan's unit of coverage.
MODULES = {
    "poc": (("POC", "POC-METHOD", "POC-DATA", "POC-DECISION"), ("TRR", "FEAS"), "假设"),
    "sdd": (("SAD", "SDD-FLOW", "SDD-LIMIT", "SDD-VERIFY"),
            ("HDS", "SDS", "FDS", "MDS", "DDS", "SEC"), "设计"),
    "icd": (("ICD", "ICD-FORMAT", "ICD-STATE", "ICD-COMPAT", "ICD-TEST"), (), "接口"),
    "tst": (("RTM",), (), "追溯"),
    "log": (("PLAN", "LOG-TASK", "RISK", "LOG-HISTORY"), ("ADR", "CR"), "任务"),
    "srr": (("SRR", "SRR-ENTRY", "SRR-EVIDENCE", "SRR-ISSUES", "SRR-DECISION",
             "SRR-BASELINE"), (), "条件"),
    "um": (("UM", "UM-START", "UM-RECOVER", "UM-VERIFY"), ("DEP",), "操作"),
}


def present(value):
    return isinstance(value, str) and bool(value.strip())


def evidence(value):
    # A status or placeholder by itself is not supporting material.
    return present(value) and value.strip().casefold() not in {
        "通过", "未通过", "未核实", "待修改", "待复查", "待补充", "待验证",
        "待确认", "待定", "待核实", "不适用", "无", "-", "—", "–", "todo", "tbd", "n/a",
    }


def scope_checks(data, field, prefixes):
    """Expand identifiers independently supplied from the confirmed plan."""
    ids = data.get(field)
    if not isinstance(ids, list) or not ids:
        raise ValueError(f"需要非空的范围编号数组 {field}")
    seen = set()
    for key in ids:
        if not evidence(key) or key.strip() in seen:
            raise ValueError(f"{field} 中的编号无效或重复")
        key = key.strip()
        seen.add(key)
        for prefix in prefixes:
            yield f"{prefix}/{key}"


def profile(data, concept_prd, module):
    if "requirements" in data and not concept_prd:
        raise ValueError("核对首版需求编号时请使用 --concept-prd")
    if "items" in data and not module:
        raise ValueError("核对模块范围时请使用 --module")
    if concept_prd:
        if module or data.get("stage", "Concept") != "Concept":
            raise ValueError("--concept-prd 仅适用于 Concept PRD")
        return CONCEPT_PRD, CONDITIONAL, ("需求", "追溯")
    if not module:
        return (), (), ()
    stage = data.get("stage")
    if stage not in STAGES:
        raise ValueError("请提供阶段代号 stage")
    fixed, conditional, prefix = MODULES[module]
    if module == "tst":
        if stage in ("Design", "EVT", "DVT"):
            fixed += ("TP", "TC")
        if stage in ("EVT", "DVT"):
            fixed += (stage, "TST-RUN", "TST-DEFECT")
    return fixed, conditional, (prefix,)


def assess(data, *, concept_prd=False, module=None):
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

    fixed, conditional, prefixes = profile(data, concept_prd, module)
    required.update(fixed)
    if prefixes:
        field = "requirements" if concept_prd else "items"
        scoped = set(scope_checks(data, field, prefixes))
        required.update(scoped)
        markers = tuple(f"{prefix}/" for prefix in prefixes)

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
        if prefixes and key.startswith(markers) and key not in scoped:
            scope = "首版需求" if concept_prd else "计划"
            blockers.append(f"超出已核实的{scope}范围：{key}")
        if key in conditional and key not in required and result == "通过":
            blockers.append(f"{key} 已适用，须纳入 required")
    # Exclusions need a recorded decision, but do not have to pass.
    expected = required.union(conditional)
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--concept-prd", action="store_true", help="复核完整的 Concept PRD 记录")
    mode.add_argument("--module", choices=sorted(MODULES), help="按模块、阶段和已确认范围核对记录")
    args = parser.parse_args()
    try:
        result = assess(json.load(sys.stdin), concept_prd=args.concept_prd, module=args.module)
        print(json.dumps(result, ensure_ascii=False))
    except ValueError as error:
        sys.exit(f"无法核对检查记录：{error}")
