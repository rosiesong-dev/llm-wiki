"""Jira 티켓을 storage/raw/jira/<프로젝트>/<키>.md 와 _index.md 로 받고, 지난번과 달라진 것을 보고한다.

    python main.py fetch-jira                      # JIRA_PROJECTS 전체 (없으면 JIRA_PROJECT_KEY)
    python main.py fetch-jira --project DEV,OPS    # 프로젝트를 골라 실행
    python main.py fetch-jira --days 7             # 최근 7일 안에 바뀐 티켓만

인증: .env 의 JIRA_TOKEN(Personal Access Token, Bearer)이 있으면 그것을 쓰고,
없으면 자격 증명 관리자의 계정(LLM_WIKI_JIRA_CREDENTIAL_TARGET, Basic 인증)을 쓴다.
로그인 실패(401·403)는 재시도하지 않는다 (사내 계정 잠금 방지).
"""
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import requests
import yaml

PAGE = 100
FIELDS = [
    "summary", "issuetype", "status", "priority", "assignee", "reporter",
    "created", "updated", "resolutiondate", "labels", "parent", "description", "comment",
]


class JiraAuthError(RuntimeError):
    """로그인 거절. 재시도하지 않는다"""


def jira_projects(default_key: str) -> List[str]:
    """받을 프로젝트 키 목록: JIRA_PROJECTS(쉼표 구분) → 없으면 JIRA_PROJECT_KEY"""
    raw = os.getenv("JIRA_PROJECTS", "") or default_key
    return [p.strip() for p in raw.split(",") if p.strip()]


def jira_jql(project: str, days: Optional[int] = None) -> str:
    # 키를 따옴표로 감싼다: IN 같은 키는 JQL 예약어라 그대로 쓰면 400이 난다
    jql = f'project = "{project}"'
    if days:
        jql += f" AND updated >= -{days}d"
    return jql + " ORDER BY key ASC"


