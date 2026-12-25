# 샷 스펙 Blood 도구 설계 — `hwaro_tools.shot_spec` (2026-12-25)

- 상태: 구현·검증 완료(2026-12-25). 검증 수치는 §8 실제 실행 출력 기준.
- 범위: additive only — 신규 `shot_spec.blood`, fixture JSON 1개, `package.blood` 모듈 등록(`batches` 1개 + 주석), 이 설계 문서. 기존 `.blood`/`.mjs`/`.sh`/`.rs`/`.py`/씬 파일 무수정.
- 패턴 정본: `stage3/tools/blood/style.blood` (namespace, `std.json.Cursor` 헬퍼, `Val`/`SJ` 열거, verify/convert 2모드, 종료코드 0 ok/1 refused/2 usage, 승인 leaf 개념).
- 규칙 정본: `docs/design/blood-full-rewrite-decision-2026-12-24.md` §2 (additive only, 파일 단위 `blood check`/`blood test` 통과, 같은 접근 2회 실패 시 중단·보고).
- 역량 근거: `docs/research/blood-workflow-capability-2026-12-25.md` (JSON 파싱·md5 확인됨).
- 버전 고정: Blood v0.0.22 — `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`.
- 스펙 형식 선례: `stage3/styles/rena_clay_v1.json` (스키마 문자열·id·승인 개념을 따르되, 샷 단위 도구이므로 리프별 `{value, source, approval}` 대신 샷 객체의 필수 필드 + `approval`을 쓴다).

## 0. 목적

Kling 교훈 "한 샷 한 동작·한 카메라"를 Blood 도구로 코드화한다. 샷 스펙 JSON에서 샷마다 **action 정확히 1개(단일 문자열)**, **camera 정확히 1개(단일 문자열)**만 허용하고, 검증(verify)과 **승인된 샷만** 결정론적 씬 입력(JSON, 고정 키 순서)으로 변환(convert)하는 기능을 제공한다.

## 1. 스키마 `hwaro.shot/1`

### 1.1 최상위

| 필드 | 타입 | 규칙 |
|---|---|---|
| `schema` | string | 필수. 정확히 `hwaro.shot/1` |
| `id` | string | 필수, 비어있지 않음. 반려 토큰(`color1`) 금지 |
| `shots` | array | 필수, 비어있지 않은 JSON 배열. 원소는 샷 객체 |

알 수 없는 필드는 무시한다(관대한 입력, 엄격한 필수 필드).

### 1.2 샷 객체 (`shots[i]`)

| 필드 | 타입 | 규칙 |
|---|---|---|
| `id` | string | 필수, 비어있지 않음, `shots` 안에서 유일 |
| `duration_frames` | integer | 필수, 양의 정수(`>= 1`). 소수·지수 표기(`12.5`, `1e2`)·문자열·0·음수 거부 |
| `action` | string | 필수, 비어있지 않은 **문자열 정확히 1개**. JSON 배열(원소 1개짜리 `["walk"]` 포함)은 거부 |
| `camera` | string | 필수, 비어있지 않은 **문자열 정확히 1개**. JSON 배열(원소 1개 포함)은 거부 |
| `start_pose` | string | 필수, 비어있지 않은 문자열 (포즈 id) |
| `end_pose` | string | 필수, 비어있지 않은 문자열 (포즈 id) |
| `difficulty` | string | 필수, `easy` \| `hard` |
| `approval` | string | 필수, `approved` \| `unapproved` |
| `lock_ref` | object | 필수. 아래 1.3 |

### 1.3 `lock_ref` — 스타일/에셋 잠금 참조

| 필드 | 타입 | 규칙 |
|---|---|---|
| `style_spec` | string \| null | 선택. 비어있지 않은 문자열이면 유효한 잠금 |
| `glb_path` | string \| null | 선택. `glb_md5`와 쌍으로만 유효 |
| `glb_md5` | string \| null | 선택. 32자 소문자 hex. `glb_path`와 쌍으로만 유효 |

