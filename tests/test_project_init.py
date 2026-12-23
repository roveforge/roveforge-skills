import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills" / "project-init"
PRODUCT = dict(name="RoveForge Demo", slug="demo", summary="演示样机",
               goal="在本地验证立项流程", owner="测试负责人", date="2026-12-22")
GITHUB = "https://github.com/roveforge/roveforge-demo"
PM = "https://pm.roveforge.cn/projects/42"
OUTLINE = "https://kb.roveforge.cn/doc/demo-test"
LINKS = dict(github_url=GITHUB, pm_id=42, pm_url=PM, outline_url=OUTLINE)
DOCUMENT_ID = "10000000-0000-4000-8000-123456789012"


class LaunchReport(unittest.TestCase):
    def setUp(self):
        self.checks = dict(github_private=True, outline=True, vikunja=True, links=True,
                           local=True, first_push=True, has_issues=False, has_wiki=False,
                           skills={"git-commit": "installed", "project-review": "installed"})

    def report(self):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-B", str(SKILL / "scripts" / "report.py")],
                input=json.dumps(self.checks), text=True, capture_output=True, cwd=root, check=True,
            )
            self.assertEqual(list(Path(root).iterdir()), [])
            return json.loads(result.stdout)

    def test_waveport_follow_up_only(self):
        self.checks["has_issues"] = True
        self.checks["skills"]["project-review"] = "unpublished"
        report = self.report()
        self.assertEqual(report["status"], "立项完成")
        self.assertEqual(report["blocking"], [])
        self.assertEqual(len(report["follow_up"]), 2)
        self.assertIn("Issues", report["follow_up"][0])
        self.assertIn("project-review", report["follow_up"][1])

    def test_settings_do_not_block(self):
        self.assertEqual(self.report(), {"status": "立项完成", "blocking": [], "follow_up": []})
        self.checks["has_wiki"] = True
        del self.checks["has_issues"]
        report = self.report()
        self.assertEqual(report["status"], "立项完成")
        self.assertEqual(len(report["follow_up"]), 2)

    def test_required_checks_need_positive_evidence(self):
        self.checks["has_wiki"] = True
        for field in ("github_private", "outline", "vikunja", "links", "local", "first_push"):
            for value in (False, None):
                with self.subTest(field=field, value=value):
                    self.checks[field] = value
                    report = self.report()
                    self.assertEqual(report["status"], "部分完成")
                    self.assertEqual(len(report["blocking"]), 1)
                    self.assertEqual(len(report["follow_up"]), 1)
            self.checks[field] = True
        del self.checks["first_push"]
        self.assertEqual(self.report()["status"], "部分完成")

    def test_missing_or_unverified_skill_is_not_unpublished(self):
        for state in ("missing", None):
            self.checks["skills"]["project-review"] = state
            result = self.report()
            self.assertEqual(result["status"], "部分完成")
            self.assertIn("project-review", result["blocking"][0])
            self.assertEqual(result["follow_up"], [])


