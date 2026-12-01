# llm-wiki Schema (위키 운영 규칙)

> Karpathy LLM-Wiki 패턴의 **세 번째 층(Schema)** 입니다. 이 저장소에서 위키를 쓰거나 고치는 LLM·에이전트·사람은 이 규칙을 따릅니다.
> 사람과 LLM이 함께 다듬는 문서이며, 규칙이 바뀌면 이 파일을 먼저 고칩니다.
> `AGENTS.md`는 Codex·Cursor·Gemini CLI 등 여러 에이전트가 읽는 공통 규칙 파일입니다. Claude Code는 `CLAUDE.md`의 `@AGENTS.md` 한 줄로 이 파일을 불러옵니다. **규칙은 이 파일에만 씁니다.**

## 1. 3개 층

| 층 | 위치 | 규칙 |
|---|---|---|
| ① Raw sources (원본) | `storage/raw/confluence/{스페이스 키}/`, `storage/raw/slack/{채널명}/`, `storage/raw/jira/{프로젝트 키}/`, `storage/raw/repos/{레포}/` (Git clone) | **절대 수정하지 않는다.** 다시 수집할 때만 덮어쓴다 |
| ② Wiki (위키) | `storage/wiki/` | LLM이 쓰고 계속 고친다. 사람은 읽고 검토한다 |
| ③ Schema (규칙) | `AGENTS.md` (이 파일) | 위키 구조·작성 규칙·작업 순서 |

## 2. 페이지 종류 (Frontmatter `type`)

| type | 폴더 | 무엇을 쓰나 | 예 |
|---|---|---|---|
| `overview` | `overview/` | 전체를 한눈에 보는 시작 페이지 | 프로젝트 개요 |
| `synthesis` | `synthesis/` | 여러 원본을 엮은 현황·결론. 새 원본이 오면 갱신 | 프로젝트 진행 현황 |
| `entity` | `entities/` | 사람·팀·시스템·도구 (대상 1개 = 페이지 1개) | 홍길동, Jira, Kafka |
| `concept` | `concepts/` | 주제·용어·아이디어 | 메시지 큐, 목업 UI |
| `comparison` | `comparisons/` | 두 개 이상을 표로 비교 | Kafka vs RabbitMQ |
| `summary` | `summaries/{meetings,slack,issues,repos,knowledge}/` | **원본 1개당 요약 1개** (회의록 1건, Slack 하루, Jira 에픽·중요 이슈 1건, Git 레포 1개 스냅샷) | 2026-10-26 … 회의록, Slack #dev 2026-10-27 |

## 3. Frontmatter

```yaml
---
title: 홍길동                 # 페이지 이름 = [[링크]] 대상. 파일명도 이 값
type: entity                 # 위 6가지 중 하나 (필수)
category: meetings           # summary일 때만: meetings / slack / issues / repos / knowledge
summary: 프로젝트 팀원. ...    # index.md에 쓰이는 한 줄 요약 (필수로 채운다)
tags: [person]
aliases: [U0XXXXXXXXX]       # 다른 이름 (Slack ID, 영문명, 계정명) - 링크·검색에 사용
source_id: confluence-4653163 # summary일 때 원본 ID
updated: '2026-10-27'         # 저장 시 자동
---
```

## 4. 링크 규칙
- 페이지끼리는 `[[페이지 제목]]`으로 연결한다. (Obsidian 호환)
- **요약 페이지** 끝에는 `## 관련 페이지`에 등장한 엔티티·개념·비교 페이지를 링크한다.
- **엔티티·개념 페이지**는 `## 출처별 내용` 아래 `### [[요약 페이지 제목]]` + 그 원본에서 알 수 있는 사실 불릿으로 근거를 남긴다.
- 없는 페이지로 링크하지 않는다. 필요하면 페이지를 먼저 만든다 (`lint`가 깨진 링크를 찾는다).

## 5. 특별한 파일 2개

| 파일 | 역할 | 규칙 |
|---|---|---|
| `storage/wiki/index.md` | 모든 페이지의 링크 + 한 줄 요약을 종류별로 정리한 목차 | **질문을 받으면 가장 먼저 읽는다.** 직접 고치지 않는다 (페이지 저장 시 자동 생성) |
| `storage/wiki/log.md` | 언제 무엇을 넣고(ingest), 묻고(query), 점검(lint)·수정(update)했는지 기록 | **덧붙이기만 한다.** 형식: `## [YYYY-MM-DD HH:MM] 작업 \| 제목` + 상세 불릿 |

## 6. 작업 순서

### Ingest (원본 넣기)
1. 원본을 `storage/raw/`에 수집한다 (`fetch-page`, `fetch-slack`)
2. 원본 1개당 **요약 페이지**를 만든다. 담당자·기한·숫자 같은 **표는 원문 그대로** 옮긴다
3. 등장한 엔티티·개념 페이지를 만들거나 `## 출처별 내용`에 사실을 추가한다
4. 관련 종합(synthesis) 페이지를 갱신한다 (결정 사항·할 일·미결 사항)
5. `index.md` 갱신 (자동), `log.md`에 `ingest` 기록 (자동)

### Query (묻기)
1. `index.md`를 먼저 읽고 관련 페이지를 고른다
2. 관련 페이지(RAG 검색 결과)를 읽고 `[[출처]]`와 함께 답한다
3. 다시 쓸 만한 답은 `--save comparison|synthesis|concept`으로 위키 페이지로 저장한다