- 유효 조건: `style_spec`이 비어있지 않음 **또는** `glb_path`와 `glb_md5`가 모두 있음 (하나 이상).
- `glb_path`만 있고 `glb_md5` 없음 → 거부. `glb_md5`만 있고 `glb_path` 없음 → 거부.
- `glb_path`+`glb_md5`가 있으면 verify 시 `root` 기준 실제 파일을 읽어 md5를 대조한다. 읽을 수 없거나 불일치면 issue.
- `style_spec`은 비어있지 않음(문법)만 검사한다. 스타일 스펙 파일과의 교차 대조는 이번 범위 밖(가정).

### 1.4 반려 토큰 거부

`color1` 토큰과 반려된 pilot cut1 산출물의 md5(`81d3f2aa50d38221cb43da3edd73f5ab` PNG, `a8789e9c4c693700a2cd78dfad83e60d` GLB — `style.blood`와 동일 상수)가 아래 문자열 필드에 나타나면 issue로 거부한다:

`spec.id`, `shots[i].id`, `shots[i].action`, `shots[i].camera`, `shots[i].start_pose`, `shots[i].end_pose`, `shots[i].lock_ref.style_spec`, `shots[i].lock_ref.glb_path`, `shots[i].lock_ref.glb_md5`.

## 2. 검증(verify) 거부 규칙과 issue 문구

| 조건 | issue 문구(형식) |
|---|---|
| 루트가 JSON 객체 아님 | `spec root must be a JSON object` |
| schema 누락 / 불일치 | `missing field: schema` / `schema must be hwaro.shot/1 (got <v>)` |
| id 누락 / 반려 토큰 | `missing field: id` / `rejected round reference in spec.id: <v>` |
| shots 누락 / 배열 아님 / 빈 배열 | `missing field: shots` / `shots must be an array` / `shots must be a non-empty array` |
| 샷 원소가 객체 아님 | `shots[i]: must be a JSON object` |
| id 누락 / 빈 문자열 | `shots[i].id: missing field` / `shots[i].id: must be a non-empty string` |
| id 중복 | `shots[i]: duplicate shot id: <id>` |
| duration_frames 누락 | `shots[i].duration_frames: missing field` |
| duration_frames 비양수·비정수 | `shots[i].duration_frames: must be a positive integer (got <raw>)` |
| action/camera 누락 | `shots[i].action: missing field` (camera 동일) |
| action/camera가 배열 | `shots[i].action: must be exactly one string, not an array` (camera 동일) |
| action/camera가 비문자열·빈 문자열 | `shots[i].action: must be a non-empty string` (camera 동일) |
| start_pose/end_pose 누락·빈 문자열 | `shots[i].start_pose: missing field` / `shots[i].start_pose: must be a non-empty string` |
| difficulty 값 오류 | `shots[i].difficulty: must be easy|hard (got <v>)` |
| approval 값 오류 | `shots[i].approval: must be approved|unapproved (got <v>)` |
| lock_ref 누락 / 비객체 | `shots[i].lock_ref: missing field` / `shots[i].lock_ref: must be an object` |
| lock_ref 잠금 없음 | `shots[i].lock_ref: requires style_spec or glb_path+glb_md5` |
| glb 쌍 불완전 | `shots[i].lock_ref.glb_md5 required with glb_path` / `shots[i].lock_ref.glb_path required with glb_md5` |
| glb_md5 형식 오류 | `shots[i].lock_ref.glb_md5 must be 32 lowercase hex chars: <v>` |
| glb 파일 md5 불일치(CLI) | `shots[i].lock_ref glb md5 mismatch: declared=<d> actual=<a>` |
| glb 파일 읽기 실패(CLI) | `shots[i].lock_ref glb unreadable: <glb_path>` |
| 반려 토큰 참조 | `rejected round reference in <field>: <v>` |

