---
name: source-sync
description: Slack 채널에서 마지막 위키 반영 이후 새로 생긴 대화만 수집해 위키(날짜별 Slack 요약, 엔티티·개념·종합 페이지, index·log)에 반영하고, 소형 LLM이 쓴 요약을 원본과 대조해 고친다. Git 레포·Jira·Confluence는 repo-sync가 맡는다. Use when the user says 슬랙 반영해줘, 슬랙 최신화해줘, Slack 대화 반영해줘, sync slack.
argument-hint: [채널 이름 ... (생략하면 수집된 전체 채널)]
---

# Slack 대화 반영 (Slack → 위키)

원본은 `storage/raw/slack/<채널>/YYYY-MM-DD.json`(수정 금지)이고, 위키는 `storage/wiki/`다.
이 스킬은 **마지막으로 받은 날짜 이후 새로 생긴 대화만** 받아 위키에 반영한다.
Git 레포·Jira·Confluence는 `repo-sync` 스킬이 맡는다. "위키 최신화해줘"는 `repo-sync`를 돌린 뒤 이 스킬도 이어서 돌린다.
규칙은 `AGENTS.md`(페이지 종류·링크 규칙·작성 원칙·민감 정보·반영 이력)를 따른다.

## 지켜야 할 것

- `storage/raw/` 아래 파일은 **고치지 않는다.** 다시 수집할 때만 CLI가 덮어쓴다.
- 원본에 있어도 이메일·IP·토큰·비밀번호는 위키에 옮기지 않는다.
- 대화와 다른 원본(회의록·Jira)이 다르면 한쪽을 고르지 말고 양쪽을 다 적고 종합 페이지 「미결 사항」에 남긴다.
- `log.md`의 과거 기록은 고치지 않는다. 손으로 고친 내용은 `storage/logs/wiki-log-YYYY-MM.md`에 **먼저** 적는다.
- Slack 토큰이 없어 수집이 실패하면 멈추고 알린다. 토큰을 대신 입력하지 않는다 (`set-slack-token`은 사용자가 직접 실행).

## 절차

### 1. 기준 시점

```bash
ls storage/raw/slack/*/ | tail -3                     # 채널별 마지막으로 받은 날짜
grep -E '^## \[' storage/wiki/log.md | tail -5
```

- Slack 기준 = 채널 폴더의 가장 최근 `YYYY-MM-DD.json`. 오늘까지의 일수를 `--days`로 쓴다 (마지막 날은 다시 받아 덮어쓴다: 그날 뒤늦게 달린 스레드 답글을 받기 위해).

### 2. 수집과 위키 생성

```bash
python main.py fetch-slack --days <N> [--channel <채널 ID>]
python main.py build-slack-wiki [--channel <채널 이름>]    # 이미 만든 날짜는 건너뜀
python main.py index
```

- 새로 생긴 대화가 없으면 "변경 없음"으로 보고하고 끝낸다.
- 마지막 날짜를 다시 만들어야 하면 `build-slack-wiki --date <그 날짜> --force`로 그날만 다시 만든다.

### 3. 요약 검토 (원본 대조)

새로 만들어진 Slack 요약 페이지마다 원본 JSON과 대조한다. 소형 LLM 요약은 오류가 잦다 (`AGENTS.md` 7절).

- 원본에 없는 사람·결정이 들어가지 않았는지, 결정·할 일·기한이 원문과 같은지 본다.
- 틀린 곳은 고치기 **전에** `storage/logs/wiki-log-YYYY-MM.md`에 기록하고, 고친 뒤 `log.md`에 `update`로 남긴다. 손으로 고친 뒤 `python main.py reindex-wiki`.
- 엔티티·개념 페이지의 `## 출처별 내용`에 새 요약이 연결됐는지, 종합 페이지(결정 사항·할 일·미결 사항)가 새 내용을 반영하는지 확인하고 빠진 것을 채운다.

### 4. 점검 · 보고

- `python main.py lint` — 깨진 링크·고아 페이지·요약 누락·출처 없음·민감 정보.
- 사용자에게 짧게 보고한다: 채널·날짜 범위, 새로 만든·고친 위키 페이지, 원본 대조에서 고친 것, 새 미결 사항, lint 결과. 커밋은 하지 않는다.
