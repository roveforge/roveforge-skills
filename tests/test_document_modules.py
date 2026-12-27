import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest


DOCS = Path(__file__).resolve().parents[1] / "skills/project-docs"
REFS = DOCS / "references"
SCRIPT = DOCS / "scripts/checks.py"
assess = runpy.run_path(str(SCRIPT))["assess"]
MODULES = ("poc", "sdd", "icd", "tst", "log", "srr", "um")


def example(module):
    source = (REFS / module / "examples.md").read_text(encoding="utf-8")
    return json.loads(source.split("```json\n", 1)[1].split("\n```", 1)[0])


def record(data, key):
    return next(row for row in data["checks"] if row["id"] == key)


class DocumentModules(unittest.TestCase):
    def test_all_module_examples_run_offline(self):
        for module in MODULES:
            with self.subTest(module=module), tempfile.TemporaryDirectory() as cwd:
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), "--module", module],
                    input=json.dumps(example(module)), capture_output=True, text=True,
                    cwd=cwd, timeout=10, check=True)
                self.assertEqual(json.loads(result.stdout),
                                 {"ready_for_acceptance": True, "blockers": []})
                self.assertEqual(list(Path(cwd).iterdir()), [])

    def test_omitted_checks_block_even_when_left_out_of_required(self):
        for module in MODULES:
            data = example(module)
            for row in data["checks"]:
                key = row["id"]
                with self.subTest(module=module, key=key):
                    reduced = dict(data, checks=[r for r in data["checks"] if r != row],
                                   required=[k for k in data["required"] if k != key])
                    result = assess(reduced, module=module)
                    self.assertFalse(result["ready_for_acceptance"])
                    self.assertIn(f"缺少检查记录：{key}", result["blockers"])

    def test_conditional_content_requires_decision_and_evidence(self):
        for module, keys in (("poc", "TRR FEAS"), ("sdd", "HDS SDS FDS MDS DDS SEC"),
                             ("log", "ADR CR"), ("um", "DEP")):
            for key in keys.split():
                with self.subTest(module=module, key=key):
                    data = example(module)
                    item = record(data, key)
                    data["required"] = [k for k in data["required"] if k != key]
                    item.update(result="不适用", evidence="待确认")
                    self.assertFalse(assess(data, module=module)["ready_for_acceptance"])
                    item["evidence"] = "阶段计划明确排除且已核对原决议"
                    self.assertTrue(assess(data, module=module)["ready_for_acceptance"])
                    data["required"].append(key)
                    self.assertFalse(assess(data, module=module)["ready_for_acceptance"])
                    item.update(result="通过", evidence="变更确认后已核对实际交付章节")
                    self.assertTrue(assess(data, module=module)["ready_for_acceptance"])

    def test_scope_mismatch_missing_and_extra(self):
        for module in MODULES:
            with self.subTest(module=module):
                data = example(module)
                data["items"][0] = "NEW-001"
                result = assess(data, module=module)
                self.assertFalse(result["ready_for_acceptance"])
                self.assertTrue(any("超出" in b for b in result["blockers"]))
                self.assertTrue(any("/NEW-001" in b for b in result["blockers"]))

    def test_bad_inputs_cannot_fall_back_to_generic(self):
        data = example("sdd")
        with self.assertRaises(ValueError):
            assess(data)
        for change in (dict(stage=""), dict(stage="设计"), dict(items=None), dict(items=[]),
                       dict(items=["X", " X "]), dict(items=["待确认"]), dict(items=[False]),
                       dict(requirements=["X"])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess(dict(data, **change), module="sdd")
        with self.assertRaises(ValueError):
            assess(dict(example("prd"), stage="DVT"), concept_prd=True)

    def test_test_evidence_grows_by_stage(self):
        data = example("tst")
        data["required"] = ["RTM"]
        execution = {"DVT", "TST-RUN", "TST-DEFECT"}
        data["checks"] = [r for r in data["checks"] if r["id"] not in execution | {"TP", "TC"}]
        for stage in ("Concept", "PoC"):
            self.assertTrue(assess(dict(data, stage=stage), module="tst")["ready_for_acceptance"])
        data["stage"] = "Design"
        self.assertEqual(set(assess(data, module="tst")["blockers"]),
                         {"缺少检查记录：TP", "缺少检查记录：TC"})
        data["checks"].extend(record(example("tst"), key) for key in ("TP", "TC"))
        self.assertTrue(assess(data, module="tst")["ready_for_acceptance"])
        data["stage"] = "EVT"
        self.assertEqual(set(assess(data, module="tst")["blockers"]),
                         {f"缺少检查记录：{k}" for k in ("EVT", "TST-RUN", "TST-DEFECT")})
        data["checks"].extend(record(example("tst"), key) for key in ("TST-RUN", "TST-DEFECT"))
        data["checks"].append(dict(id="EVT", result="通过", evidence="工程版 E2 复测记录"))
        self.assertTrue(assess(data, module="tst")["ready_for_acceptance"])
        data["stage"] = "DVT"
        self.assertEqual(assess(data, module="tst")["blockers"], ["缺少检查记录：DVT"])

    def test_shared_document_gates_remain_mandatory(self):
        for module in MODULES:
            data = example(module)
            for change in (dict(full_text=False), dict(rules_verified=False),
                           dict(required=data["required"] + ["合同附加条款"]),
                           dict(issues=[dict(level="P3", detail="链接失效")])):
                with self.subTest(module=module, change=change):
                    self.assertFalse(assess(dict(data, **change), module=module)["ready_for_acceptance"])

    def test_report_can_document_failure_without_granting_approval(self):
        data = example("srr")
        record(data, "条件/C-1")["evidence"] = "报告已列明 C-1 因缺少 D1 实测未满足"
        record(data, "SRR-DECISION")["evidence"] = "建议整改后复测，负责人待确认"
        record(data, "SRR-EVIDENCE")["evidence"] = "已核实 D1 实测记录缺失及影响"
        self.assertEqual(assess(data, module="srr"), {"ready_for_acceptance": True, "blockers": []})
        record(data, "SRR-DECISION").update(result="未通过", evidence="遗漏阻塞项却建议通过")
        self.assertFalse(assess(data, module="srr")["ready_for_acceptance"])

    def test_blocking_findings_from_cross_document_review(self):
        # A reviewer identifies the conflict. Each affected document must block.
        conflicts = [
            ("两次重试需要三次等待，超出 REQ-01 时限",
             [("icd", "ICD-STATE"), ("sdd", "SDD-LIMIT")]),
            ("最终版缺少 TC-2，报告却声称 C-1 满足",
             [("tst", "追溯/REQ-02"), ("srr", "条件/C-1")]),
            ("手册把未知写成空闲，操作员复做结果与报告不符",
             [("um", "UM-RECOVER"), ("srr", "条件/C-2")]),
        ]
        for evidence, affected in conflicts:
            for module, key in affected:
                with self.subTest(module=module, key=key):
                    data = example(module)
                    record(data, key).update(result="未通过", evidence=evidence)
                    self.assertEqual(assess(data, module=module),
                                     {"ready_for_acceptance": False, "blockers": [f"{key} 未通过"]})

    def test_all_module_resources_resolve(self):
        for module in ("prd", *MODULES):
            for name in ("guide", "template", "checklist", "examples", "sources"):
                with self.subTest(module=module, name=name):
                    path = REFS / module / f"{name}.md"
                    source = path.read_text(encoding="utf-8")
                    self.assertTrue(source.strip())
                    if name == "template":
                        body = source.split("```markdown\n", 1)[1].split("\n```", 1)[0]
                        self.assertNotRegex(body, r"(?m)^# ")
                        self.assertIn("修订", body)
        for path in DOCS.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if not link.startswith("https://"):
                    self.assertTrue((path.parent / link).is_file(), (path, link))