class LaunchPlan(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "temporary project"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)

    def run_plan(self, *, invalid=False, **extra):
        process = subprocess.run(
            [sys.executable, "-B", str(SKILL / "scripts" / "plan.py")],
            cwd=self.root, input=json.dumps({**PRODUCT, **extra}),
            capture_output=True, text=True,
        )
        if invalid:
            self.assertNotEqual(process.returncode, 0)
            self.assertEqual(process.stdout, "")
            self.assertNotIn("Traceback", process.stderr)
            return
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)

    def test_read_only_and_repeatable(self):
        (self.root / "AGENTS.md").write_text("保留原规则", encoding="utf-8")
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        plan = self.run_plan()
        self.assertEqual(plan["root"], str(self.root))
        self.assertEqual(plan, self.run_plan())
        self.run_plan(**LINKS)
        self.assertEqual(snapshot(), before)
        self.assertTrue(plan["github"]["private"])
        self.assertFalse(plan["github"]["autoInit"])
        self.assertEqual(plan["repository_settings"], {
            "default_branch": "main", "has_issues": False, "has_wiki": False,
        })

    def test_initial_platform_payloads(self):
        plan = self.run_plan()
        page = plan["outline"]["text"]
        self.assertFalse(page.startswith("# "))
        self.assertIn("```mermaid\nflowchart LR", page)
        self.assertEqual(page.count("<br/>未开始"), 4)
        self.assertIn("01 · Concept<br/>产品定义<br/>进行中", page)
        board = plan["vikunja"]
        self.assertEqual(board["columns"], ["待办", "进行中", "待验收", "已完成"])
        labels = [label["title"] for label in board["labels"]]
        self.assertEqual([title.split()[2] for title in labels],
                         ["Concept", "PoC", "Design", "EVT", "DVT"])
        for title in labels:
            self.assertIn(title.rsplit(" ", 1)[0], page)
        self.assertEqual(len(board["tasks"]), 4)
        self.assertEqual(len({task["title"] for task in board["tasks"]}), 4)
        for task in board["tasks"]:
            self.assertEqual(task["label"], labels[0])
            self.assertEqual(task["column"], "待办")

    def test_partial_then_complete(self):
        partial = self.run_plan(github_url=GITHUB, pm_id=42, pm_url=PM)
        self.assertEqual(partial["missing_links"], ["Outline"])
        for filename in ("AGENTS.md", "README.md"):
            self.assertIn(PM, partial["files"][filename])
            self.assertNotIn("Outline　", partial["files"][filename])
            self.assertNotIn(OUTLINE, partial["files"][filename])
        self.assertIn(PM, partial["outline"]["text"])
        self.assertNotIn(OUTLINE, partial["vikunja"]["description"])
        full = self.run_plan(**LINKS, installed=["git-commit"])
        self.assertEqual(full["missing_links"], [])
        self.assertEqual(full["missing_skills"], ["project-review"])
        for body, links in [(full["outline"]["text"], [PM, GITHUB]),
                            (full["vikunja"]["description"], [OUTLINE, GITHUB]),
                            (full["files"]["README.md"], [PM, OUTLINE])]:
            for link in links:
                self.assertIn(link, body)
        rules = full["files"]["AGENTS.md"]
        self.assertIn("git-commit", rules)
        self.assertNotIn("project-review", rules)
        self.assertNotIn("Concept", rules)
        ready = self.run_plan(**LINKS, installed=["git-commit", "project-review"])
        self.assertIn("project-review", ready["files"]["AGENTS.md"])
        self.assertEqual(ready["missing_skills"], [])

    def test_incomplete_or_conflicting_input(self):
        for case in [dict(owner=""), dict(name="A\nB"), dict(slug="../other"),
                     dict(date="2026-02-30"), dict(installed="git-commit"),
                     dict(pm_url=PM), dict(pm_id=True, pm_url=PM),
                     dict(view_id=42), dict(github_id=-1), dict(outline_id="not-a-uuid"),
                     dict(pm_id=43, pm_url=PM + "/views/9"),
                     dict(outline_url="https://kb.roveforge.cn.example.org/doc/test"),
                     dict(github_url="https://github.com/roveforge/other")]:
            with self.subTest(case=case):
                self.run_plan(invalid=True, **case)

    def test_offline_templates(self):
        offline = self.run_plan()
        self.assertEqual(len(offline["missing_links"]), 3)
        for file in ("README.md", "AGENTS.md"):
            self.assertIn(PRODUCT["summary"], offline["files"][file])
            self.assertNotIn("https://", offline["files"][file])
        old = self.run_plan(outline_url=OUTLINE, outline_id=DOCUMENT_ID)
        for file in ("README.md", "AGENTS.md"):
            self.assertIn(OUTLINE, old["files"][file])
            self.assertNotIn(PM, old["files"][file])
            self.assertNotIn(GITHUB, old["files"][file])

    def project(self, *args, data=None, invalid=False, cwd=None):
        process = subprocess.run(
            [sys.executable, "-B", str(SKILL / "scripts" / "project.py"), *args],
            cwd=cwd or self.root, input=json.dumps(data), capture_output=True, text=True,
        )
        if invalid:
            self.assertNotEqual(process.returncode, 0)
            self.assertNotIn("Traceback", process.stderr)
            return
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)

    def test_preview_has_no_side_effects(self):
        (self.root / ".gitignore").write_text(".env\n")
        result = self.project("inspect")
        self.assertEqual(result["git_root"], str(self.root))
        self.assertIsNone(result["identity"])
        self.assertIn(".gitignore", result["existing"])
        self.project("save", data=PRODUCT, invalid=True)
        self.run_plan(outline_id=DOCUMENT_ID)
        self.assertFalse((self.root / ".roveforge").exists())
        subdir = self.root / "nested"
        subdir.mkdir()
        self.assertTrue(self.project("inspect", cwd=subdir)["inside_parent_repo"])

    def test_checkpoint_each_platform_then_resume(self):
        args = ("save", "--confirmed")
        self.project(*args, data={**PRODUCT, "token": "ignore-this-test-value"})
        path = self.root / ".roveforge/project.yaml"
        record = yaml.safe_load(path.read_text())
        self.assertEqual(record["schema_version"], 1)
        self.assertEqual(set(record["project"]), {"name", "slug", "created_at"})
        self.assertNotIn("ignore-this-test-value", path.read_text())
        self.assertIsNone(record["github"]["repository_id"])
        recorded = {}
        for key, value in [("outline_id", DOCUMENT_ID), ("pm_id", 42),
                           ("view_id", 71), ("github_id", 8)]:
            update = dict(slug="demo", **{key: value})
            self.assertTrue(self.project(*args, data=update)["changed"])
            recorded[key] = value
            # A second process sees previously recorded IDs without needing web links.
            resume = self.run_plan()
            self.assertEqual(resume["reuse_ids"], recorded)
            self.assertEqual(len(resume["missing_links"]), 3)
            inode = path.stat().st_ino
            self.assertFalse(self.project(*args, data=update)["changed"])
            self.assertEqual(path.stat().st_ino, inode)
        self.assertEqual(self.project("inspect")["unrecorded_ids"], [])
        self.assertEqual(self.run_plan(**LINKS)["missing_links"], [])
        self.assertEqual({p.name for p in path.parent.iterdir()}, {"project.yaml"})

    def test_keep_directory_on_resume(self):
        target = self.root.with_name("roveforge-demo")
        plan = self.run_plan()
        self.assertEqual(plan["directory"], {"target": str(target), "status": "choice"})
        self.assertEqual(self.project("inspect", "--slug", "demo")["directory"], plan["directory"])
        self.project("save", "--confirmed", data={**PRODUCT, "pm_id": 42})
        self.assertEqual(self.project("inspect")["directory"], plan["directory"])
        self.assertEqual(self.run_plan()["github"]["name"], target.name)
        self.assertFalse(target.exists())
        self.assertTrue(self.root.is_dir())

    def test_confirmed_rename_preserves_project(self):
        self.project("save", "--confirmed", data={**PRODUCT, "outline_id": DOCUMENT_ID})
        (self.root / "README.md").write_text("保留我的内容")
        old = self.root
        target = old.with_name("roveforge-demo")
        request = {"root": str(old), "slug": "demo"}
        self.project("rename", data=request, invalid=True)
        for change in ({"root": str(target)}, {"slug": "other"}, {"slug": "../outside"}):
            self.project("rename", "--confirmed", data={**request, **change}, invalid=True)
        self.assertFalse(target.exists())
        result = self.project("rename", "--confirmed", data=request)
        self.assertEqual(result["root"], str(target))
        self.assertFalse(old.exists())
        self.root = target
        self.assertEqual((target / "README.md").read_text(), "保留我的内容")
        self.assertEqual(self.project("inspect")["git_root"], str(target))
        self.assertEqual(self.run_plan()["directory"]["status"], "matched")
        self.assertEqual(self.run_plan()["reuse_ids"], {"outline_id": DOCUMENT_ID})

    def test_target_occupied_after_preview(self):
        plan = self.run_plan()
        target = Path(plan["directory"]["target"])
        request = {"root": plan["root"], "slug": "demo"}
        target.symlink_to("missing")
        self.assertEqual(self.run_plan()["directory"]["status"], "occupied")
        self.project("rename", "--confirmed", data=request, invalid=True)
        self.assertTrue(target.is_symlink())
        target.unlink()
        target.mkdir()
        self.assertEqual(self.run_plan()["directory"]["status"], "occupied")
        self.project("rename", "--confirmed", data=request, invalid=True)
        self.assertTrue(self.root.is_dir())
        self.assertEqual(list(target.iterdir()), [])

    def test_linked_worktrees_are_not_renamed(self):
        (self.root / ".git/worktrees").mkdir()
        self.assertEqual(self.run_plan()["directory"]["status"], "linked_git")
        self.project("rename", "--confirmed", data={"root": str(self.root), "slug": "demo"},
                     invalid=True)
        self.assertTrue(self.root.exists())

    def test_conflicting_updates_preserve_metadata(self):
        args = ("save", "--confirmed")
        self.project(*args, data={**PRODUCT, "pm_id": 42})
        path = self.root / ".roveforge/project.yaml"
        original = path.read_bytes()
        for conflict in ({"slug": "other"}, {"name": "Other"}, {"pm_id": 51},
                         {"pm_id": True}, {"date": "2026-12-23"}):
            self.project(*args, data={**PRODUCT, **conflict}, invalid=True)
            self.run_plan(invalid=True, **conflict)
            self.assertEqual(path.read_bytes(), original)
        self.run_plan(pm_url="https://pm.roveforge.cn/projects/999", invalid=True)
        for bad in ("schema_version: 2", "project: [", "slug: a\nslug: b",
                    original.decode().replace("roveforge-demo", "roveforge-other")):
            path.write_text(bad)
            self.project("inspect", invalid=True)
            self.project(*args, data=PRODUCT, invalid=True)
            self.assertEqual(path.read_text(), bad)

    def test_no_writes_through_symlinks(self):
        target = self.root / "elsewhere"
        target.mkdir()
        (self.root / ".roveforge").symlink_to(target, target_is_directory=True)
        self.project("save", "--confirmed", data=PRODUCT, invalid=True)
        self.assertEqual(list(target.iterdir()), [])
