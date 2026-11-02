# 9. OKF 사용 방법

[← 8. 출처와 신뢰도](../08_OKF_출처와_신뢰도_v0.2/README.md) · [목차](../README.md) · [다음: 10. 정리 →](../10_정리/README.md)

---

## 9.1 누가 만들고 누가 쓰나

```
  만드는 쪽 (Producer)                         쓰는 쪽 (Consumer)
 ┌─────────────────────┐                    ┌──────────────────────┐
 │ 사람 (직접 작성)       │                    │ 정적 파일 서버          │
 │ AI 에이전트            │ ──▶  OKF 번들  ──▶ │ 지식 관리 UI (Obsidian) │
 │ 기존 카탈로그 내보내기   │   (형식 = 계약)     │ LLM (컨텍스트에 로드)    │
 │ DB를 훑는 스크립트      │                    │ 검색 인덱스             │
 └─────────────────────┘                    │ 그래프 뷰어             │
                                             └──────────────────────┘
```

| 구분 | 예 (공식 README에 나온 것) |
|---|---|
| **만드는 쪽** | 사람이 직접 작성, Google ADK, LangChain, Dataplex, Unity Catalog, Collibra |
| **쓰는 쪽** | Obsidian, Notion, MkDocs, Hugo, Jekyll, LLM 에이전트, Google Cloud Knowledge Catalog |

---

## 9.2 쓰는 쪽은 어떻게 쓰나

| 쓰는 곳 | 사용 방법 |
|---|---|
| **LLM·에이전트** | Concept 문서를 **그대로 컨텍스트에 넣는다.** `index.md`를 따라 **한 단계씩 내려가며** 필요한 문서만 읽는다 (점진적 공개) |
| **Obsidian · Notion · MkDocs** | 이미 "Markdown + YAML Frontmatter"를 지원하므로 **별도 UI 없이** 바로 열람하고 렌더링한다 |
| **그래프 뷰어** | 공식 Visualizer가 만든 `viz.html`로 연결 관계를 본다. **서버가 필요 없다** |
| **Git** | PR 리뷰, diff, blame으로 지식 변경을 **코드처럼 관리**한다 |
| **Google Cloud Knowledge Catalog** | OKF 번들을 읽어 들여 에이전트에 제공한다 *(Google 블로그 기준)* |

### 에이전트의 점진적 탐색 예시

```
1. /index.md 읽기            → "tables/, metrics/, datasets/ 가 있구나"
2. /tables/index.md 읽기     → "orders, customers 테이블이 있구나"
3. /tables/orders.md 읽기    → 스키마, 조인 정보 확인
4. 링크 따라 /tables/customers.md 읽기
```
→ 번들 전체를 한 번에 넣지 않고 **필요한 만큼만** 읽는다.

---

## 9.3 공식 도구 (Reference Agent)

| 도구 | 하는 일 |
|---|---|
| **Enrichment Agent** (`enrich`) | ① BigQuery 데이터셋을 훑어 **테이블·뷰마다 OKF 문서 초안**을 만든다 → ② 공식 문서 웹페이지를 읽는 **두 번째 LLM 단계**로 설명, 출처, 스키마, 조인 경로를 보강한다 (Gemini 사용) |
| **Visualizer** (`visualize`) | 번들을 **인터랙티브 그래프 HTML 파일 하나**(`viz.html`)로 만든다. 서버가 없고 데이터가 밖으로 나가지 않는다 |
| **샘플 번들** | GA4 e-commerce (Google Merchandise Store), Stack Overflow, Bitcoin 공개 데이터셋 |

### 실행 방법

**① 설치** (Python 3.13)
```bash
python3.13 -m venv .venv
.venv/bin/pip install -e .[dev]
```

**② 인증 설정**

| 대상 | 설정 |
|---|---|
| BigQuery | `gcloud auth application-default login` → `gcloud config set project <프로젝트ID>` |
| Gemini (AI Studio) | 환경 변수 `GEMINI_API_KEY` |
| Gemini (Vertex AI) | `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` |