- verify는 **approval=unapproved 샷을 구조 검사 대상으로만 보고 거부 사유로 삼지 않는다**(`style.blood`처럼 미승인 항목은 카운트만 하고 OK). 미승인 샷의 변환 입력 사용은 convert에서 거부한다(§3).
- verify 요약 줄: `SHOT_SPEC id=<id> schema=<schema> shots=<유효 샷 수> declared=<배열 원소 수> approved=<n> unapproved=<n> glb_locks=<n> glb_md5_ok=<n> issues=<n>`
- 통과: `SHOT_SPEC OK id=<id> issues=0` (exit 0). 실패: `ISSUE <msg>` 각 1줄 + `SHOT_SPEC FAIL id=<id> issues=<n>` (exit 1).

## 3. 변환(convert) 규칙

- `spec.issues.len() > 0` → `invalid spec: <첫 issue>` 로 거부(exit 1).
- 파싱된 샷이 0개 → `no shots to convert` 로 거부.
- **`approval == "unapproved"` 샷이 하나라도 있으면 변환 전체를 거부**한다: `refusing unapproved shot as confirmed input: <shot id>`. 부분 출력·제외 목록을 만들지 않는다("approval=unapproved인 샷을 convert 입력으로 사용" 금지).
- 승인 샷만 입력 `shots` 순서 그대로 출력한다(정렬 없음 — 입력 순서가 결정론적 순서).
- 출력 스키마: `hwaro.shot.inputs/1`. 고정 키 순서:

```
schema, spec_id, shot_count, shots[
  { id, duration_frames, action, camera, start_pose, end_pose, difficulty, lock_ref{ style_spec, glb_path, glb_md5 } }
]
```

- `lock_ref`의 세 키는 항상 출력하고 없는 값은 `null`로 정규화한다.
- `approval`은 출력하지 않는다(변환된 샷은 전부 approved).
- JSON은 2칸 들여쓰기, `style.blood`의 `SJ`/`sj_write_pretty`/`squote`를 그대로 복제해 결정론적 바이트를 만든다. 끝에 개행 1개.

## 4. CLI

```
cd stage3/tools/blood && blood run hwaro_tools.shot_spec.main -- <root> <spec> <mode> [out]
  root  hwaro/ 저장소 루트 (stage3/tools/blood에서 ../../..)
  spec  root 기준 상대 경로(기본 stage3/tools/blood/fixtures/shot_spec/rena_clay_shots_v1.json) 또는 절대 경로
  mode  verify(기본) | convert
  out   convert 전용: 출력 경로(root 기준 상대 또는 절대). 생략 시 JSON을 stdout으로
```

| 종료코드 | 의미 | 출력 |
|---|---|---|
| 0 | 통과 | `SHOT_SPEC OK ...` / 변환 JSON 또는 `SHOT_CONVERT OK id=<id> bytes=<n> out=<path> md5=<md5>` |
| 1 | 거부 | `SHOT_SPEC FAIL ...` / `SHOT_CONVERT FAIL id=<id> issues=<n> reason=<msg>` |
| 2 | 사용법 오류(알 수 없는 mode) | `usage: ...` + `SHOT_USAGE FAIL unknown mode <mode>` |

## 5. 파일

| 파일 | 내용 |
|---|---|
| `stage3/tools/blood/shot_spec.blood` | namespace `hwaro_tools.shot_spec`. JSON cursor 로더·검증·변환·CLI `main`·테스트 |
| `stage3/tools/blood/package.blood` | 모듈 등록: `batches: [Batch { name: "tools", marks: [], include: ["*"] }]` + 등록 주석(아래) |
| `stage3/tools/blood/fixtures/shot_spec/rena_clay_shots_v1.json` | 샘플 스펙 fixture 1개(승인 샷 3개: style_spec 잠금 / style+glb 잠금 / glb 잠금) |
| `docs/design/shot-spec-blood-design-2026-12-25.md` | 이 문서 |

