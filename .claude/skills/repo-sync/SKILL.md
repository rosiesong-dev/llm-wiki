---
name: repo-sync
description: Git 레포·Jira·Confluence에서 마지막 위키 반영 이후 바뀐 내용만 찾아 위키(레포 스냅샷·이슈 요약·회의록 요약, 엔티티·개념·종합 페이지, index·log)에 반영하고 반영 기준점(storage/sync-state.json)을 올린다. org:<조직>으로 조직 레포 전체도 본다. Use when the user says 레포 변경내용 반영해줘, 위키 최신화해줘, 전체 반영해줘, 지라 반영해줘, 컨플루언스 반영해줘, <레포> 변경 반영해줘, sync repos.
argument-hint: [git | jira | confluence | owner/repo | 프로젝트 키 ... (생략하면 sources.txt 전체)]
---

# 원본 변경내용 반영 (Git 레포 · Jira · Confluence → 위키)

대상 원본은 [sources.txt](sources.txt)가 기준이다 (`git org:<조직>` · `git owner/repo` · `jira <키>` · `confluence <키>`).
인자 `$ARGUMENTS`가 있으면 그 종류나 대상만 처리한다. Slack은 `source-sync` 스킬이 맡는다.

이 스킬은 **원본별 「반영 기준점」 이후 변경분만** 읽어 위키에 반영한다. 기준점은 `storage/sync-state.json`에 있다.
규칙은 `AGENTS.md`(페이지 종류·링크·작성 원칙·민감 정보·반영 이력)를 따른다.

```json
{
  "git":        { "my-org/backend-api": { "branch": "main", "commit": "a1b2c3d", "date": "2026-12-01" } },
  "jira":       { "DEV": { "updated": "2026-12-01T10:20:00.000+0900" } },
  "confluence": { "DEV": { "synced": "2026-12-01" } }
}
```

## 지켜야 할 것

- `storage/raw/` 아래(`repos/`·`jira/`·`confluence/`)는 **읽기 전용**이다. 레포 clone에서는 `fetch`·`log`·`diff`·`show`만 하고, 파일 수정·`checkout`·커밋을 하지 않는다.
- 원본에 있어도 이메일·IP·토큰·비밀번호·접속 문자열은 위키에 옮기지 않는다. Jira 담당자는 이름 대신 역할·팀으로 적어도 된다.
- 원본끼리 다르면(예: 레포 README와 Confluence 설계 문서, Jira 상태와 회의록) 한쪽을 고르지 말고 양쪽을 다 적고 종합 페이지 「미결 사항」에 남긴다.
- `wiki/`를 고치기 **전에** `storage/logs/wiki-log-YYYY-MM.md`에 먼저 기록한다. `log.md`의 과거 기록은 고치지 않는다.
- 자격 증명이 없어 수집이 실패하면 그 원본은 멈추고 알린다. 토큰·비밀번호를 대신 입력하지 않는다. 나머지 원본은 계속 진행한다.

## 절차

### 1. 대상과 기준점

```bash
cat .claude/skills/repo-sync/sources.txt | grep -vE '^\s*(#|$)'
cat storage/sync-state.json 2>/dev/null || echo '{}'        # 없으면 처음 실행
```

- 처음 반영하는 원본(기준점 없음)은 **전체**를 읽고 페이지를 새로 만든다. 레포가 많으면 몇 개씩 나눠 진행하고, 처음에 사용자에게 개수를 알린다.

### 2. 원본 수집

| 원본 | 명령 | 저장 위치 |
|---|---|---|
| Git | `bash tools/sync_repos.sh` (여러 gh 계정이면 `GH_USER=<계정> bash tools/sync_repos.sh`) | `storage/raw/repos/<레포>/` |
| Jira | `jira-sync` 스킬 1~2단계 (`python main.py fetch-jira --project <키>`) | `storage/raw/jira/<키>/<이슈 키>.md`, `_index.md`, 변경 보고 `_last-sync.md` |
| Confluence | `python main.py sync` | `storage/raw/confluence/<스페이스>/` |

- `sync_repos.sh`가 `org:<조직>`을 레포 목록으로 펼친다. sources.txt에 없던 새 레포가 나오면 "새 레포"로 따로 보고한다.

### 3. 변경분 파악

