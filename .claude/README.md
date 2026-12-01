# Claude Code 스킬

이 저장소를 Claude Code로 열면 `.claude/skills/`의 스킬이 자동으로 로드된다. 아래 말을 하면 Claude가 해당 스킬의 절차대로 작업한다. 규칙은 [AGENTS.md](../AGENTS.md)를 따른다.

## 한눈에 보기

| 스킬 | 이렇게 말하면 실행 | 하는 일 | 바뀌는 곳 | 커밋·push |
|---|---|---|---|---|
| [`repo-sync`](skills/repo-sync/SKILL.md) | "레포 변경내용 반영해줘", "지라 반영해줘", "컨플루언스 반영해줘" | Git 레포(조직 전체 가능)·Jira·Confluence에서 마지막 반영 이후 바뀐 내용만 위키에 반영하고 기준점을 올림 | `storage/raw/`, `storage/wiki/` 페이지, `storage/sync-state.json`, `storage/logs/` | 하지 않음 (`storage/`는 업무 데이터) |
| [`jira-sync`](skills/jira-sync/SKILL.md) | "지라 확인해줘", "티켓 최신화해줘" | Jira 티켓을 받아 새 티켓·상태 변경·새 댓글과 위키 반영 후보를 보고 (위키 반영은 원할 때만) | `storage/raw/jira/` (원하면 `storage/wiki/`) | 하지 않음 |
| [`source-sync`](skills/source-sync/SKILL.md) | "슬랙 반영해줘" | Slack에서 마지막으로 받은 날짜 이후 대화만 수집해 위키에 반영하고, 요약을 원본과 대조해 고침 | `storage/raw/slack/`, `storage/wiki/` 페이지, `storage/logs/` | 하지 않음 (`storage/`는 업무 데이터) |
| [`git-sync-main`](skills/git-sync-main/SKILL.md) | "브랜치 최신화 해줘", "main이랑 맞춰줘" | 작업 브랜치와 `main`을 양방향으로 맞춤 | git 브랜치 | 함 (merge 후 push) |
| [`dev-env-setup`](skills/dev-env-setup/SKILL.md) | "프로젝트 환경 구축", "개발 환경 세팅해줘" | `repos.txt`의 모듈 레포를 clone하고 내 `~/.claude/CLAUDE.md`에 위치 등록 | 위키와 같은 상위 폴더의 레포 폴더, `~/.claude/CLAUDE.md` | 하지 않음 |

## 사용 순서

```
[처음 한 번]  dev-env-setup                       모듈 레포 clone + ~/.claude/CLAUDE.md 등록
              sources.txt 에 반영할 원본 적기       git org:<조직> / jira <키> / confluence <키>
[수시로]      jira-sync     티켓 변화만 빨리 확인 ("지라 확인해줘")
[평소]        ① repo-sync   Git·Jira·Confluence 반영
              ② source-sync Slack 반영              ("위키 최신화해줘" = ① → ②)
              ③ git-sync-main  코드·스키마를 바꿨을 때만 (storage/ 는 커밋하지 않음)
```
