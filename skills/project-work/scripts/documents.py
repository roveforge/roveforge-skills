"""Cross-check a task's planned scope against the current Outline revisions.

The caller reads the actual material and supplies project-docs results. This
offline check neither runs a second quality rubric nor changes approval state.
"""

import json
import re
import sys
import uuid

STAGES = ("Concept", "PoC", "Design", "EVT", "DVT")


def present(value):
    return isinstance(value, str) and value.strip().upper() not in (
        "", "-", "—", "待定", "待核实", "未核实", "待补充", "待确认", "TODO", "TBD"
    )


def positive(value):
    return type(value) is int and value > 0


def check(data):
    if not isinstance(data, dict) or data.get("stage") not in STAGES:
        raise ValueError("需要当前阶段代号")
    scope = data.get("scope")
    if scope not in ("sections", "full"):
        raise ValueError("请区分约定章节 sections 与完整文档 full")
    required = data.get("required")
    documents = data.get("documents")
    if (not isinstance(required, list) or not required or not all(present(k) for k in required)
            or not isinstance(documents, list)):
        raise ValueError("需要不重复的计划内容代号和实际文档数组")
    expected = {key.strip().upper() for key in required}
    if len(expected) != len(required):
        raise ValueError("计划内容代号重复")
    if scope == "full" and data["stage"] == "Concept" and "PRD" in expected:
        expected.update(("RTM", "RISK"))

    blockers = []
    for key, label in (("docs_available", "project-docs 不可用或未核实"),
                       ("rules_verified", "阶段锁定规范未核实"),
                       ("evidence_verified", "原文、计划范围或关联证据未核实")):
        if data.get(key) is not True:
            blockers.append(label)
    seen, covered = set(), set()
    for doc in documents:
        if not isinstance(doc, dict):
            raise ValueError("请逐份提供文档记录")
        doc_id = doc.get("id")
        if not isinstance(doc_id, str) or str(uuid.UUID(doc_id)) != doc_id or doc_id in seen:
            raise ValueError("文档 ID 应为唯一的标准 Outline UUID，同页合并列出章节")
        seen.add(doc_id)
        if not positive(doc.get("revision")) or not present(doc.get("version")):
            raise ValueError(f"{doc_id} 缺少回读修订或候选版本")
        url = doc.get("url")
        if not isinstance(url, str) or not re.fullmatch(r"https://kb\.roveforge\.cn/doc/[^\s/?#]+(?:#[^\s]+)?", url):
            raise ValueError(f"{doc_id} 需要已核实的 Outline 文档链接")
        sections = doc.get("sections")
        if not isinstance(sections, dict) or not sections:
            raise ValueError(f"{doc_id} 缺少内容代号与章节")
        for key, location in sections.items():
            code = key.strip().upper()
            if code not in expected or not present(location):
                blockers.append(f"{doc_id} 核实 {code} 的计划范围和具体位置")
            covered.add(code)
        if not positive(doc.get("checked_revision")) or doc["checked_revision"] != doc["revision"]:
            blockers.append(f"{doc_id} 当前修订与审查记录不一致，先复查")
        if scope == "sections":
            if doc.get("sections_verified") is not True:
                blockers.append(f"{doc_id} 约定章节未复核通过")
        else:
            results = doc.get("quality")
            if (doc.get("full_text") is not True or not isinstance(results, list) or not results
                    or any(not isinstance(q, dict) or q.get("ready_for_acceptance") is not True
                           or q.get("blockers") != [] for q in results)):
                blockers.append(f"{doc_id} 全文或专用检查未通过，核对缺陷及复查记录")

    blockers.extend(f"缺少交付位置：{code}" for code in sorted(expected - covered))
    return {"scope": scope, "can_submit": not blockers, "blockers": blockers}


if __name__ == "__main__":
    try:
        print(json.dumps(check(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except ValueError as error:
        sys.exit(f"无法核对文档交付：{error}")
