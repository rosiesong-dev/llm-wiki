#!/usr/bin/env bash
# 모듈 개발 레포를 이 위키 저장소와 같은 상위 폴더에 clone 하고,
# 사용자 CLAUDE.md(~/.claude/CLAUDE.md)에 각 레포 위치가 적혀 있는지 점검한다.
# 사용: bash .claude/skills/dev-env-setup/setup.sh [owner/repo ...]   (인자 없으면 repos.txt 전체)
# 환경 변수: CLAUDE_MD (점검할 사용자 CLAUDE.md 경로, 기본 ~/.claude/CLAUDE.md)
#
# 이미 설치된 clone 은 건너뛴다 (fetch·checkout·pull 하지 않는다: 개발 중인 작업을 건드리지 않기 위해).
# CLAUDE.md 는 고치지 않는다. 추가할 내용은 스킬 절차에 따라 LLM이 사용자 확인 후 쓴다.
# macOS 기본 bash 3.2에서도 돌도록 mapfile·연관 배열을 쓰지 않는다.
set -uo pipefail

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
WIKI_ROOT="$(command git -C "$SKILL_DIR" rev-parse --show-toplevel)"
WIKI_NAME="$(basename "$WIKI_ROOT")"
PARENT="$(dirname "$WIKI_ROOT")"
CLAUDE_MD="${CLAUDE_MD:-$HOME/.claude/CLAUDE.md}"

export GIT_TERMINAL_PROMPT=0
git() { command git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$@"; }

if [ $# -gt 0 ]; then
  REPOS=("$@")
else
  REPOS=()
  while IFS= read -r line; do REPOS+=("$line"); done \
    < <(grep -vE '^[[:space:]]*(#|$)' "$SKILL_DIR/repos.txt" | tr -d '\r' | sed 's/[[:space:]]*$//')
fi

echo "위키 저장소: $WIKI_ROOT"
echo "clone 위치(상위 폴더): $PARENT"
echo "점검할 CLAUDE.md: $CLAUDE_MD"
[ ${#REPOS[@]} -eq 0 ] && echo "!! repos.txt 에 레포가 없음 — 위키 등록만 점검"
echo

check() {  # $1 = 레포 이름, $2 = 기대 경로
  local name="$1" path="$2"
  # 등록됨 = 레포 이름(`name`)과 기대 경로가 같은 줄에 있음
  if [ -f "$CLAUDE_MD" ] && grep -F "\`$name\`" "$CLAUDE_MD" | grep -qF "$path"; then
    echo "등록됨    $name  $path"
  elif [ -f "$CLAUDE_MD" ] && grep -qE "^## $name( |$)" "$CLAUDE_MD"; then
    echo "경로다름  $name  기대=$path  (CLAUDE.md 의 '## $name' 절 확인 필요)"
  else
    echo "미등록    $name  $path"
  fi
}

RESULTS=()   # "이름|상태" 목록 (bash 3.2 호환)
for full in ${REPOS[@]+"${REPOS[@]}"}; do
  case "$full" in */*) ;; *) echo "!! $full: owner/repo 형식이 아님 — 건너뜀"; RESULTS+=("$full|형식 오류"); continue ;; esac
  r="${full#*/}"; d="$PARENT/$r"
  if [ -d "$d/.git" ]; then
    url="$(command git -C "$d" remote get-url origin 2>/dev/null || true)"
    case "$url" in
      *"github.com/$full"|*"github.com/$full.git"|*"github.com:$full"|*"github.com:$full.git") ;;
      *) echo "!! $r: $d 의 origin 이 $full 가 아님 ($url) — 건너뜀"; RESULTS+=("$r|origin 불일치"); continue ;;
    esac
    br="$(command git -C "$d" branch --show-current)"
    dirty="$(command git -C "$d" status --porcelain | wc -l | tr -d ' ')"
    echo "== 설치됨  $r  (브랜치 ${br:-detached}, 미커밋 ${dirty}건) — clone 건너뜀"
    RESULTS+=("$r|설치됨")
  elif [ -e "$d" ]; then
    echo "!! $r: $d 가 이미 있으나 git 저장소가 아님 — 건너뜀"
    RESULTS+=("$r|폴더 충돌")
  else
    echo "== clone $full → $d"
    if git clone -q "https://github.com/$full.git" "$d"; then
      RESULTS+=("$r|새로 clone")
    else
      echo "!! clone 실패: $full (gh auth status 로 권한 확인)"
      RESULTS+=("$r|clone 실패")
    fi
  fi
done

echo
echo "## CLAUDE.md 등록 점검"
[ -f "$CLAUDE_MD" ] || echo "!! $CLAUDE_MD 없음 — 모든 레포가 미등록"
check "$WIKI_NAME" "$WIKI_ROOT"
for item in ${RESULTS[@]+"${RESULTS[@]}"}; do
  r="${item%%|*}"; st="${item#*|}"
  case "$st" in 설치됨|"새로 clone") check "$r" "$PARENT/$r" ;; *) echo "건너뜀    $r  ($st)" ;; esac
done