- **package.blood 등록**: Blood v0.0.22의 `Package`에는 모듈 목록 필드가 없다(`modules: [...]` 시도 → `Package has no field 'modules'` 확인). 모듈 이름은 `<파일>.blood` → `hwaro_tools.<namespace>` 자동 발견이다.
- 다만 파일 이름 `shot_spec.blood`는 Blood의 `*_spec.blood` 테스트 파일 규칙에 걸려 기본 배치에서 빌드가 제외됐고, `blood run hwaro_tools.shot_spec.main`·`blood build hwaro_tools.shot_spec.main`이 `error: expected exactly one build entry: hwaro_tools.shot_spec.main`로 거부됐다(대조 실험: 같은 파일을 `shot_specx.blood`로 잠시 rename하면 `ok: built hwaro_tools.shot_spec.main -> shot_spec`로 성공, 확인 후 원복).
- 그래서 `package.blood`에 `batches: [Batch { name: "tools", marks: [], include: ["*"] }]`를 추가해 `shot_spec.blood`를 패키지 빌드 배치에 등록했다. 파일 이름은 지시대로 `shot_spec.blood` 유지. 패키지 전체 `blood test .`가 picked 182(기존 169 + 신규 13) passed 182 failed 0으로 기존 테스트에 영향이 없음을 확인했다.

## 6. 테스트 목록 (`blood test hwaro_tools.shot_spec`)

1. `push_num prints compact json numbers`
2. `fixture shot spec validates: verify ok with glb locks verified`
3. `missing required fields and invalid duration or enums are refused`
4. `action or camera arrays (plural entries) are refused`
5. `unapproved shot passes verify but is refused as conversion input`
6. `lock_ref missing, incomplete or bad md5 is refused`
7. `glb lock md5 is checked against the actual file on verify`
8. `rejected round (color1) reference is refused`
9. `duplicate shot id is refused`
10. `convert output is deterministic and keeps fixed key order`
11. `cli refuses multi-action, missing-field and unapproved specs with exit 1`
12. `unknown mode returns exit 2 with usage`
13. `symbol entry main: blood run hwaro_tools.shot_spec.main verify and convert twice`

## 7. 가정 (설계 선택)

- `start_pose`/`end_pose`는 포즈 id 문자열로 본다(객체·배열은 거부).
- `lock_ref`는 `{style_spec?, glb_path?, glb_md5?}` 객체로 본다. "style spec id 또는 GLB 경로+md5 중 하나 이상"을 이 형태로 구체화했다.
- `style_spec` 잠금은 비어있지 않음만 검사한다(스타일 스펙 파일 교차 대조 없음). `glb_path`는 실제 파일 md5까지 대조한다.
- verify는 unapproved 샷을 카운트만 하고 OK, convert가 거부한다(style.blood의 "미승인은 verify 통과, 확정 입력 사용 시 변환 거부"와 동일한 역할 분담).
- action/camera는 "문자열 정확히 1개" 규칙이므로 길이 1 배열도 거부한다.
- 알 수 없는 필드는 무시한다. `shots`는 비어있으면 거부한다.
- convert 출력의 `lock_ref`는 없는 키를 `null`로 정규화해 고정 키 순서를 유지한다.

## 8. 검증 (실제 실행 출력)

