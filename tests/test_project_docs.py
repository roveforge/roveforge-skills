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


def checklist():
    return dict(full_text=True, rules_verified=True, required=["PRD-1"], issues=[],
                checks=[dict(id=k, result="通过", evidence="第 2 节实测记录")
                        for k in DIMENSIONS + ["PRD-1"]])


class ProjectDocs(unittest.TestCase):
    def run_tool(self, script, payload, invalid=False):
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [sys.executable, "-B", str(DOCS / "scripts" / script)],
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
