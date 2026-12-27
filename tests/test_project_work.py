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
        for data in (page(pages=0), page(review), page(done, task(2, "待验收")),
                     page(done, task(2, title="评审硬件方案")),
                     page(done, task(2, labels=None)),
                     page(done, task(2, labels=[{"title": "01 · Concept 产品定义"},
                                                {"title": "02 · PoC 概念验证"}]))):
            with self.subTest(data=data):
                self.assertFalse(self.board(data)["regular_complete"])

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
