---
name: jira-sync
description: Jira 프로젝트(JIRA_PROJECTS)의 티켓을 받아 storage/raw/jira/<프로젝트>/<키>.md와 _index.md를 최신으로 갱신하고, 지난번 이후 새로 생긴 티켓·상태가 바뀐 티켓·새 댓글과 위키 반영 후보를 요약해 보고한다. 위키 반영은 사용자가 원할 때만 한다. Use when the user says 지라 확인해줘, jira 확인해줘, 지라 티켓 업데이트해줘, 티켓 최신화해줘, sync jira.
argument-hint: [프로젝트 키 ... (생략하면 JIRA_PROJECTS 전체)]
---

# Jira 티켓 동기화 (Jira → storage/raw/jira)

Jira 티켓을 `storage/raw/jira/<프로젝트>/`에 Markdown으로 받아 두고, 무엇이 바뀌었는지 알려 준다.
받는 코드는 `llm_wiki/jira_sync.py`(`python main.py fetch-jira`)다. 이 스킬은 그것을 한 번 돌리고 바뀐 내용을 읽어 보고한다.
위키 전체 반영(Git·Confluence와 함께)은 `repo-sync`가 이 스킬의 1~2단계를 쓴다.

## 지켜야 할 것

- `storage/raw/jira/`는 **생성물**이다. 손으로 고치지 않는다. 다음 동기화가 덮어쓴다.
- 토큰은 `.env`의 `JIRA_TOKEN`(또는 자격 증명 관리자)에만 있다. 출력·로그·문서에 옮기지 않는다. 값을 대신 받아 적지 않는다.
- 로그인 실패(401·403)는 **다시 시도하지 않는다** (사내 계정 잠금 방지). 사용자에게 토큰·계정 확인을 요청하고 멈춘다.
- 티켓에는 담당자·보고자 **실명**이 있다. 원본에만 두고, 위키에 옮길 때는 필요한 경우에만 엔티티 링크로 쓴다 (`AGENTS.md` 8절).
- 이 스킬은 `storage/raw/jira/`만 갱신한다. 위키 페이지 반영은 사용자가 원할 때 따로 한다 (5단계).
- 커밋하지 않는다 (`storage/`는 업무 데이터).

## 절차

### 1. 받기

저장소 루트에서:

```bash
python main.py fetch-jira                       # JIRA_PROJECTS 전체 (없으면 JIRA_PROJECT_KEY)
python main.py fetch-jira --project $ARGUMENTS  # 인자로 프로젝트를 고름 (쉼표 구분)
```

- 프로젝트마다 `Jira <키>: 이슈 N건, 바뀐 파일 M개 (새 티켓 …, 상태 변경 …, 새 댓글 …)`가 나온다. 같은 내용이 `storage/raw/jira/_last-sync.md`에 저장된다.
- 패키지 오류가 나면 `pip install -r requirements.txt` 뒤 다시 한다.
- `JIRA_BASE_URL`·`JIRA_TOKEN`이 없다는 메시지면 사용자에게 `.env`에 넣어 달라고 한다.

### 2. 바뀐 것 읽기

```bash
cat storage/raw/jira/_last-sync.md
```

- **새 티켓**: 처음 받은 파일. **상태 변경**: `이전 → 지금`. **새 댓글**: 늘어난 개수. **기타**: 제목·설명·우선순위 등 그 밖의 변경.
- 상태·댓글이 바뀐 티켓은 `storage/raw/jira/<프로젝트>/<키>.md`를 열어 마지막 댓글을 읽는다.
- `storage/`는 git에 없으므로 `git diff`로는 볼 수 없다. 변경은 이 보고서가 기준이다.

### 3. 위키와 관련 있는 티켓 고르기

바뀐 티켓 중 위키에 영향이 있을 만한 것을 표시한다.

- 제목·설명에 위키에 있는 엔티티·개념(`storage/wiki/index.md`의 페이지 제목, `sources.txt`의 레포 이름)이 나오는 것
- 에픽, 우선순위가 높은 것, 상태가 완료·보류로 바뀐 것
- 종합 페이지 「미결 사항」·「할 일」 항목과 관련된 것 (완료되면 그 항목을 닫을 근거)

### 4. 보고

짧게 알린다.

- 프로젝트별: 전체 건수, 새 티켓, 상태 변경, 새 댓글 수
- 새 티켓·상태 변화 목록 (키, 제목, 이전 → 지금 상태). 많으면 위키 관련 있는 것만 보이고 나머지는 건수로
- 위키 반영 후보(3단계)와 어느 페이지에 해당하는지
- 바뀐 것이 없으면 "변경 없음"

### 5. (사용자가 원하면) 위키 반영

- 위키 페이지를 고치기 **전에** `storage/logs/wiki-log-YYYY-MM.md`에 먼저 기록한다. 근거는 `storage/raw/jira/<프로젝트>/<키>.md`와 티켓 URL.
- 에픽·중요 티켓은 `summaries/issues/<키> <제목>.md` (type `summary`, category `issues`, `source_id: jira-<키>`). 작은 티켓은 종합 페이지 표 한 줄로.
- 티켓은 계획·진행 상황이다. 회의록·레포에 아직 반영되지 않은 내용은 "티켓 기준"이라고 밝히고, 다르면 종합 페이지 「미결 사항」에 양쪽을 다 적는다.
- `log.md`에 `## [YYYY-MM-DD HH:MM] update | Jira 반영 …` 항목을 추가하고, `python main.py reindex-wiki` → `python main.py lint`.

## 설정

- 받을 프로젝트: `.env`의 `JIRA_PROJECTS` (쉼표 구분). 없으면 `JIRA_PROJECT_KEY`. 새 프로젝트를 늘리려면 여기에 키를 더한다.
- 주소: `.env`의 `JIRA_BASE_URL`.
- 인증: `JIRA_TOKEN`(Personal Access Token, Jira Server 8.14+ / Data Center)이 있으면 Bearer, 없으면 자격 증명 관리자의 `LLM_WIKI_JIRA_CREDENTIAL_TARGET` 계정으로 Basic 인증.
- JQL은 `project = "<키>" ORDER BY key ASC`다. 키를 따옴표로 감싼다 (`IN` 같은 키는 JQL 예약어).
- `--days N`으로 최근에 바뀐 티켓만 받을 수 있다. 이때 `_index.md`(전체 목록)는 갱신하지 않는다.
