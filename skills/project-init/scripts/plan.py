"""Render the RoveForge launch plan from stdin without performing any writes."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from concept import TASKS, concept, single_line
from project import IDS, directory_plan, identity, load, merge, metadata

STAGES = [
    ("Concept", "产品定义", "9333ea"),
    ("PoC", "概念验证", "2563eb"),
    ("Design", "系统设计", "eab308"),
    ("EVT", "工程验证", "ea580c"),
    ("DVT", "设计验证", "16a34a"),
]
SKILLS = {
    "project-work": "日常任务使用 `project-work`。",
    "project-docs": "研发文档使用 `project-docs`。",
    "git-commit": "提交前使用 `git-commit`。",
    "project-review": "阶段验收时使用 `project-review`。",
}
REQUIRED = ("name", "slug", "summary", "goal", "owner", "date")


def roadmap():
    nodes = []
    for i, (code, title, _) in enumerate(STAGES, 1):
        status = "进行中" if i == 1 else "未开始"
        nodes.append(f'S{i}["{i:02} · {code}<br/>{title}<br/>{status}"]')
    return "\n".join([
        "```mermaid", "flowchart LR", "    " + " --> ".join(nodes),
        "    classDef active fill:#FFEDD5,stroke:#F97316,stroke-width:2px,color:#9A3412",
        "    classDef pending fill:#F1F5F9,stroke:#94A3B8,color:#475569",
        "    classDef done fill:#DCFCE7,stroke:#16A34A,color:#166534",
        "    classDef blocked fill:#FEE2E2,stroke:#DC2626,color:#991B1B",
        "    class S1 active",
        "    class " + ",".join(f"S{i}" for i in range(2, len(nodes)+1)) + " pending",
        "```",
    ])


def check_link(value, host):
    if not isinstance(value, str) or re.search(r"[\s<>()\[\]]", value):
        raise ValueError(f"请核对 {host} 链接")
    url = urlsplit(value)
    if url.scheme != "https" or url.netloc != host or not url.path.strip("/") or url.query:
        raise ValueError(f"需要已核实的 https://{host} 资源链接")
    return value


def build(data):
    saved = load()
    data = merge(saved, data)
    data.update(identity(data))
    record = metadata(data)  # Check resource IDs even when the corresponding service is offline.
    for key in ("summary", "goal", "owner", "background", "audience", "scope"):
        value = data.get(key, "" if key in REQUIRED else "待明确")
        data[key] = single_line(value, key)
    slug = data["slug"]
    installed = data.get("installed", [])
    if not isinstance(installed, list) or not all(isinstance(s, str) for s in installed):
        raise ValueError("installed 应为已核实的 Skill 名称数组")

    name = data["name"]
    repo = record["github"]["repository"]
    labels = [
        {"title": f"{i:02} · {code} {title}", "hex_color": color}
        for i, (code, title, color) in enumerate(STAGES, 1)
    ]
    links = {}
    github_url = f"https://github.com/roveforge/{repo}"
    if "github_url" in data:
        if data["github_url"] != github_url:
            raise ValueError(f"GitHub 地址与计划仓库不符，请核实 {github_url}")
        links["GitHub"] = github_url
    if "pm_url" in data:
        if not data.get("pm_id"):
            raise ValueError("需要真实的 Vikunja 项目 ID")
        links["Vikunja"] = check_link(data.get("pm_url"), "pm.roveforge.cn")
        project = re.match(r"^/projects/(\d+)(?:/|$)", urlsplit(links["Vikunja"]).path)
        if project and int(project.group(1)) != data["pm_id"]:
            raise ValueError("Vikunja 链接中的项目 ID 与输入不符")
    if "outline_url" in data:
        links["Outline"] = check_link(data["outline_url"], "kb.roveforge.cn")
    plan_url = check_link(data["plan_url"], "kb.roveforge.cn") if "plan_url" in data else None
    existing = bool(saved or links or plan_url or any(data.get(key) for key in IDS))
    concept_plan, tasks = concept(data, labels[0]["title"], plan_url, existing)

    def nav(exclude=None):
        return " · ".join(f"[{k}]({v})" for k, v in links.items() if k != exclude)

    homepage = f"""{data['summary']}

**产品标识**　{slug}　 **负责人**　{data['owner']}　 **立项日期**　{data['date']}

**项目状态**　已立项　 **当前阶段**　{labels[0]['title']}　 **阶段状态**　进行中

{nav('Outline')}

## 研发路线图

{roadmap()}

## 当前进展

- 近期成果　完成立项信息确认
- 当前工作　产品定义
- 主要风险　待评估
- 下一步　{TASKS['T1'][0]}

## 产品介绍

- 背景　{data['background']}
- 目标　{data['goal']}
- 目标用户　{data['audience']}
- 初步范围　{data['scope']}

## 项目文档

{concept_plan['index']}"""
    files = {".gitignore": ".env\n.env.local\n*.pem\n*.key\n.DS_Store\n"}
    files["README.md"] = f"# {name}\n\n{data['summary']}\n\n{nav('GitHub')}".rstrip() + "\n"
    resources = [f"- 产品标识　{slug}"]
    for platform, url in links.items():
        suffix = f"（项目 ID {data['pm_id']}）" if platform == "Vikunja" else ""
        resources.append(f"- {platform}　{url}{suffix}")
    resource_list = "\n".join(resources)
    rules = "".join(f"- {rule}\n" for s, rule in SKILLS.items() if s in installed)
    files["AGENTS.md"] = f"""# {name}

{data['summary']}

## 项目资源

{resource_list}

## 工作约定

- 使用中文沟通，代码和技术标识使用英文。
- 在 Outline 核对需求、方案与决策，在 Vikunja 核对任务状态，在 Git 核对实现和版本。
- 需求变更与阶段验收由项目负责人确认。
- 禁止提交凭据、密钥和敏感数据。
{rules}"""
    return {
        "root": str(Path.cwd().resolve()),
        "directory": directory_plan(slug),
        "product": {key: data[key] for key in REQUIRED},
        "reuse_ids": {key: data[key] for key in IDS if data.get(key)},
        "github": {"organization": "roveforge", "name": repo, "private": True,
                   "autoInit": False, "description": data["summary"]},
        "repository_settings": {"default_branch": "main", "has_issues": False, "has_wiki": False},
        "outline": None if data.get("outline_id") or "Outline" in links or plan_url else
                   {"title": name, "text": homepage, "publish": True},
        "concept": concept_plan,
        "vikunja": {
            "title": name, "description": f"{data['summary']}\n\n{nav('Vikunja')}".strip(),
            "columns": ["待办", "进行中", "待验收", "已完成"], "labels": labels,
            "tasks": tasks,
        },
        "missing_links": [k for k in ("GitHub", "Outline", "Vikunja") if k not in links],
        "missing_skills": [s for s in SKILLS if s not in installed],
        "files": files,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(build(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        sys.exit(f"无法生成立项计划：{error}")