**③ 번들 생성 (enrich)**
```bash
.venv/bin/python -m reference_agent enrich \
    --source bq \
    --dataset <project>.<dataset> \
    --web-seed-file <seeds.txt> \
    --out ./bundles/<name>
```

| 옵션 | 의미 |
|---|---|
| `--dataset` | 대상 BigQuery 데이터셋 |
| `--web-seed-file` | 보강할 때 읽을 웹 문서 URL 목록 |
| `--no-web` | 웹 보강 단계 생략 |
| `--concept <type>/<name>` | 특정 문서 하나만 다시 생성 (예: `tables/events_`) |
| `--out` | 번들 저장 위치 |

**④ 시각화 (visualize)**
```bash
.venv/bin/python -m reference_agent visualize --bundle ./bundles/<name>
# → bundles/<name>/viz.html 생성 (브라우저로 열기)
```

---

## 9.4 직접 만들어 보기 (도구 없이)

OKF는 **그냥 파일**이라 도구 없이도 만들 수 있다.

| 순서 | 할 일 |
|:---:|---|
| 1 | 폴더(번들)를 만든다 |
| 2 | 지식 하나당 `.md` 파일 하나를 만들고, 맨 위에 `type`이 있는 Frontmatter를 쓴다 |
| 3 | 본문은 자유롭게 쓰고, 관련 문서는 `/경로.md` 링크로 연결한다 |
| 4 | (선택) 폴더마다 `index.md` 목차를 만든다 |
| 5 | (선택) `log.md`에 변경 이력을 적는다 |
| 6 | (선택) `sources`, `generated`, `verified`로 출처와 신뢰도를 표시한다 |
| 7 | Git에 올리거나 tar로 묶어서 공유한다 |

```markdown
---
type: Runbook
title: 결제 서버 재시작 절차
description: 결제 API 응답 지연 시 서버를 안전하게 재시작하는 방법.
tags: [payment, ops]
generated: { by: human:hong }
status: stable
---

# 절차
1. [결제 대시보드](/dashboards/payment.md)에서 지연 확인
2. ...
```

---

## 9.5 적합성 규칙: "OKF를 지켰다"의 기준

### 번들 (만드는 쪽)

| 조건 | 필수 |
|---|:---:|
| ① 예약 파일이 아닌 모든 `.md`에 **읽을 수 있는 YAML Frontmatter**가 있다 | ✅ |
| ② 모든 Frontmatter에 **비어 있지 않은 `type`**이 있다 | ✅ |
| ③ `index.md`, `log.md`가 있다면 정해진 형식을 따른다 | ✅ |
| 출처·신뢰도 필드를 쓴다면 스펙의 형식을 따른다 | 권장 (SHOULD) |

### 읽는 쪽 (쓰는 쪽)

| 규칙 | 수준 |
|---|:---:|
| 선택 필드가 빠졌다고, **모르는 `type`이나 필드가 있다고, 링크가 깨졌다고, `index.md`가 없다고** 거부하면 안 된다 | **MUST NOT** |
| `verified`가 목록이 아닌 하나짜리면 **1개짜리 목록**으로 다룬다 | MUST |
| 모르는 필드는 다시 저장할 때 **지우지 말고 보존**한다 | SHOULD |
| 신뢰 등급과 유효기간은 **정해진 필드로만** 판단한다 | SHOULD |
| 검증된 계산이 실패하면 **조용히 버리지 말고 드러낸다** | SHOULD |

> 💡 **만들기는 쉽게, 읽기는 너그럽게.** 일부러 느슨하게 만들어서 누구나 참여할 수 있게 했다.

---

## 9.6 버전 정책
- 현재 **v0.2**이며, Google은 "완성된 표준이 아니라 **시작점**"이라고 밝혔다.
- **하위 호환을 지키며 확장**하도록 설계했다. 이슈, PR, 확장 제안을 받고 있다.
- 처음에는 `GoogleCloudPlatform/knowledge-catalog` 저장소의 `okf/` 폴더에 있었다. 지금은 **별도 저장소 `GoogleCloudPlatform/open-knowledge-format`**로 옮겨졌다. 옛 위치는 더 이상 관리하지 않는 스냅샷이다.
