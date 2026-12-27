import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


SKILLS = Path(__file__).resolve().parents[1] / "skills"
REVIEW = SKILLS / "project-review"
DOCS = SKILLS / "project-docs"
PRD_ID = "bd2d4f04-546e-4a26-bbee-b1c752c4f1c1"
SRR_ID = "ddad0400-8555-4872-b1aa-47761888f97b"


def example(path):
    return json.loads(path.read_text(encoding="utf-8").split("```json\n", 1)[1].split("\n```", 1)[0])


def assessment():
    def document(doc_id, sections):
        return dict(id=doc_id, revision=7, checked_revision=7, version="V0.3",
                    url=f"https://kb.roveforge.cn/doc/{doc_id}", full_text=True, sections=sections,
                    quality=[dict(ready_for_acceptance=True, blockers=[])])

    return dict(required=["PRD", "RTM", "RISK"], cross_checked=True, scope_unchanged=True,
                documents=[document(PRD_ID, {"PRD": "第 1 节", "RTM": "第 3 节", "RISK": "第 4 节"}),
                           document(SRR_ID, {"SRR": "Concept 第 1 轮"})],
                conditions={"C-1": "两条核心需求均可追溯"},
                results={"C-1": dict(result="通过", actual="两条均已核对", evidence="修订 7 第 3 节")},
                issues=[], risks=[])


def risk():
    return dict(id="R1", source="需求 1", owner="负责人", action="上机验证",
                target="PoC", deadline="原型完成前", close="回传结果与样本一致",
                tracking="SRR 承接清单 R1", nonblocking=True)


