"""Fingerprint the exact Markdown returned by Outline. No network or file writes."""

import hashlib
import json
import re
import sys
import uuid

FORMAT = "outline-markdown-utf8-v1"


def fingerprint(document):
    if not isinstance(document, dict):
        raise ValueError("需要文档对象")
    doc_id = document.get("id")
    revision = document.get("revision")
    body = document.get("text")
    if not isinstance(doc_id, str) or str(uuid.UUID(doc_id)) != doc_id:
        raise ValueError("需要 Outline 文档的标准 UUID")
    if type(revision) is not int or revision < 1:
        raise ValueError("修订号必须是正整数")
    if not isinstance(body, str) or not body.strip():
        raise ValueError("缺少 Markdown 全文")
    return {"id": doc_id, "revision": revision, "format": FORMAT,
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest()}


def compare(current, reference):
    if not isinstance(reference, dict) or reference.get("id") != current["id"]:
        raise ValueError("基线文档 ID 不匹配")
    if reference.get("format") != FORMAT:
        raise ValueError("基线校验范围或格式不匹配")
    revision = reference.get("revision")
    if type(revision) is not int or revision < 1:
        raise ValueError("基线修订号无效")
    digest = reference.get("sha256")
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("基线 SHA-256 无效")
    if current["sha256"] != digest:
        return "正文不同"
    return "一致" if current["revision"] == revision else "正文相同，修订号不同"


def main():
    try:
        data = json.load(sys.stdin)
        result = fingerprint(data)
        if "baseline" in data:
            result["comparison"] = compare(result, data["baseline"])
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, UnicodeError) as error:
        sys.exit(f"无法校验正文：{error}")


if __name__ == "__main__":
    main()