def _session(base_url: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({"Accept": "application/json", "Content-Type": "application/json"})
    token = os.getenv("JIRA_TOKEN", "")
    if token and not token.startswith("your_"):
        s.headers["Authorization"] = f"Bearer {token}"
        return s
    from llm_wiki.confluence.credential import get_windows_credential
    target = os.getenv("LLM_WIKI_JIRA_CREDENTIAL_TARGET", "wiki.example.com")
    user, password = get_windows_credential(target)
    if not user or not password:
        raise JiraAuthError(
            f".env 에 JIRA_TOKEN 이 없고 자격 증명 관리자에도 '{target}' 계정이 없습니다. "
            "JIRA_TOKEN 을 .env 에 넣거나 'python main.py set-credential' 로 계정을 등록해 주세요."
        )
    s.auth = (user.split("@")[0], password)   # Jira Server 는 이메일이 아닌 계정명으로 로그인
    return s


def fetch_all(base_url: str, project: str, days: Optional[int] = None) -> List[dict]:
    s = _session(base_url)
    issues: List[dict] = []
    start = 0
    while True:
        resp = s.post(f"{base_url}/rest/api/2/search", timeout=60, json={
            "jql": jira_jql(project, days), "startAt": start, "maxResults": PAGE, "fields": FIELDS,
        })
        if resp.status_code in (401, 403):
            raise JiraAuthError(f"Jira 로그인 거절 (HTTP {resp.status_code}). 토큰·계정을 확인하세요. 재시도하지 않습니다")
        resp.raise_for_status()
        body = resp.json()
        page = body.get("issues") or []
        issues += page
        start += len(page)
        if not page or start >= body.get("total", 0):
            break
    return issues


def _name(user: Optional[dict]) -> str:
    return (user or {}).get("displayName", "")


def render(issue: dict, base_url: str) -> str:
    f = issue["fields"]
    key = issue["key"]
    meta = {
        "key": key,
        "summary": f.get("summary") or "",
        "type": (f.get("issuetype") or {}).get("name", ""),
        "status": (f.get("status") or {}).get("name", ""),
        "priority": (f.get("priority") or {}).get("name", ""),
        "assignee": _name(f.get("assignee")),
        "reporter": _name(f.get("reporter")),
        "created": f.get("created") or "",
        "updated": f.get("updated") or "",
        "resolved": f.get("resolutiondate") or "",
        "labels": f.get("labels") or [],
        "parent": (f.get("parent") or {}).get("key", ""),
        "url": f"{base_url}/browse/{key}",
        "source": "jira",
    }
    out = ["---"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items()] + ["---", ""]
    out += [f"# {key} {meta['summary']}", "", "## 설명", "", (f.get("description") or "(없음)").strip(), ""]
    comments = (f.get("comment") or {}).get("comments") or []
    out += [f"## 댓글 ({len(comments)})", ""]
    for c in comments:
        out += [f"### {_name(c.get('author'))} · {c.get('created', '')}", "", (c.get("body") or "").strip(), ""]
    return "\n".join(out).rstrip() + "\n"


def render_index(project: str, issues: List[dict]) -> str:
    rows = ["| 키 | 제목 | 상태 | 담당자 | 수정 |", "|---|---|---|---|---|"]
    for i in sorted(issues, key=lambda x: int(x["key"].split("-")[-1]) if x["key"].split("-")[-1].isdigit() else 0):
        f = i["fields"]
        title = (f.get("summary") or "").replace("|", "\\|")
        rows.append(f"| {i['key']} | {title} | {(f.get('status') or {}).get('name', '')} "
                    f"| {_name(f.get('assignee'))} | {(f.get('updated') or '')[:10]} |")
    return f"# {project} 이슈 목록\n\n총 {len(issues)}건\n\n" + "\n".join(rows) + "\n"


def _read_meta(path: Path) -> Optional[Dict]:
    """이전에 받은 티켓 파일의 메타(상태·제목·댓글 수)"""
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    meta: Dict = {}
    if text.startswith("---"):
        parts = text.split("---", 2)
        try:
            meta = yaml.safe_load(parts[1]) or {}
        except Exception:
            meta = {}
    for line in text.splitlines():
        if line.startswith("## 댓글 ("):
            meta["comments"] = int(line[len("## 댓글 ("):].rstrip(")") or 0)
            break
    return meta


def write_if_changed(path: Path, text: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


@dataclass
class ProjectReport:
    project: str
    total: int = 0
    changed_files: int = 0
    new: List[str] = field(default_factory=list)            # "KEY 제목 (상태)"
    status: List[str] = field(default_factory=list)         # "KEY 제목: 이전 → 지금"
    comments: List[str] = field(default_factory=list)       # "KEY 제목: +N"
    other: List[str] = field(default_factory=list)          # 제목·설명 등 그 밖의 변경

    def lines(self) -> List[str]:
        out = [f"## Jira {self.project}: 이슈 {self.total}건, 바뀐 파일 {self.changed_files}개 "
               f"(새 티켓 {len(self.new)}, 상태 변경 {len(self.status)}, 새 댓글 {len(self.comments)}, 기타 {len(self.other)})"]
        for title, items in (("새 티켓", self.new), ("상태 변경", self.status), ("새 댓글", self.comments), ("기타 변경", self.other)):
            if items:
                out += ["", f"### {title}"] + [f"- {x}" for x in items]
        return out


def sync_project(base_url: str, raw_jira_dir: Path, project: str, days: Optional[int] = None) -> ProjectReport:
    issues = fetch_all(base_url, project, days)
    out_dir = raw_jira_dir / project
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = ProjectReport(project, total=len(issues))
    for i in issues:
        key, f = i["key"], i["fields"]
        path = out_dir / f"{key}.md"
        before = _read_meta(path)
        if not write_if_changed(path, render(i, base_url)):
            continue
        rep.changed_files += 1
        title = f.get("summary") or ""
        now_status = (f.get("status") or {}).get("name", "")
        now_comments = len((f.get("comment") or {}).get("comments") or [])
        if before is None:
            rep.new.append(f"{key} {title} ({now_status})")
            continue
        touched = False
        if before.get("status") != now_status:
            rep.status.append(f"{key} {title}: {before.get('status')} → {now_status}")
            touched = True
        if now_comments > int(before.get("comments") or 0):
            rep.comments.append(f"{key} {title}: +{now_comments - int(before.get('comments') or 0)}")
            touched = True
        if not touched:
            rep.other.append(f"{key} {title}")
    # --days 로 일부만 받았으면 _index.md 는 그대로 둔다 (전체 목록이 아니므로)
    if not days:
        write_if_changed(out_dir / "_index.md", render_index(project, issues))
    return rep


def sync_projects(base_url: str, raw_jira_dir: Path, projects: List[str], days: Optional[int] = None) -> str:
    """프로젝트별로 받고, 변경 보고서를 storage/raw/jira/_last-sync.md 에 남긴 뒤 그 내용을 돌려준다"""
    from datetime import datetime
    lines = [f"# Jira 동기화 보고 ({datetime.now():%Y-%m-%d %H:%M})", ""]
    for p in projects:
        lines += sync_project(base_url, raw_jira_dir, p, days).lines() + [""]
    text = "\n".join(lines).rstrip() + "\n"
    raw_jira_dir.mkdir(parents=True, exist_ok=True)
    (raw_jira_dir / "_last-sync.md").write_text(text, encoding="utf-8")
    return text
