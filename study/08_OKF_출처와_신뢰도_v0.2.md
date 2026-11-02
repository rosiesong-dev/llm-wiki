# 8. OKF v0.2: 출처 · 신뢰도 · 유효기간

[← 7. 구조와 문서 형식](../07_OKF_구조와_문서_형식/README.md) · [목차](../README.md) · [다음: 9. 사용 방법 →](../09_OKF_사용_방법/README.md)

---

## 8.1 왜 추가됐나

LLM이 문서를 대량으로 만들면 다음 질문에 답할 수 있어야 한다.

| 질문 | v0.2 필드 |
|---|---|
| 이 내용은 **어디서 왔나?** | `sources` (출처) |
| **누가 만들었나?** AI인가 사람인가? | `generated` (생성 기록) |
| **누가 확인했나?** | `verified` (검증 기록) → 신뢰 등급 |
| 지금도 **유효한가?** | `status`, `stale_after` (수명) |
| 이 숫자는 **승인된 방법으로 계산했나?** | `Attested Computation` (검증된 계산) |

> 모두 **선택 필드**다. 쓰지 않아도 OKF 문서로 인정된다.

---

## 8.2 전체 예시

```yaml
---
type: BigQuery Table
title: GA4 Events
sources:                                   # ① 출처
  - id: ga4-schema
    resource: https://developers.google.com/analytics/bigquery/export-schema
    title: GA4 BigQuery Export schema
usage_window: { from: 2026-06-01T00:00:00Z, to: 2026-06-30T00:00:00Z }
generated: { by: reference_agent/gemini-2.5-pro, at: 2026-06-20T22:53:05Z }   # ② 생성
verified:                                  # ③ 검증
  - { by: human:ahormati, at: 2026-06-25T09:00:00Z }
  - { by: process:finance-nightly, at: 2026-06-26T02:00:00Z }
status: stable                             # ④ 상태: draft | stable | deprecated
stale_after: 2026-09-23T00:00:00Z          # ⑤ 이 시각부터 오래된 정보
---

The `events_` table is sharded daily as `events_YYYYMMDD`.[^ga4-schema]

[^ga4-schema]: GA4 BigQuery Export schema
```
*(스펙 예시를 바탕으로 핵심 줄만 모아 재구성함)*

---

## 8.3 ① 출처: `sources`

| 하위 필드 | 구분 | 의미 |
|---|:---:|---|
| `resource` | **필수** | 출처 위치 (URL 또는 경로) |
| `id` | 선택 | 본문 각주와 연결하는 이름 |
| `title` | 선택 | 출처 이름 |
| `author` | 선택 | 작성자 |
| `usage_count` | 선택 | 사용 횟수 (얼마나 쓰이는 자료인지 = 신빙성 신호) |
| `last_modified` | 선택 | 출처의 마지막 수정 시각 |

- 형제 필드인 `usage_window`(`from`, `to`)에는 사용 횟수를 센 **기간**을 적는다.
- **문장 단위 출처 표시**: 본문 각주 `[^ga4-schema]`의 이름을 `sources`의 `id`와 맞춘다. 읽는 쪽은 각주 내용이 아니라 **이름으로 연결**한다.

---

## 8.4 ② 생성 · ③ 검증: `generated`, `verified`

| 필드 | 형식 | 의미 |
|---|---|---|
| `generated` | `{ by, at }` (`by` 필수) | 이 문서를 **누가, 언제 만들었나** |
| `verified` | `{ by, at }`의 **목록** | **누가, 언제 확인했나** (여러 번 가능). 하나면 목록 없이 써도 됨 |

### 작성자(actor) 표기 규칙

| 대상 | 형식 | 예 |
|---|---|---|
| AI 에이전트 | `<제작도구>/<버전>` | `reference_agent/gemini-2.5-pro` |
| 사람 | `human:<아이디>` | `human:ahormati` |
| 자동 프로세스 | `process:<아이디>` | `process:finance-nightly` |

