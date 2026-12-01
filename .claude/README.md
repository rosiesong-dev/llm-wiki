# Claude Code 스킬

이 저장소를 Claude Code로 열면 `.claude/skills/`의 스킬이 자동으로 로드된다. 아래 말을 하면 Claude가 해당 스킬의 절차대로 작업한다. 규칙은 [AGENTS.md](../AGENTS.md)를 따른다.

## 한눈에 보기

| 스킬 | 이렇게 말하면 실행 | 하는 일 | 바뀌는 곳 | 커밋·push |
|---|---|---|---|---|
| [`source-sync`](skills/source-sync/SKILL.md) | "위키 최신화해줘", "슬랙 반영해줘", "컨플루언스 반영해줘" | Confluence·Slack에서 마지막 반영 이후 새로 생긴 원본만 수집해 위키에 반영하고, 요약을 원본과 대조해 고침 | `storage/raw/`, `storage/wiki/` 페이지, `storage/logs/` | 하지 않음 (`storage/`는 업무 데이터) |
| [`git-sync-main`](skills/git-sync-main/SKILL.md) | "브랜치 최신화 해줘", "main이랑 맞춰줘" | 작업 브랜치와 `main`을 양방향으로 맞춤 | git 브랜치 | 함 (merge 후 push) |
| [`dev-env-setup`](skills/dev-env-setup/SKILL.md) | "프로젝트 환경 구축", "개발 환경 세팅해줘" | `repos.txt`의 모듈 레포를 clone하고 내 `~/.claude/CLAUDE.md`에 위치 등록 | 위키와 같은 상위 폴더의 레포 폴더, `~/.claude/CLAUDE.md` | 하지 않음 |