### Lint (점검)
- 주기적으로 `python main.py lint` → 깨진 링크, 고아 페이지, 한 줄 요약 누락, 출처 없는 엔티티·개념
- 내용이 사실인지는 **사람이 원본과 대조해** 판단한다

## 7. 작성 원칙
- 원본에 없는 내용은 쓰지 않는다. 추정은 **추정**이라고 쓴다 (예: Slack ID → 이름 매핑)
- 소형 LLM(gemma3:4b) 요약은 오류가 잦다. 저장 전 원본과 대조하고, 틀린 곳은 고친 뒤 `log.md`에 `update`로 남긴다
- Slack 요약 페이지에는 `## 원문 대화`(원문 그대로)를 함께 둔다. LLM이 놓친 내용도 검색되게 하기 위해서다
- 자료는 `.env`의 `CONFLUENCE_SPACE_KEY` 스페이스에서 가져오고, 티켓은 `JIRA_PROJECT_KEY` 프로젝트에 발행한다
- **사실과 해석 구분:** 원본에 적혀 있지 않은 추론(두 결정이 같은 문제를 다룬다, A가 B를 대체한다 등)은 `> 해석:` 인용블록으로 쓴다
- **불일치:** 원본끼리, 또는 원본과 위키가 다르면 임의로 한쪽을 고르지 않는다. 양쪽을 다 적고 종합(synthesis) 페이지의 「미결 사항」에 항목을 추가한다. 해결되면 취소선 + 결론으로 남긴다

## 8. 민감 정보와 반영 이력

### 민감 정보 금지
- 이메일, 내부 IP, 토큰·비밀번호·API 키는 위키에 옮기지 않는다. 원본에 있어도 옮기지 않는다 (`lint`가 패턴을 찾는다)
- Jira 티켓 원본(`storage/raw/jira/`)에는 담당자·보고자 실명이 있다. 원본에만 두고, 요약·종합 페이지에서는 필요할 때만 엔티티 링크로 쓴다
- 사람은 엔티티 페이지로 다룰 수 있지만, 연락처·개인 신상은 적지 않는다

### 반영 이력 (Provenance)
- CLI 밖에서(LLM 에이전트·사람이 손으로) `storage/wiki/` 페이지를 추가·수정·삭제할 때는 **먼저** `storage/logs/wiki-log-YYYY-MM.md`에 기록한다. `YYYY-MM`은 기록일 기준 연월이며, 파일이 없으면 새로 만든다
  ```markdown
  ## YYYY-MM-DD — <작업 요약>
  - 작성 주체: <요청자 역할> 요청 / <LLM·도구명> 작성
  - 대상 페이지: [[페이지]] (추가 | 수정 | 삭제)
  - 내용: <추가·변경할 내용 요약>
  - 근거: <storage/raw/ 파일 · URL · "사용자 전언(별도 자료 없음)">
  ```
- 추가 전용이다. 잘못된 기록은 지우지 말고 정정 항목을 덧붙인다. 작성 주체는 역할이나 도구명으로 적는다
- 이 이력은 `log.md`(작업 기록)를 대체하지 않는다. 손으로 고친 뒤에는 `log.md`에도 `update`로 남긴다

## 9. Claude Code 스킬 (`.claude/skills/`)

- 반영 대상 원본 목록: `.claude/skills/repo-sync/sources.txt` (`git org:<조직>` · `git owner/repo` · `jira <키>` · `confluence <키>`)
- 원본별 반영 기준점: `storage/sync-state.json` (Git 커밋 · Jira `updated` · Confluence 동기화 날짜). 스킬이 반영 후 갱신한다
- Claude Code가 손으로 쓴 페이지는 `python main.py reindex-wiki`로 `index.md`에 반영한다

| 사용자가 이렇게 말하면 | 스킬 | 하는 일 |
|---|---|---|
| "레포 변경내용 반영해줘", "컨플루언스 반영해줘", "지라 반영해줘" | `repo-sync` | Git 레포(조직 전체 가능)·Jira·Confluence에서 반영 기준점(`storage/sync-state.json`) 이후 변경분만 위키에 반영 |
| "지라 확인해줘", "티켓 최신화해줘" | `jira-sync` | Jira 프로젝트(`JIRA_PROJECTS`) 티켓을 `storage/raw/jira/`에 받고 새 티켓·상태 변경·새 댓글과 위키 반영 후보를 보고. 위키 반영은 원할 때만 |
| "슬랙 반영해줘" | `source-sync` | Slack에서 마지막으로 받은 날짜 이후 대화만 수집 → 요약 → 원본 대조 검토 |
| "위키 최신화해줘" | `repo-sync` → `source-sync` | 위 둘을 차례로 실행 |
| "브랜치 최신화 해줘", "main이랑 맞춰줘" | `git-sync-main` | 작업 브랜치 ⇄ main 양방향 merge·push |
| "프로젝트 환경 구축", "개발 환경 세팅해줘" | `dev-env-setup` | `repos.txt`의 모듈 레포를 이 위키와 같은 상위 폴더에 clone하고 `~/.claude/CLAUDE.md`에 위치 등록 |

## 10. 커밋
- 커밋 전에 `git config user.email`이 이 저장소에 쓰기로 한 계정인지 확인한다. 아니면 이 저장소에만 `git config user.name/user.email`을 설정한다
- `storage/`는 업무 데이터라 커밋하지 않는다 (`.gitkeep`과 가상 예시만 `git add -f`)
- 성격이 다른 변경(코드 / 스키마·스킬 / 문서)은 커밋을 나눈다. 커밋 전에 `python main.py lint`를 돌린다