class Review(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        refs = REVIEW / "references"
        self.entry = example(refs / "review.md")
        self.plan = example(refs / "planning.md")
        self.started = copy.deepcopy(self.entry)
        self.started["delivery"]["stage_status"] = "评审中"
        self.started["board"]["review"][0]["column"] = "进行中"
        self.started["assessment"] = assessment()

    def run_tool(self, script, data, *args, invalid=False, skill=REVIEW):
        def files():
            return {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}
        before = files()
        result = subprocess.run([sys.executable, "-B", str(skill / "scripts" / script), *args],
                                input=json.dumps(data), cwd=self.root, text=True, capture_output=True, timeout=10)
        self.assertEqual(before, files())
        self.assertNotIn("Traceback", result.stderr)
        if invalid:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_explicit_invocation_and_separate_decisions(self):
        ui = yaml.safe_load((REVIEW / "agents/openai.yaml").read_text())
        self.assertIs(ui["policy"]["allow_implicit_invocation"], False)
        self.assertIn("$project-review", ui["interface"]["default_prompt"])
        self.entry["assessment"] = assessment()
        result = self.run_tool("review.py", self.entry)
        self.assertEqual(result["action"], "等待确认开始评审")
        self.assertEqual(result["owner_options"], [])
        self.assertEqual(self.run_tool("review.py", self.started)["owner_options"], ["通过", "不通过", "暂缓"])
        self.assertFalse(self.run_tool("archive.py", {"decision": "通过"})["can_close"])
        self.assertFalse(self.run_tool("planning.py", {"current": "Concept", "archive_verified": True})["pending"])

    def test_actual_work_board_and_renamed_review_resume(self):
        init = SKILLS / "project-init" / "scripts"
        product = dict(name="Demo", slug="demo", summary="演练", goal="核对评审交接", owner="演练负责人",
                       date="2026-12-27", pm_id=42, view_id=7)
        subprocess.run([sys.executable, "-B", str(init / "project.py"), "save", "--confirmed"],
                       input=json.dumps(product), cwd=self.root, text=True, capture_output=True, check=True)
        tasks = [dict(pm_id=42, stage="01 · Concept 产品定义", plan="P-01", key=key, id=i)
                 for i, key in enumerate(("T1", "T2", "T3", "RV"), 11)]
        product.update(plan_number="P-01", plan_url="https://kb.roveforge.cn/doc/demo-log#concept",
                       task_snapshot=dict(complete=True, mapped={}, tasks=tasks))
        mapping = self.run_tool("plan.py", product, skill=init.parent)["concept"]
        for record in (self.entry, self.started):
            record["plan"].update(mapping)
            active = record is self.started
            items = [dict(id=i, project_id=42, done=i != 14, title=f"任务 {i} 已改名",
                          labels=[dict(title="01 · Concept 产品定义")], priority=0,
                          buckets=[dict(project_view_id=7, title="已完成" if i != 14 else
                                        ("进行中" if active else "待办"))]) for i in range(11, 15)]
            pages = [dict(page=n+1, total_pages=2, total=4, items=items[2*n:2*n+2]) for n in range(2)]
            grouped = self.run_tool("board.py", dict(plan=record["plan"], delivery=record["delivery"],
                                                     pages=pages), "Concept", skill=SKILLS / "project-work")
            self.assertIs(grouped["can_offer_review"], not active)
            result = self.run_tool("review.py", dict(record, board=grouped))
            self.assertFalse(result["blockers"])
            self.assertEqual(result["action"], "沿用原评审" if active else "等待确认开始评审")

    def test_incomplete_entry_cannot_proceed(self):
        for key in ("identity_verified", "pages_verified", "rules_verified", "scope_verified",
                    "review_verified", "evidence_verified", "delivered_ids", "project_status", "stage_status"):
            item = copy.deepcopy(self.started)
            item["delivery"][key] = [11] if key == "delivered_ids" else False
            self.assertEqual(self.run_tool("review.py", item)["action"], "只读核对")
        for change in (dict(review=[]), dict(review=[{"id": 14}, {"id": 24}]),
                       dict(review=[{"id": 25, "column": "进行中"}]), dict(unclassified=[{"id": 4}]),
                       dict(columns={"待办": [], "进行中": [], "待验收": [], "已完成": []})):
            item = copy.deepcopy(self.started)
            item["board"].update(change)
            self.assertFalse(self.run_tool("review.py", item)["owner_options"])
        self.entry["board"]["can_offer_review"] = False
        self.assertTrue(self.run_tool("review.py", self.entry)["blockers"])

    def test_paused_approved_and_remediation_do_not_restart(self):
        for status in ("已暂缓", "已通过", "有条件通过", "整改中", "待规划"):
            self.started["delivery"]["stage_status"] = status
            self.assertFalse(self.run_tool("review.py", self.started)["owner_options"])
        self.started["delivery"]["stage_status"] = "待验收"
        self.started["board"]["review"][0]["column"] = "待验收"
        self.assertIn("通过", self.run_tool("review.py", self.started)["owner_options"])

    def test_report_quality_does_not_pass_failed_verification(self):
        checks = example(DOCS / "references/srr/examples.md")
        quality = self.run_tool("checks.py", checks, "--module", "srr", skill=DOCS)
        self.assertTrue(quality["ready_for_acceptance"])
        a = self.started["assessment"]
        a["documents"][1]["quality"] = [quality]
        a["risks"] = [risk()]
        for result in ("未运行", "失败", "待实机验证", "不适用"):
            a["results"]["C-1"]["result"] = result
            self.assertEqual(self.run_tool("review.py", self.started)["owner_options"], ["不通过", "暂缓"])

    def test_defects_require_recheck_not_risk_transfer(self):
        a = self.started["assessment"]
        for level in ("P0", "P1", "P2", "P3"):
            issue = dict(level=level, detail="矩阵漏项", fix="补充第 3 节")
            a.update(issues=[issue], risks=[])
            self.assertEqual(self.run_tool("review.py", self.started)["owner_options"], ["不通过", "暂缓"])
            issue.update(recheck="对照原需求核实两条映射", recheck_result="通过")
            self.assertIn("通过", self.run_tool("review.py", self.started)["owner_options"])
            a["risks"] = [dict(risk(), level=level)]
            self.assertNotIn("有条件通过", self.run_tool("review.py", self.started)["owner_options"])

    def test_evidence_and_full_text_scope(self):
        for change in (dict(cross_checked=False), dict(scope_unchanged=False), dict(results={}),
                       dict(conditions={}), dict(required=["PRD"]), dict(documents=[])):
            self.started["assessment"] = dict(assessment(), **change)
            self.assertTrue(self.run_tool("review.py", self.started)["blockers"])
        for change in (dict(full_text=False), dict(checked_revision=5), dict(quality=[]),
                       dict(sections={"PRD": "第 1 节"}), dict(quality=[dict(ready_for_acceptance=False)])):
            a = assessment()
            a["documents"][0].update(change)
            self.assertTrue(self.run_tool("review.py", dict(self.started, assessment=a))["blockers"])
        a = assessment()
        a["documents"].append(a["documents"][0])
        self.run_tool("review.py", dict(self.started, assessment=a), invalid=True)

    def test_later_stages_need_more_than_a_complete_report(self):
        for stage, codes in (("PoC", ["POC"]), ("Design", ["SAD", "TP", "TC"]),
                             ("EVT", ["EVT"]), ("DVT", ["DVT", "RTM", "UM"])):
            self.started["plan"]["stage"] = self.started["board"]["stage"] = stage
            a = self.started["assessment"]
            a.update(required=["SRR"], documents=assessment()["documents"][1:])
            self.assertTrue(self.run_tool("review.py", self.started)["blockers"])
            a["required"] = codes
            a["documents"].append(dict(assessment()["documents"][0], sections=dict.fromkeys(codes, "第 2 节")))
            self.assertIn("通过", self.run_tool("review.py", self.started)["owner_options"])

    def test_conditional_requires_nonblocking_risks_with_owners_and_closure(self):
        a = self.started["assessment"]
        a["risks"] = [risk()]
        self.assertEqual(self.run_tool("review.py", self.started)["owner_options"], ["有条件通过", "不通过", "暂缓"])
        for key in risk():
            item = risk()
            del item[key]
            a["risks"] = [item]
            self.assertTrue(self.run_tool("review.py", self.started)["blockers"])

    def archive_input(self):
        def fingerprint(doc_id, text):
            return self.run_tool("baseline.py", dict(id=doc_id, revision=8, text=text), skill=DOCS)
        doc = fingerprint(PRD_ID, "完整 PRD 及批准记录\n")
        report = fingerprint(SRR_ID, "多阶段共页\n## Concept\n批准\n")
        decision = dict(stage="Concept", round=1, decision="通过", approver="演练负责人",
                        date="2026-12-27", review_task_id=14)
        return dict(**decision, scope="P-01", scope_unchanged=True, approval_verified=True, metadata_verified=True,
                    documents=[doc], registered=[doc], report=report, task_record=dict(report, **decision))

    def test_archive_recovery_and_no_self_registration(self):
        data = self.archive_input()
        self.assertTrue(self.run_tool("archive.py", data)["can_close"])
        missing = self.run_tool("archive.py", dict(data, registered=[], task_record=None))
        self.assertEqual(missing["missing_document_ids"], [PRD_ID])
        self.assertFalse(missing["can_close"])
        for records in ([data["report"]], data["registered"] * 2):
            self.run_tool("archive.py", dict(data, registered=records), invalid=True)
        for change in (dict(id=PRD_ID), dict(revision=9), dict(round=2), dict(stage="PoC"),
                       dict(sha256="0"*64), dict(review_task_id=99), dict(decision="暂缓")):
            changed = dict(data, task_record=dict(data["task_record"], **change))
            self.assertFalse(self.run_tool("archive.py", changed)["can_close"])
        old = dict(data["registered"][0], revision=7)
        self.assertFalse(self.run_tool("archive.py", dict(data, registered=[old]))["can_close"])

    def test_archive_requires_real_decision_and_accepted_risk_tracking(self):
        data = self.archive_input()
        for change in (dict(approval_verified=False), dict(decision="暂缓"), dict(decision="不通过"),
                       dict(metadata_verified=False), dict(scope_unchanged=False)):
            self.assertFalse(self.run_tool("archive.py", dict(data, **change))["can_close"])
        data["decision"] = data["task_record"]["decision"] = "有条件通过"
        self.assertFalse(self.run_tool("archive.py", data)["can_close"])
        self.assertTrue(self.run_tool("archive.py", dict(data, carryover_verified=True))["can_close"])

    def test_confirmed_plan_only_creates_missing_and_rereads_before_switch(self):
        data = self.plan
        for key in ("archive_verified", "plan_confirmed"):
            result = self.run_tool("planning.py", dict(data, **{key: False}))
            self.assertFalse(result["pending"])
            self.assertFalse(result["can_switch"])
        tasks = data["task_snapshot"]["tasks"]
        pending = self.run_tool("planning.py", data)
        self.assertEqual(pending["backfill"], ["A"])
        self.assertEqual([p["title"] for p in pending["pending"]], ["完成概念验证阶段评审"])
        tasks.append(dict(tasks[0], key="RV", id=22))
        recovered = self.run_tool("planning.py", dict(data, readback_verified=True))
        self.assertFalse(recovered["pending"])
        self.assertFalse(recovered["can_switch"])
        data["plan"].update(task_ids={"A": 21}, review_task_id=22)
        self.assertFalse(self.run_tool("planning.py", data)["can_switch"])
        data["readback_verified"] = True
        complete = self.run_tool("planning.py", data)
        self.assertTrue(complete["can_switch"])
        self.assertEqual(complete, self.run_tool("planning.py", data))

    def test_conflicts_do_not_create_replacements(self):
        for change in (dict(review_task_id=21), dict(task_ids={"A": 39}), dict(stage="Design"),
                       dict(rules_verified=False), dict(carryover_verified=False)):
            self.run_tool("planning.py", dict(self.plan, plan=dict(self.plan["plan"], **change)), invalid=True)
        task = self.plan["task_snapshot"]["tasks"][0]
        for items in ([task, task], [dict(task, id=True)], [dict(task, pm_id=7)],
                      [dict(task, stage="其他")], [dict(task, plan="P-03")]):
            self.run_tool("planning.py", dict(self.plan, task_snapshot=dict(complete=True, tasks=items)), invalid=True)
        self.plan["plan"]["tasks"][0]["depends"] = ["A"]
        self.run_tool("planning.py", self.plan, invalid=True)

    def test_five_stages_stop_at_dvt(self):
        self.plan["task_snapshot"]["tasks"] = []
        for stage, target in (("Concept", "PoC"), ("PoC", "Design"), ("Design", "EVT"), ("EVT", "DVT")):
            self.plan["plan"]["stage"] = target
            result = self.run_tool("planning.py", dict(self.plan, current=stage))
            self.assertEqual(result["next_stage"], target)
            self.assertEqual([item["key"] for item in result["pending"]], ["A", "RV"])
            for item in result["pending"]:
                self.assertEqual(item["column"], "待办")
                self.assertIn(target, item["label"])
        end = self.run_tool("planning.py", dict(self.plan, current="DVT"))
        self.assertNotIn("next_stage", end)
        self.assertFalse(end["pending"])
        self.assertFalse(end["can_switch"])
