#!/usr/bin/env bash
# Git 레포를 storage/raw/repos/<레포>/ 에 clone 하거나 fetch + fast-forward 한다 (원본 ①층, 읽기 전용).
# 사용: bash tools/sync_repos.sh [owner/repo | org:<조직> ...]
#       인자가 없으면 .claude/skills/repo-sync/sources.txt 의 git 항목 전체.
#       org:<조직> 은 gh 로그인 계정으로 볼 수 있는 그 조직의 레포 전체(보관된 레포 제외).
# storage/raw/repos/ 는 이 스크립트 말고는 그 안에서 checkout·수정·커밋하지 않는다.
# macOS 기본 bash 3.2에서도 돌도록 mapfile·연관 배열을 쓰지 않는다.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCES="$ROOT/.claude/skills/repo-sync/sources.txt"
DEST="$ROOT/storage/raw/repos"
mkdir -p "$DEST"

# 인증은 gh 로그인 계정을 쓴다. 여러 계정이면 GH_USER=<계정> 으로 고른다 (활성 계정은 바꾸지 않음)
export GIT_TERMINAL_PROMPT=0
if [ -n "${GH_USER:-}" ]; then
  HELPER="!f(){ echo username=$GH_USER; echo \"password=\$(gh auth token -u $GH_USER)\"; }; f"
  GH_TOKEN="$(gh auth token -u "$GH_USER")"; export GH_TOKEN
else
  HELPER='!gh auth git-credential'
fi
git() { command git -c credential.helper= -c "credential.helper=$HELPER" "$@"; }

# 대상 목록 펼치기: owner/repo 그대로, org:<조직> 은 레포 전체로
ITEMS=()
if [ $# -gt 0 ]; then
  ITEMS=("$@")
elif [ -f "$SOURCES" ]; then
  while IFS= read -r line; do ITEMS+=("$line"); done \
    < <(grep -E '^[[:space:]]*git[[:space:]]+' "$SOURCES" | tr -d '\r' | awk '{print $2}')
fi
[ ${#ITEMS[@]} -eq 0 ] && { echo "!! 대상이 없음 — sources.txt 에 'git owner/repo' 또는 'git org:<조직>' 을 추가하세요"; exit 1; }

REPOS=()
for it in "${ITEMS[@]}"; do
  case "$it" in
    org:*)
      org="${it#org:}"
      while IFS= read -r r; do REPOS+=("$r"); done \
        < <(gh repo list "$org" --limit 500 --no-archived --json nameWithOwner -q '.[].nameWithOwner' | sort)
      ;;
    */*) REPOS+=("$it") ;;
    *) echo "!! $it: owner/repo 또는 org:<조직> 형식이 아님 — 건너뜀" ;;
  esac
done

WIKI_REMOTE="$(command git -C "$ROOT" remote get-url origin 2>/dev/null || true)"
for full in ${REPOS[@]+"${REPOS[@]}"}; do
  r="${full#*/}"; d="$DEST/$r"
  # 이 위키 저장소 자신은 받지 않는다
  case "$WIKI_REMOTE" in *"$full"|*"$full.git") continue ;; esac
  if [ ! -d "$d/.git" ]; then
    echo "== clone $full"
    git clone -q "https://github.com/$full.git" "$d" || { echo "!! clone 실패: $full (gh auth status 로 권한 확인)"; continue; }
  else
    # 안전장치: $d 가 독립 git 저장소가 아니면 상위의 위키 저장소를 건드리지 않도록 건너뛴다
    if [ "$(command git -C "$d" rev-parse --git-dir 2>/dev/null)" != ".git" ]; then
      echo "!! $r: $d 가 독립 git 저장소가 아님 — 건너뜀"; continue
    fi
    echo "== fetch $full"
    git -C "$d" fetch -q --prune origin || { echo "!! fetch 실패: $full"; continue; }
    br="$(command git -C "$d" branch --show-current)"
    command git -C "$d" merge -q --ff-only "origin/$br" 2>/dev/null || echo "!! fast-forward 불가: $r ($br) — 로컬 변경 확인"
  fi
  echo "   $(command git -C "$d" branch --show-current) $(command git -C "$d" log -1 --format='%h %cs %s' | cut -c1-80)"
done