**Git** — 레포마다 기준 커밋 이후:
```bash
R=storage/raw/repos/<레포>; BASE=<기준 커밋>; BR=<브랜치>
git -C $R log --format='%h %cs %s' $BASE..origin/$BR
git -C $R diff --stat $BASE..origin/$BR
```
- **영향 있음**: README·CLAUDE.md/AGENTS.md·`docs/`, 최상위·2단계 디렉터리 추가·삭제, CI(`.github/workflows/`), Dockerfile, 배포 매니페스트, API 명세(openapi), 의존성 큰 변경, 다른 레포 이름이 새로 나오는 곳
- **영향 없음**: 코드 내부 수정, 테스트, 포맷 변경. log에 건수만 적는다
- 영향 있는 파일은 diff만 보지 말고 현재 파일 전체(`git -C $R show origin/$BR:<경로>`)를 읽는다.

**Jira** — `storage/raw/jira/_last-sync.md`(새 티켓·상태 변경·새 댓글)와, 기준 `updated` 이후 바뀐 티켓(`storage/raw/jira/<키>/*.md` 프론트매터 `updated` > 기준):
- **영향 있음**: 새 에픽·스토리, 상태 변경(특히 완료·보류), 우선순위 상향, 결정이 담긴 댓글, 다른 이슈·레포와의 연결(issuelinks)
- **영향 없음**: 라벨·담당자만 바뀐 것, 단순 진행 댓글

**Confluence** — 기준일 이후 새로 받았거나 바뀐 페이지 (`build-wiki`가 처리).

### 4. 위키 반영

| 원본 | 페이지 | 규칙 |
|---|---|---|
| Git 레포 | `summaries/repos/<레포> 스냅샷.md` (type `summary`, category `repos`, `source_id: git-<owner>/<repo>`) | 레포 1개당 1페이지. 순서: 목적 → 기술 스택 → 구조 → 핵심 구성요소 → 실행·배포 → 관련 레포 → 원본 문서 → 반영 이력 표(`날짜 \| 기준..새 커밋 \| 요지`). 머리에 `> 원본: https://github.com/<owner>/<repo> · 브랜치 <BR> · 반영 기준 커밋 <해시> (<날짜>)` |
| Git 레포 | `entities/<레포>.md` (type `entity`, tags `[repo]`) | 시스템 엔티티. `## 출처별 내용`의 `### [[<레포> 스냅샷]]` 아래 핵심 사실. 레포끼리 참조하면 양쪽 「관련 레포」에 모두 적는다 |
| Jira | `summaries/issues/<이슈 키> <제목>.md` (type `summary`, category `issues`, `source_id: jira-<이슈 키>`) | **에픽·중요 이슈만** 1건당 1페이지 (상태·결정·남은 일). 작은 이슈는 관련 에픽 페이지나 종합 페이지의 표 한 줄로 |
| Confluence | `python main.py build-wiki` | 만들어진 요약을 원본과 대조해 고친다 (`AGENTS.md` 7절) |
| 공통 | 종합(`synthesis/`) 페이지 | 결정 사항·할 일·미결 사항 갱신. Jira 상태와 회의록 결정이 다르면 「미결 사항」에 |

- 페이지는 `[[링크]]` 규칙과 frontmatter(`summary` 한 줄 요약 필수)를 지킨다.
- 손으로 쓴 페이지는 `python main.py reindex-wiki`로 `index.md`에 반영한다.

### 5. 기준점 · 기록

1. **`storage/sync-state.json`** — 반영한 원본의 기준점을 새 값으로 고친다 (Git: 새 커밋·날짜, Jira: 반영한 이슈 중 가장 최근 `updated`, Confluence: 오늘).
2. **`log.md`** — 맨 아래에 추가:
   ```
   ## [YYYY-MM-DD HH:MM] update | 원본 변경 반영 (git N개 레포, jira <키> M건, confluence K건)
   - 원본: <레포> <기준>..<새 해시> N건, <이슈 키 …>, <Confluence 페이지 …>
   - 갱신: [[페이지]] (무엇을), …
   - 메모: 반영하지 않은 변경과 이유, 새 레포 발견 여부
   ```
3. `python main.py reindex-wiki` → `python main.py index` (RAG 인덱스).

### 6. 점검 · 보고

- `python main.py lint` — 깨진 링크·고아 페이지·요약 누락·출처 없음·민감 정보.
- 사용자에게 짧게 보고한다: 원본별 반영 범위, 새로 만든·고친 페이지, 새 미결 사항, 반영하지 않은 것, 새 레포. 커밋은 하지 않는다 (`storage/`는 업무 데이터).
