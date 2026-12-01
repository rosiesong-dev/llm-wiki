---
name: git-sync-main
description: 현재 작업 브랜치를 main과 양방향으로 최신화. 커밋 안 된 변경은 먼저 커밋하고, origin/main을 현재 브랜치에 merge하고, 현재 브랜치를 main에 merge해 push한 뒤 작업 브랜치로 돌아온다. Use when the user says 브랜치 최신화 해줘, 내용 최신화 해줘, main이랑 맞춰줘, sync with main.
argument-hint: [기준 브랜치 (기본 main)]
---

# 브랜치 최신화 (main ⇄ 작업 브랜치)

기준 브랜치는 `$ARGUMENTS`가 있으면 그것, 없으면 `main`이다.

## 절차

1. **상태 확인**
   ```
   git branch --show-current; git status --short; git status -sb | head -1; git config user.email
   ```
   - 현재 브랜치가 `main`이면 `git pull --ff-only`만 할지 묻는다.
   - detached HEAD이거나 merge/rebase 중이면 멈추고 알린다.
   - `user.email`이 이 저장소에 쓰기로 한 계정이 맞는지 사용자에게 확인한다 (`AGENTS.md` 「커밋」).
   - 커밋하지 않은 변경이 있으면 커밋한다. 단 `storage/` 업무 데이터(`.gitkeep`·`_sample` 제외)·`.env`·비밀정보 파일·100MB 초과 파일은 넣지 않는다. 커밋 전에 `python main.py lint`를 돌리고 민감 정보가 나오면 고친다. 코드·스키마·스킬·문서 변경은 성격별로 커밋을 나눈다.

2. **main → 현재 브랜치**: `git fetch origin && git merge origin/main --no-edit`
   - 충돌 시 `log.md`처럼 추가 전용 파일은 양쪽을 다 남기고 날짜순으로 정렬한다. 그 밖의 충돌은 풀지 말고 양쪽 내용을 요약해 묻는다.

3. **현재 브랜치 push**: `git push` (upstream 없으면 `-u origin <브랜치>`)

4. **현재 브랜치 → main**
   ```
   git switch main && git pull --ff-only origin main
   git merge --ff-only <작업 브랜치> && git push origin main
   git switch <작업 브랜치>
   ```
   - `--ff-only` 실패 시 2단계부터 한 번 더. 또 실패하면 멈춘다.
   - push가 거부되면 force하지 말고 PR(`gh pr create --base main`)을 만들지 묻는다.

5. **보고**: main에서 받아 온 커밋 수, main에 올린 커밋 수, 최종 해시.