## 8. 검증 (실제 실행 출력, 2026-12-25)

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`
- `cd stage3/tools/blood && blood check hwaro_tools.shot_spec` → `ok: check`
- `blood check .` → `ok: check`
- `blood test hwaro_tools.shot_spec` → `ok listed=0 picked=13 executed=13 passed=13 failed=0 skipped=0 refused=0`
- `blood test .` → `ok listed=0 picked=182 executed=176 passed=182 failed=0 skipped=0 refused=0 cached=6` (기존 169 + 신규 13)
- 샘플 verify: `blood run hwaro_tools.shot_spec.main -- ../../.. stage3/tools/blood/fixtures/shot_spec/rena_clay_shots_v1.json verify` → exit 0
  - `SHOT_SPEC id=rena_clay_shots_v1 schema=hwaro.shot/1 shots=3 declared=3 approved=3 unapproved=0 glb_locks=2 glb_md5_ok=2 issues=0`
  - `SHOT_SPEC OK id=rena_clay_shots_v1 issues=0`
- 샘플 convert: 같은 인자 + `convert` → exit 0, 1,427 bytes, md5 `f507cef62dba457977193645812f1f07`. 2회 실행 stdout을 파일 2개로 받아 `cmp` rc 0(바이트 동일). out 경로 지정 시 `SHOT_CONVERT OK id=rena_clay_shots_v1 bytes=1427 out=<tmp>/conv_out.json md5=f507cef62dba457977193645812f1f07` exit 0. 출력 키 순서(앞부분):

```
{
  "schema": "hwaro.shot.inputs/1",
  "spec_id": "rena_clay_shots_v1",
  "shot_count": 3,
  "shots": [
    {
      "id": "s01_stand_head_turn",
      "duration_frames": 48,
      "action": "rena turns her head toward the window",
      "camera": "static medium close-up",
      "start_pose": "pose_stand_front",
      "end_pose": "pose_stand_window",
      "difficulty": "easy",
      "lock_ref": {
        "style_spec": "rena_clay_v1",
        "glb_path": null,
        "glb_md5": null
      }
    },
    ...
```

- 거부 케이스 실증(CLI, 각각 종료 1):
  - 다중 동작(action 배열 `["walk","turn"]`): verify → `ISSUE shots[0].action: must be exactly one string, not an array` + `SHOT_SPEC FAIL id=neg_multi issues=1` exit 1; convert → `SHOT_CONVERT FAIL id=neg_multi issues=1 reason=invalid spec: shots[0].action: must be exactly one string, not an array` exit 1.
  - 필수 필드 누락(`{"id":"s1","action":"walk"}`만 있는 샷): verify → `ISSUE shots[0].duration_frames: missing field` … `ISSUE shots[0].lock_ref: missing field`(총 7건) + `SHOT_SPEC FAIL id=neg_missing issues=7` exit 1; convert → `SHOT_CONVERT FAIL id=neg_missing issues=7 reason=invalid spec: shots[0].duration_frames: missing field` exit 1.
  - 미승인 샷(`approval: "unapproved"`): verify → `... approved=0 unapproved=1 ...` + `SHOT_SPEC OK id=neg_unapproved issues=0` exit 0(카운트만); convert → `SHOT_CONVERT FAIL id=neg_unapproved issues=0 reason=refusing unapproved shot as confirmed input: s1` exit 1.
  - 알 수 없는 mode: `usage: blood run hwaro_tools.shot_spec.main -- <root> <spec> <verify|convert> [out]` + `SHOT_USAGE FAIL unknown mode bogus` exit 2.
- `git -C hwaro status --porcelain`: 이 작업 변경은 ` M stage3/tools/blood/package.blood`, `?? docs/design/shot-spec-blood-design-2026-12-25.md`, `?? stage3/tools/blood/fixtures/`, `?? stage3/tools/blood/shot_spec.blood` 4건. 그 밖의 ` M docs/design/pilot-12s-v1-remodel-v1.md`와 `??` 항목들(`rena_master_v1/`, `build_clay_p3_rena_master_v1.py`, `measure_clay_p3_rena_master_v1.mjs`, `pilot-12s-v1-remodel-v1-r1.md`, `teaser_clay_p3_rena_master_v1.js`, `smoke_teaser_clay_p3_rena_master_v1.sh`)은 착수 전부터 있던 다른 세션 변경분으로 손대지 않았다.
- `blood build`/`blood run`이 cwd에 만든 실행 바이너리 `stage3/tools/blood/shot_spec`, `stage3/tools/blood/style`는 이 작업의 부산물이라 삭제했다(git status에 남지 않음).