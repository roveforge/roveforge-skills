import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


DOCS = Path(__file__).resolve().parents[1] / "skills/project-docs"
DIMENSIONS = "完整性 正确性 一致性 明确性 可执行性 可验证性 可追溯性 规范性 时效性".split()
DOCUMENT = {"id": "bd2d4f04-546e-4a26-bbee-b1c752c4f1c1",
            "revision": 6, "text": "  设备验证\r\n\r\n- [ ] 无屏运行\n"}


def prd_example():
    text = (DOCS / "references/prd/examples.md").read_text(encoding="utf-8")
    return json.loads(text.split("```json\n", 1)[1].split("\n```", 1)[0])


def checklist(*items):
    required = list(items) or ["PRD-1"]
    return dict(full_text=True, rules_verified=True, required=required, issues=[],
                checks=[dict(id=k, result="通过", evidence="第 2 节实测记录")
                        for k in DIMENSIONS + required])


class ProjectDocs(unittest.TestCase):
    def test_core_documents_preserve_content_and_applicability(self):
        expected = [
            ("01 · 产品需求规格说明书", "PRD", ["PRD"], ["MRD", "UXD"]),
            ("02 · 技术研究与验证报告", "POC", ["POC"], ["TRR", "FEAS"]),
            ("03 · 系统设计说明书", "SDD", ["SAD"], ["HDS", "SDS", "FDS", "MDS", "DDS", "SEC"]),
            ("04 · 接口与协议规范", "ICD", [], ["ICD"]),
            ("05 · 测试与验证", "TST", ["TP", "TC", "EVT", "DVT", "RTM"], []),
            ("06 · 研发管理记录", "LOG", ["RISK"], ["ADR", "CR"]),
            ("07 · 阶段评审", "SRR", ["SRR"], []),
            ("08 · 产品使用与维护手册", "UM", ["UM"], ["DEP"]),
        ]

        def codes(cell):
            return [] if cell == "—" else [item.split()[0] for item in cell.split("、")]

        spec = (DOCS / "references/common/standards.md").read_text(encoding="utf-8")
        rows = []
        for line in spec.splitlines():
            if line.startswith("|") and line.lstrip("| ")[:1].isdigit():
                title, core, required, conditional = [c.strip() for c in line.strip("|").split("|")]
                rows.append((title, core, codes(required), codes(conditional)))
        self.assertEqual(rows, expected)

    def run_tool(self, script, payload, invalid=False, *, args=()):
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [sys.executable, "-B", str(DOCS / "scripts" / script), *args],
                cwd=cwd, input=json.dumps(payload, ensure_ascii=False), text=True,
                capture_output=True, timeout=10)
            self.assertEqual(list(Path(cwd).iterdir()), [])
        self.assertNotIn("Traceback", result.stderr)
        if invalid:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_fingerprint_scope(self):
        result = self.run_tool("baseline.py", dict(DOCUMENT, title="设备"))
        self.assertEqual(result, {"id": DOCUMENT["id"], "revision": 6,
                                  "format": "outline-markdown-utf8-v1",
                                  "sha256": hashlib.sha256(DOCUMENT["text"].encode()).hexdigest()})
        self.assertEqual(result, self.run_tool("baseline.py", DOCUMENT))

    def test_revision_and_content_are_independent(self):
        ref = self.run_tool("baseline.py", DOCUMENT)
        body = DOCUMENT["text"]
        for revision, text, expected in [
                (6, body, "一致"), (8, body, "正文相同，修订号不同"),
                (6, body.rstrip(), "正文不同"), (7, body.replace("\r\n", "\n"), "正文不同")]:
            with self.subTest(revision=revision, text=text):
                result = self.run_tool("baseline.py", dict(DOCUMENT, baseline=ref,
                                                           revision=revision, text=text))
                self.assertEqual(result["comparison"], expected)

    def test_baseline_rejects_different_target_and_format(self):
        ref = self.run_tool("baseline.py", DOCUMENT)
        for change in ({"id": "ddad0400-8555-4872-b1aa-47761888f97b"},
                       {"format": "html"}, {"sha256": "bad"}, {"revision": False}):
            with self.subTest(change=change):
                self.run_tool("baseline.py", dict(DOCUMENT, baseline={**ref, **change}), True)

    def test_invalid_documents(self):
        for change in (dict(id="unknown"), dict(revision=True), dict(revision=0),
                       dict(text=" \n"), dict(text=None), dict(baseline=None)):
            self.run_tool("baseline.py", {**DOCUMENT, **change}, True)

    def check_ready(self, data, ready):
        result = self.run_tool("checks.py", data)
        self.assertIs(result["ready_for_acceptance"], ready)
        self.assertIs(bool(result["blockers"]), not ready)

    def run_prd(self, data, invalid=False):
        return self.run_tool("checks.py", data, invalid, args=("--concept-prd",))

    def test_published_prd_example_is_runnable(self):
        data = prd_example()
        self.assertEqual(self.run_prd(data), {"ready_for_acceptance": True, "blockers": []})
        self.run_tool("checks.py", data, invalid=True)

    def test_prd_catches_missing_checks_even_if_plan_list_is_incomplete(self):
        data = prd_example()
        for key in ("PRD", "PRD-USER", "PRD-SCOPE", "PRD-AC", "PRD-POC", "RTM", "RISK",
                    "MRD", "UXD", "需求/REQ-001", "追溯/REQ-002", "可追溯性"):
            with self.subTest(key=key):
                reduced = dict(data, required=[k for k in data["required"] if k != key],
                               checks=[c for c in data["checks"] if c["id"] != key])
                result = self.run_prd(reduced)
                self.assertFalse(result["ready_for_acceptance"])
                self.assertIn(f"缺少检查记录：{key}", result["blockers"])

    def test_prd_scope_needs_both_directions(self):
        data = prd_example()
        data["requirements"] = ["REQ-001", "REQ-020"]
        result = self.run_prd(data)
        self.assertFalse(result["ready_for_acceptance"])
        for prefix in ("需求", "追溯"):
            self.assertIn(f"缺少检查记录：{prefix}/REQ-020", result["blockers"])
            self.assertIn(f"超出已核实的首版需求范围：{prefix}/REQ-002", result["blockers"])

    def test_prd_rejects_bad_scope(self):
        for ids in (None, [], "REQ-001", ["  "], [None], ["TBD"], ["X", " X "]):
            with self.subTest(ids=ids):
                self.run_prd(dict(prd_example(), requirements=ids), invalid=True)
        self.run_prd(checklist("PRD"), invalid=True)

    def test_prd_applicability_and_evidence(self):
        for key, change in (("UXD", {"result": "不适用"}), ("UXD", {"result": "未核实"}),
                            ("MRD", {"evidence": "待确认"}), ("MRD", {"result": "通过"}),
                            ("需求/REQ-001", {"result": "不适用"}),
                            ("追溯/REQ-002", {"evidence": "—"})):
            with self.subTest(key=key, change=change):
                data = prd_example()
                next(c for c in data["checks"] if c["id"] == key).update(change)
                self.assertFalse(self.run_prd(data)["ready_for_acceptance"])

    def test_prd_keeps_common_and_extra_gates(self):
        for change in (dict(full_text=False), dict(rules_verified=False),
                       dict(issues=[dict(level="P3", detail="第 2 节错别字")]),
                       dict(required=prd_example()["required"] + ["项目约定的离线演示"])):
            with self.subTest(change=change):
                self.assertFalse(self.run_prd(dict(prd_example(), **change))["ready_for_acceptance"])

    def test_merged_concept_needs_each_section(self):
        data = checklist("PRD", "RTM", "RISK")
        self.check_ready(data, True)
        for code in data["required"]:
            with self.subTest(code=code):
                remaining = [item for item in data["checks"] if item["id"] != code]
                result = self.run_tool("checks.py", dict(data, checks=remaining))
                self.assertFalse(result["ready_for_acceptance"])
                self.assertIn(f"缺少检查记录：{code}", result["blockers"])

    def test_split_design_requires_separate_child_checks(self):
        self.check_ready(checklist("SAD"), True)
        child = checklist("FDS")
        self.check_ready(dict(child, full_text=False), False)
        self.check_ready(dict(child, rules_verified=False), False)
        self.check_ready(child, True)

    def test_protocol_in_scope_cannot_be_excluded(self):
        data = checklist("SAD")
        data["checks"].append(dict(id="ICD", result="不适用", evidence="设计范围无跨端通信"))
        self.check_ready(data, True)
        data["required"].append("ICD")
        self.check_ready(data, False)
        data["checks"][-1].update(result="通过", evidence="第 5 节协议字段与设备端逐项核对")
        self.check_ready(data, True)

    def test_defects_need_fix_and_recheck(self):
        for level in ("P0", "P1", "P2", "P3"):
            with self.subTest(level=level):
                issue = dict(level=level, detail="第 2 节")
                data = dict(checklist(), issues=[issue])
                self.check_ready(data, False)
                issue["fix"] = "修订 7"
                self.check_ready(data, False)
                issue["recheck"] = "已对照原始记录复查第 2 节"
                self.check_ready(data, False)
                issue["recheck_result"] = "通过"
                self.check_ready(data, True)

    def test_recheck_needs_explicit_pass_and_evidence(self):
        issue = dict(level="P2", detail="接口术语不一致", fix="待修改", recheck="未通过")
        data = dict(checklist(), issues=[issue])
        self.check_ready(data, False)
        issue["recheck_result"] = "通过"
        self.check_ready(data, False)
        issue.update(fix="修订 8 统一字段名", recheck="第 4 节与接口表逐项比对")
        for status in ("未通过", "未核实", True):
            issue["recheck_result"] = status
            self.check_ready(data, False)

    def test_missing_checks_or_scope(self):
        for change in (dict(full_text=False), dict(full_text="true"), dict(rules_verified=False),
                       dict(required=[]), dict(required=["遗漏的要求"]), dict(checks=[])):
            self.check_ready({**checklist(), **change}, False)
        data = checklist()
        data["checks"].pop(0)
        self.check_ready(data, False)

    def test_advisory_and_conditional(self):
        data = checklist()
        data["issues"].append(dict(level="优化建议", detail="补充示意图"))
        optional = dict(id="硬件接口", result="不适用", evidence="方案不含硬件")
        data["checks"].append(optional)
        self.check_ready(data, True)
        optional["evidence"] = " "
        self.check_ready(data, False)

    def test_unresolved_required_conditions(self):
        for outcome in ("未通过", "未核实", "不适用"):
            data = checklist()
            data["checks"][-1]["result"] = outcome
            self.check_ready(data, False)

    def test_bad_inputs_fail_closed(self):
        data = checklist()
        for change in (dict(required=["A", " A"]), dict(issues=[{"level": "P4", "detail": "x"}]),
                       dict(checks=data["checks"] * 2), dict(checks=[None]), dict(issues=None)):
            self.run_tool("checks.py", {**data, **change}, True)