### 신뢰 등급 (자동 판단)

| `verified` 상태 | 신뢰 등급 | 의미 |
|---|---|---|
| 없음 | **unverified** (미검증) | 아무도 확인 안 함 |
| `human:`이 아닌 것만 있음 | **machine-confirmed** (기계 확인) | 자동 검사만 통과 |
| **`human:`이 하나라도 있음** | **human-reviewed** (사람 검토 완료) | 사람이 확인함 |

> 💡 핵심: **`human:` 접두사 하나로** "AI가 쓴 문서"와 "사람이 확인한 문서"를 구분한다.
> 읽는 쪽(에이전트)은 등급에 따라 다르게 다룰 수 있다. (예: 미검증 문서는 "참고용"이라고 표시)

---

## 8.5 ④ ⑤ 수명: `status`, `stale_after`

| 필드 | 값 | 의미 |
|---|---|---|
| `status` | `draft` | 작성 중 |
| | `stable` | 확정 (**생략하면 이 값**) |
| | `deprecated` | 폐기 예정 또는 폐기됨 |
| `stale_after` | 날짜·시각 (ISO 8601) | **이 시각부터는 오래된 정보**로 간주 |

> 시각은 모두 **ISO 8601 + 시간대 표기** 형식이다. (예: `2026-09-23T00:00:00Z`)

---

## 8.6 ⑥ 검증된 계산: `Attested Computation`

**목적**: 숫자(예: 매출, 이탈률)를 **에이전트가 즉석에서 아무렇게나 계산한 게 아니라, 승인된 방법으로 계산했는지** 확인할 수 있게 한다.

| 구분 | 출처 (`sources`) | 검증된 계산 (Attested Computation) |
|---|---|---|
| 답하는 질문 | 이 **주장**은 어디서 왔나? | 이 **숫자**는 승인된 방법으로 나왔나? |

| 필드 | 의미 |
|---|---|
| `type: Attested Computation` | 문서 종류 (별도 Concept으로 작성) |
| `runtime` (**필수**) | 계산 실행 환경 |
| `parameters` | 입력값 |
| `computation` | 계산 정의 (쿼리, 코드 위치) |
| `executor` (`resource`, `receipt`) | 실행한 곳, 실행 영수증 |
| `attester` (`resource`) | 계산을 보증하는 곳 |

- OKF는 계산을 **기록하고 확인 수단만 제공**한다. **직접 실행하지는 않는다.**
- 계산 문서 하나하나가 자기만의 신뢰도와 유효기간을 가진다. 그 값을 쓰는 문서에서 링크로 연결한다.

---

## 8.7 v0.1 → v0.2 변경점

| 구분 | 변경 내용 |
|---|---|
| **호환 깨짐** | `timestamp` → **`generated: { by, at }`**로 대체 (읽는 쪽은 `timestamp`도 읽을 수 있음) |
| **호환 깨짐** | 본문 `# Citations` 목록 → Frontmatter **`sources`**로 대체 (옛 형식도 읽을 수 있음) |
| 추가 | `sources`(+ `author`, `usage_count`, `last_modified`, `usage_window`), `generated`, `verified`, `status`, `stale_after` |
| 추가 | 새 문서 종류 `Attested Computation`과 관례 제목 `# Computation` |
| 추가 | 작성자 표기 규칙 (`human:`, `process:` 등) |
| 그대로 | 번들 구조, 예약 파일, 링크 규칙, index·log 형식, 느슨한 적합성 규칙 |

---

## 8.8 정리

| 알고 싶은 것 | 필드 |
|---|---|
| 어디서 왔나 | `sources` (+ 본문 각주) |
| 누가 만들었나 | `generated` |
| 누가 확인했나 → 신뢰 등급 | `verified` (`human:` 여부로 판단) |
| 아직 유효한가 | `status`, `stale_after` |
| 숫자를 믿어도 되나 | `Attested Computation` |
