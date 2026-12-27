import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


SKILLS = Path(__file__).resolve().parents[1] / "skills"
WORK = SKILLS / "project-work"
INIT = SKILLS / "project-init" / "scripts"


def task(number, column="待办", label="01 · Concept 产品定义", **changes):
    item = dict(id=number, title=f"任务 {number}", project_id=42, done=column == "已完成",
                buckets=[dict(project_view_id=7, title=column)],
                labels=[dict(title=label)], priority=0)
    item.update(changes)
    return item


def page(*items, number=1, pages=1, total=None):
    return dict(items=items, page=number, total_pages=pages,
                total=len(items) if total is None else total)


def handoff():
    return dict(
        pages=[page(task(1, "已完成"), number=1, pages=2, total=2),
               page(task(4, title="负责人决定"), number=2, pages=2, total=2)],
        plan=dict(number="P-01", stage="Concept", pm_id=42, task_ids={"T1": 1}, review_task_id=4),
        delivery=dict(project_status="研发中", stage_status="进行中", delivered_ids=[1],
                      scope_verified=True, rules_verified=True, evidence_verified=True, review_verified=True),
    )


class ProjectWork(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.record = self.root / ".roveforge/project.yaml"
        self.record.parent.mkdir()
        self.record.write_text("schema_version: 1\nvikunja: {project_id: 42, kanban_view_id: 7}\n")

    def run_script(self, script, data, *args):
        return subprocess.run([sys.executable, "-B", str(script), *args],
                              cwd=self.root, input=json.dumps(data), text=True,
                              capture_output=True)

    def board(self, data, stage="Concept", invalid=False):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        result = self.run_script(WORK / "scripts/board.py", data, stage)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertNotIn("Traceback", result.stderr)
        if invalid:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_explicit_invocation(self):
        ui = yaml.safe_load((WORK / "agents/openai.yaml").read_text())
        self.assertIs(ui["policy"]["allow_implicit_invocation"], False)
        self.assertIn("$project-work", ui["interface"]["default_prompt"])

    def test_project_init_handoff(self):
        self.record.unlink()
        product = dict(name="RoveForge Demo", slug="demo", summary="演示", goal="验证",
                       owner="Demo", date="2026-12-22", pm_id=42, view_id=7)
        saved = self.run_script(INIT / "project.py", product, "save", "--confirmed")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        # The project exists. Verify its initial task list is empty before populating it.
        product.update(plan_number="P-01", plan_url="https://kb.roveforge.cn/doc/demo-log#concept",
                       task_snapshot={"complete": True, "mapped": {}, "tasks": []})
        plan = self.run_script(INIT / "plan.py", product)
        self.assertEqual(plan.returncode, 0, plan.stderr)
        board = json.loads(plan.stdout)["vikunja"]
        self.assertEqual(len(board["tasks"]), 4)
        for entry in board["tasks"]:
            self.assertIn(product["plan_url"], entry["description"])
        items = [task(i, t["column"], t["label"], title=t["title"])
                 for i, t in enumerate(board["tasks"], 1)]
        grouped = self.board(page(*items))
        self.assertEqual([t["id"] for t in grouped["columns"]["待办"]], [1, 2, 3])
        self.assertEqual([t["id"] for t in grouped["review"]], [4])
        self.assertFalse(grouped["can_offer_review"])
        # Recover the real mapping from init, then rename the review task.
        keys = ("T1", "T2", "T3", "RV")
        product["task_snapshot"]["tasks"] = [
            dict(key=key, id=i, stage=entry["label"], pm_id=42, plan="P-01")
            for i, (key, entry) in enumerate(zip(keys, board["tasks"]), 1)]
        mapped = self.run_script(INIT / "plan.py", product)
        self.assertEqual(mapped.returncode, 0, mapped.stderr)
        data = handoff()
        data["plan"].update(json.loads(mapped.stdout)["concept"])
        data["pages"] = page(*(task(i, "已完成") for i in (1, 2, 3)), task(4, title="评审已改名"))
        data["delivery"]["delivered_ids"] = [1, 2, 3]
        self.assertTrue(self.board(data)["can_offer_review"])
        for entry in board["labels"]:
            code = entry["title"].split()[2]
            result = self.board(page(task(5, "已完成", entry["title"])), code)
            self.assertTrue(result["regular_complete"])

    def test_progress_and_priority_across_pages(self):
        current = task(1, "进行中")
        current["buckets"].insert(0, dict(project_view_id=8, title="待办"))
        pages = [page(task(2), current, pages=2, total=4),
                 page(task(3, priority=4), task(4, label="02 · PoC 概念验证"),
                      number=2, pages=2, total=4)]
        result = self.board(pages)
        self.assertEqual(result["columns"]["进行中"][0]["id"], 1)
        self.assertEqual([t["id"] for t in result["columns"]["待办"]], [3, 2])
        self.assertFalse(result["regular_complete"])

    def test_only_completed_regular_work_allows_review(self):
        review = task(4, title="完成产品定义阶段评审")
        done = task(1, "已完成")
        self.assertTrue(self.board(page(done, review))["regular_complete"])
        self.assertFalse(self.board(page(done, review))["can_offer_review"])
        for data in (page(pages=0), page(review), page(done, task(2, "待验收")),
                     page(done, task(2, title="评审硬件方案")),
                     page(done, task(2, labels=None)),
                     page(done, task(2, labels=[{"title": "01 · Concept 产品定义"},
                                                {"title": "02 · PoC 概念验证"}]))):
            with self.subTest(data=data):
                self.assertFalse(self.board(data)["regular_complete"])

    def test_review_follows_id_and_verified_delivery(self):
        data = handoff()
        for status in ("进行中", "待评审"):
            data["delivery"]["stage_status"] = status
            result = self.board(data)
            self.assertTrue(result["regular_complete"])
            self.assertTrue(result["can_offer_review"])
            self.assertEqual(result["review_blockers"], [])
            self.assertEqual([r["id"] for r in result["review"]], [4])
        for key, value in (("delivered_ids", []), ("delivered_ids", [1, 1]),
                           ("delivered_ids", [1, 2]), ("scope_verified", None),
                           ("evidence_verified", False), ("review_verified", 1),
                           ("rules_verified", False), ("project_status", "已暂停"),
                           ("project_status", "已终止"), ("stage_status", "整改中"),
                           ("stage_status", "已通过"), ("stage_status", "有条件通过")):
            with self.subTest(key=key, value=value):
                data = handoff()
                data["delivery"][key] = value
                result = self.board(data)
                self.assertTrue(result["regular_complete"])
                self.assertFalse(result["can_offer_review"])
                self.assertTrue(result["review_blockers"])

    def test_missing_conflicting_or_stale_mapping_stops_handoff(self):
        for change in (dict(review_task_id=9), dict(review_task_id=None),
                       dict(task_ids={}), dict(task_ids={"A": 1, "B": 1}),
                       dict(task_ids={"A": 1, "B": 4}), dict(task_ids={"A": 1, "B": 6})):
            with self.subTest(change=change):
                data = handoff()
                data["plan"].update(change)
                data["pages"][1]["items"][0]["title"] = "完成产品定义阶段评审"
                self.assertFalse(self.board(data)["can_offer_review"])
        for change in (dict(pm_id=43), dict(stage="Design"), dict(review_task_id=True),
                       dict(task_ids={"T1": 0}), dict(number="")):
            data = handoff()
            data["plan"].update(change)
            self.board(data, invalid=True)
        data = handoff()
        data["pages"].pop()
        self.board(data, invalid=True)

    def test_no_new_entry_during_review_or_with_ambiguous_scope(self):
        for entries in ([], [task(4, label="02 · PoC 概念验证")], [task(4, "进行中")],
                        [task(4, "已完成")], [task(4), task(9, "已完成")],
                        [task(4), task(9, title="完成产品定义阶段评审")],
                        [task(4), task(9, labels=None)]):
            data = handoff()
            data["pages"] = page(task(1, "已完成"), *entries)
            self.assertFalse(self.board(data)["can_offer_review"])
        data = handoff()
        data["pages"] = page(task(1, "待验收"), task(4))
        self.assertFalse(self.board(data)["can_offer_review"])

    def test_incomplete_or_ambiguous_data(self):
        item = task(1)
        for data in ([], page(item, pages=2), page(item, total=2), page(item, item),
                     page(task(1, project_id=8)), page(task(1, done=True)),
                     page(task(1, buckets=[])), page(task(1, "其他列")),
                     page(task(1, buckets=item["buckets"] * 2)),
                     page(task(1, buckets=[dict(project_view_id=8, title="进行中")]))):
            with self.subTest(data=data):
                self.board(data, invalid=True)

    def test_missing_project_identity(self):
        for content in ("{}", "schema_version: 2", "schema_version: 1\nvikunja: {}"):
            self.record.write_text(content)
            self.board(page(task(1)), invalid=True)
        self.record.unlink()
        self.board(page(task(1)), invalid=True)


class DocumentDelivery(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.doc = dict(id="bd2d4f04-546e-4a26-bbee-b1c752c4f1c1", revision=6, checked_revision=6,
                        version="V0.3", url="https://kb.roveforge.cn/doc/demo-prd",
                        sections={"PRD": "1–3 节", "RTM": "4 节", "RISK": "5 节", "UXD": "3 节"},
                        full_text=True, quality=[dict(ready_for_acceptance=True, blockers=[])])
        self.data = dict(stage="Concept", scope="full", required=["PRD", "RTM", "RISK", "UXD"],
                         docs_available=True, rules_verified=True, evidence_verified=True,
                         documents=[self.doc])

    def run_tool(self, path, data, *args, invalid=False):
        result = subprocess.run([sys.executable, "-B", str(path), *args], cwd=self.root,
                                input=json.dumps(data), text=True, capture_output=True, timeout=10)
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertNotIn("Traceback", result.stderr)
        if invalid:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def check(self, expected, **changes):
        result = self.run_tool(WORK / "scripts/documents.py", dict(self.data, **changes))
        self.assertIs(result["can_submit"], expected, result)
        self.assertIs(bool(result["blockers"]), not expected)
        self.assertEqual(result["scope"], changes.get("scope", self.data["scope"]))

    def test_sections_do_not_grant_full_document_acceptance(self):
        doc = dict(self.doc, sections={"PRD": "1 节"}, sections_verified=True, full_text=False)
        del doc["quality"]
        self.data.update(required=["PRD"], documents=[doc])
        self.check(True, scope="sections")
        self.check(False, scope="full")
        doc["sections_verified"] = False
        self.check(False, scope="sections")

    def test_complete_prd_requires_traceability_risk_and_applicable_content(self):
        self.check(True)
        self.check(False, required=["prd "], documents=[dict(self.doc, sections={"prd ": "1–3 节"})])
        for code in ("RTM", "RISK", "UXD"):
            sections = self.doc["sections"].copy()
            del sections[code]
            docs = [dict(self.doc, sections=sections)]
            self.check(False, documents=docs)
            if code != "UXD":
                self.check(False, documents=docs, required=list(sections))
        for field in ("docs_available", "rules_verified", "evidence_verified"):
            self.check(False, **{field: False})
        self.check(False, documents=[])

    def test_each_split_document_and_each_result_must_pass(self):
        del self.doc["sections"]["RISK"]
        child = dict(self.doc, id="ddad0400-8555-4872-b1aa-47761888f97b",
                     url="https://kb.roveforge.cn/doc/demo-risk", sections={"RISK": "第 2 节"})
        self.data["documents"].append(child)
        self.check(True)
        for change in (dict(checked_revision=5), dict(checked_revision=True), dict(full_text=False),
                       dict(sections={"RISK": "待核实"}), dict(quality=[]),
                       dict(quality=[*child["quality"], {"ready_for_acceptance": True, "blockers": ["P3"]}])):
            self.check(False, documents=[self.doc, dict(child, **change)])

    def test_invalid_identity_or_scope(self):
        for change in (dict(id="bad"), dict(revision=True), dict(version=""),
                       dict(url="https://kb.roveforge.cn.example/doc/demo")):
            data = dict(self.data, documents=[dict(self.doc, **change)])
            self.run_tool(WORK / "scripts/documents.py", data, invalid=True)
        for change in (dict(required=["PRD", "prd "]), dict(scope="draft"), dict(documents=[self.doc]*2)):
            self.run_tool(WORK / "scripts/documents.py", dict(self.data, **change), invalid=True)

    def test_project_docs_defects_block_until_rechecked(self):
        docs = SKILLS / "project-docs"
        example = (docs / "references/prd/examples.md").read_text(encoding="utf-8")
        data = json.loads(example.split("```json\n", 1)[1].split("\n```", 1)[0])
        for level in ("P0", "P1", "P2", "P3"):
            issue = dict(level=level, detail="需求与矩阵不一致", fix="修订 6 修正矩阵")
            data["issues"] = [issue]
            for ready in (False, True):
                if ready:
                    issue.update(recheck="已对照第 3 节和第 4 节", recheck_result="通过")
                result = self.run_tool(docs / "scripts/checks.py", data, "--concept-prd")
                self.doc["quality"] = [result]
                self.check(ready)
