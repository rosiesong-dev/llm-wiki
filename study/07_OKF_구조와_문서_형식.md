# 7. OKF 구조와 문서 형식

[← 6. OKF 배경](../06_OKF_배경/README.md) · [목차](../README.md) · [다음: 8. 출처와 신뢰도 →](../08_OKF_출처와_신뢰도_v0.2/README.md)

---

## 7.1 핵심 용어

| 용어 | 정의 | 비유 |
|---|---|---|
| **Bundle (번들)** | 지식 문서를 계층 구조로 모은 **폴더 하나**. **배포 단위** | 책 한 권 |
| **Concept (개념)** | 번들 안의 Markdown 문서 **1개 = 지식 1개** | 책의 한 장 |
| **Concept ID** | 번들 안의 **파일 경로에서 `.md`를 뺀 것** (예: `tables/orders`) | 페이지 번호 |

- Concept의 예: 테이블, 데이터셋, 지표, 플레이북, 런북, API 등
- 번들은 아무 파일 시스템에 둘 수 있고, Git 저장소에 올리거나 **tar로 묶어서** 주고받는다.

---

## 7.2 폴더 구조 예시

```
sales/                          ← Bundle
├── index.md                    ← 예약 파일: 목차
├── log.md                      ← 예약 파일: 변경 이력
├── datasets/
│   ├── index.md
│   └── orders_db.md            ← Concept ID: datasets/orders_db
├── tables/
│   ├── index.md
│   ├── orders.md               ← Concept ID: tables/orders
│   └── customers.md            ← Concept ID: tables/customers
└── metrics/
    ├── index.md
    └── weekly_active_users.md  ← Concept ID: metrics/weekly_active_users
```

---

## 7.3 Concept 문서 형식

문서 하나 = **YAML Frontmatter** (`---` 사이, 구조화된 정보) + **Markdown 본문** (자유 내용)

```markdown
---
type: BigQuery Table
title: Orders
description: One row per completed customer order.
resource: https://console.cloud.google.com/bigquery?p=acme&d=sales&t=orders
tags: [sales, revenue]
---

# Schema

| Column        | Type   | Description                               |
|---------------|--------|-------------------------------------------|
| `order_id`    | STRING | Globally unique order identifier.         |
| `customer_id` | STRING | FK to [customers](/tables/customers.md).  |

# Joins

Joined with [customers](/tables/customers.md) on `customer_id`.
```

### 기본 Frontmatter 필드

| 필드 | 구분 | 의미 | 예 |
|---|:---:|---|---|
| **`type`** | **필수** | 문서 종류. 자유 문자열, 따로 등록할 필요 없음 | `BigQuery Table`, `Metric`, `Runbook` |
| `title` | 권장 | 표시 이름. 없으면 파일명으로 대신함 | `Orders` |
| `description` | 권장 | 한 문장 요약 | `One row per completed customer order.` |
| `resource` | 권장 | 실제 자원의 URI. 추상 개념이면 생략 | BigQuery 콘솔 URL |
| `tags` | 권장 | 짧은 태그 목록 | `[sales, revenue]` |
| *(그 외)* | 자유 | 필요한 필드를 **마음대로 추가** 가능 | `owner: data-team` |

> 출처, 신뢰도, 유효기간 필드(v0.2)는 → [8단계](../08_OKF_출처와_신뢰도_v0.2/README.md)

### 본문 규칙
- **자유 형식 Markdown**이다. 스펙은 섹션 구성을 강제하지 않는다.
- 해당될 때 쓰는 **관례 제목**은 다음과 같다.

| 관례 제목 | 용도 |
|---|---|
| `# Schema` | 테이블·데이터 구조 |
| `# Examples` | 사용 예시 (쿼리 등) |
| `# Computation` | 계산 방법 (v0.2, 8단계) |

---

## 7.4 링크 규칙

| 규칙 | 내용 |
|---|---|
| 연결 방법 | **일반 Markdown 링크** `[이름](경로)` |
| 권장 경로 | **번들 기준 경로**: `/`로 시작 (예: `/tables/customers.md`) |
| 허용 경로 | 상대 경로 (예: `./other.md`) |
| 관계 종류 | 링크 자체에는 종류가 없다. **"무슨 관계인지는 주변 문장으로"** 설명한다 (예: "`customer_id`로 조인한다") |
| 결과 | 폴더 구조보다 풍부한 **지식 그래프**가 된다 |
| 참고 자료 폴더 | `references/` 폴더 이름은 관례일 뿐 필수가 아니다 |

---

## 7.5 예약 파일: `index.md`, `log.md`

| 파일 | 역할 | Frontmatter | 필수 여부 |
|---|---|---|---|
| **`index.md`** | 폴더 목차 → 에이전트가 **한 단계씩 탐색** (점진적 공개) | 없음. 단, **번들 최상위**만 `okf_version` 표기 가능 | 선택 |
| **`log.md`** | 날짜별 변경 이력 | 없음 | 선택 |

> 예약 파일 이름은 **Concept 문서 이름으로 쓸 수 없다.** 그 외의 `.md` 파일은 모두 Concept이다.

### `index.md` 형식

```markdown
# Section Heading

* [Item Title](item-file.md) - brief summary of the item
* [Subfolder](subfolder/) - brief summary of the subfolder
```

- 제목(섹션) 아래에 **불릿 링크 + 짧은 설명**을 단다.
- 하위 폴더는 **끝에 `/`**를 붙여 링크한다.

### `log.md` 형식

```markdown
# Directory Update Log

## 2026-07-03
* **Update**: Revised the pricing playbook thresholds.

## 2026-06-28
* **Deprecation**: Retired the legacy churn metric.
```

- **최신순**으로 적고, 날짜 제목은 `YYYY-MM-DD` 형식이다.
- 각 항목은 굵은 라벨로 시작한다. (`Update`, `Creation`, `Deprecation` 등)

| 비교 | LLM-Wiki의 log.md | OKF의 log.md |
|---|---|---|
| 순서 | 시간순 (덧붙이기) | **최신순** |
| 머리말 | `## [날짜] 동작 \| 제목` | `## 날짜` 아래 `* **라벨**: 내용` |

---

## 7.6 정리

| 요소 | 규칙 |
|---|---|
| 번들 | 폴더 하나 = 배포 단위 |
| Concept | `.md` 1개 = 지식 1개, **경로 = ID** |
| Frontmatter | **`type`만 필수**, 나머지는 권장 또는 자유 |
| 본문 | 자유 Markdown (`# Schema`, `# Examples` 등 관례) |
| 링크 | 일반 Markdown 링크, `/`로 시작하는 경로 권장 |
| 예약 파일 | `index.md`(목차), `log.md`(이력). 둘 다 선택 |
