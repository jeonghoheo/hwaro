# motion_ref·prompt_pack Blood 계획 v2 (2026-12-25)

- 상태: 계획 기록 완료(착수 전). 이 문서를 기록한 시점에 코드·픽스처·워크트리는 만들지 않았다.
- 작성일: 2026-12-25
- 패턴 정본 참조: `docs/design/shot-spec-blood-design-2026-12-25.md`, `stage3/tools/blood/style.blood`, `docs/design/blood-full-rewrite-decision-2026-12-24.md` §2(additive only, 같은 접근 2회 실패 시 중단·보고)
- 버전 기준: Blood v0.0.22 — 2026-12-25 관측 `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`

## 0. 목적

- **motion_ref.blood**: 레퍼런스 영상에서 키프레임/contact sheet를 추출(검증·변환)하는 도구를 Blood에 **additive** 추가.
- **prompt_pack.blood**: 샷별 프롬프트 팩(샷마다 프롬프트·레퍼런스 키프레임 경로·메타)을 검증·생성하는 도구를 Blood에 **additive** 추가.
- 기존 `.blood`·`package.blood`·`style.blood`·`shot_spec.blood`·measure 도구·`stage3/src/**` 무수정.
- 파일 이름은 Blood의 `*_spec.blood` 테스트 파일 규칙을 피한다(`motion_ref.blood`·`prompt_pack.blood`). shot_spec 선례에서 `shot_spec.blood`는 `*_spec.blood` 규칙에 걸려 기본 배치에서 제외돼 `package.blood` 수정이 필요했으나, 이번 이름은 그 접미사를 쓰지 않으므로 `package.blood` 수정 없이 기본 배치에서 잡혀야 한다(실패 시 중단·보고, package.blood 수정 금지).

## 1. 착수 조건 (하드 게이트)

- **화로(hwaro)에서 진행 중인 작업이 완료된 뒤에만 착수한다.** 이 문서는 그 전에 메인 체크아웃에 남기는 착수 전 계획 기록이다.
- 기준 HEAD는 **착수 시점 최신 main으로 재확인**한다. 아래 §1.1의 `c199dd3b405254617efd9b8609b4129bd2cabf50`는 2026-12-25 관측 스냅샷일 뿐이며 **하드코딩 금지**.
- 착수 시 메인 체크아웃 상태 재확인: 현재 브랜치가 `main`인지, 추적 파일 수정이 없는지, 미추적 파일(관측 당시 blender 파일 포함)이 어떻게 변했는지 `git rev-parse HEAD`·`git status --short`·`git branch --show-current`로 재측정해 S0 문서에 기록한다.
- 미추적 파일(특히 `stage3/tools/blender/build_clay_p3_rena_master_v3.py`)은 읽기·수정·이동·스테이징 금지.

### 1.1 2026-12-25 관측 스냅샷 (기준선 아님)

- HEAD: `c199dd3b405254617efd9b8609b4129bd2cabf50` (oneline: `c199dd3 feat(clay): 레나 마스터 v1 재조형과 화로 PoC 계획 기록`)
- branch: `main`, remote: `origin`
- `git status --short`: 추적 파일 수정 0건. 미추적 3항목:
  - `?? stage3/assets/teaser/clay_p3/rena_master_v3/`
  - `?? stage3/tools/blender/build_clay_p3_rena_master_v3.py`
  - `?? stage3/tools/measure_clay_p3_rena_master_v3.mjs`
- 참고: 위임 맥락에는 미추적 blender 파일 1개로 적혀 있었으나 실측은 3항목이었다. 실측을 기록하며, 모두 다른 세션의 진행 중 작업으로 보고 착수 시까지 손대지 않는다.
- gitignored 입력 확인(당시): `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/{candidate_c.png,generation_record.md}`는 `stage3/.gitignore`의 `artifacts/` 규칙으로 gitignored 상태이며 메인 체크아웃에 존재.

## 2. S0-pre 게이트 (실측만; 모두 통과해야 S0 진행, 불일치 시 중단)

1. **워크트리 생성**: 메인 최신 main 기준으로 `feat/motion-ref` 브랜치 워크트리를 만든다. 메인 체크아웃과 미추적 파일은 건드리지 않는다.
2. **gitignored 입력 격리 복제 + md5 대조**: `style.blood:1237-1245`가 요구하는 `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/{candidate_c.png,generation_record.md}`는 gitignored라 워크트리에 없다. 실행별 고유 임시 경로에 격리 복제하고 md5를 대조한다(`candidate_c.png` 기대 md5 `06c9db35a9f6a0614fda26c02e19ac76`, `generation_record.md` 안에 같은 md5 기재 포함).
3. `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)` 기대.
4. `cd stage3/tools/blood && blood check .` → `ok: check` 기대.
5. `blood test .` 기준선 **N_start 실측** — picked/passed/failed/skipped/refused 수치를 기록한다(선례 182는 참고일 뿐 하드코딩 금지).
6. `cd stage3 && bash regress.sh` → 마지막 줄 `BASELINE OK (4)` 기대.

- 하나라도 불일치하면 착수 중단·보고한다.

## 3. S0 — 이 문서 최신화

- S0-pre 실측값(착수 시 HEAD·날짜, `blood --version`, `blood check .`, `blood test .` N_start, `bash regress.sh` 마지막 줄, 메인/워크트리 상태·미추적 파일 현황)을 그때 이 문서에 기록한다.
- 계획 문구와 실측 문구를 구분해 표기한다.

## 4. S1 — 스파이크 (측정 전용)

- **격리**: 실행별 고유 임시 경로에 산출한다(같은 경로 재사용 금지). 저장소 추적 경로·기존 산출물 오염 금지.
- 실측해 기록할 항목:
  1. `ffprobe` JSON 파싱: Blood `std.json.Cursor`로 `ffprobe` JSON 출력(프레임/스트림) 파싱 가능 여부와 특성.
  2. `ffmpeg` tile contact sheet: `tile` 필터로 contact sheet PNG 생성 가능 여부, 같은 입력·같은 인자로 2회 실행 시 PNG md5 일치(결정성) 여부.
  3. `std.sys.Command` argv 한도: 긴 argv(긴 필터 문자열 등) 전달 시 한도·실패 지점.

## 5. S2 — 구현

- 신규 `stage3/tools/blood/motion_ref.blood`·`stage3/tools/blood/prompt_pack.blood`.
- 공통 규약(shot_spec 선례): namespace `hwaro_tools.motion_ref`·`hwaro_tools.prompt_pack`, verify/convert 2모드, 종료코드 0 ok / 1 refused / 2 usage, `<root>=../../..` 상대경로, 인라인 `test` 포함, `*_spec.blood` 접미사 이름 회피, `package.blood` 수정 금지(기본 배치 자동 발견 기대; 안 잡히면 package.blood를 고치지 말고 중단·보고).
- 수정 금지: `package.blood`·`shot_spec.blood`·`style.blood`·기존 measure 도구·`stage3/src/**`·기존 `*.mjs/py/sh`·`AGENTS.md`.

## 6. S3 — 픽스처·시각 게이트

- 픽스처: `stage3/tools/blood/fixtures/motion_ref/*`·`stage3/tools/blood/fixtures/prompt_pack/*` — 양성/음성 JSON.
- 결정성 md5를 **입력 JSON / 변환 결과 JSON / PNG**로 분리해 각각 2회 실행 md5 일치를 확인한다.
- **시각 게이트(코드 검수와 분리)**:
  - 첫 컷 PNG 경로를 보고에 첨부.
  - 달라진 점 3줄 보고.
  - 참조와 대조.
  - 사용자 시각 승인 대기 — 승인 전에는 완료라고 쓰지 않는다.
  - 연속 2회 반려 시 방향 전환을 사용자에게 1회 재확인.

## 7. S4 — 판정식

- `picked = N_start + K = passed`
- `failed = refused = skipped = 0`
- `bash regress.sh` → `BASELINE OK (4)`
- `git diff --name-only` → 0줄(추적 수정 없음)
- 신규 파일은 허용 목록만.

## 8. 파일 허용 목록

허용 신규:
- `docs/design/motion-ref-prompt-pack-plan-2026-12-25.md` (이 문서)
- 워크트리 안 `stage3/tools/blood/motion_ref.blood`
- 워크트리 안 `stage3/tools/blood/prompt_pack.blood`
- 워크트리 안 `stage3/tools/blood/fixtures/motion_ref/*`
- 워크트리 안 `stage3/tools/blood/fixtures/prompt_pack/*`

수정 금지:
- `stage3/tools/blood/package.blood`
- `stage3/tools/blood/shot_spec.blood`
- `stage3/tools/blood/style.blood`
- 기존 measure 도구(`measure_*.blood`·`make_gltf_fixtures.blood`·`smoke_*.blood`·`round_report.blood`·`run_blender.blood`·`gltf_coverage_probe.blood`·`md5.blood`·`tear_runner.blood`·`zlib_shim.c`)
- `stage3/src/**`
- 기존 `*.mjs`/`*.py`/`*.sh`
- `AGENTS.md`

## 9. 중단 조건·되돌리기

중단 조건:
- 전제 불일치(S0-pre 항목 불일치, 착수 시점 HEAD/브랜치/추적 변경 상이)
- 허용 목록 밖 신규 파일
- 추적 파일 수정
- 동일 접근 2회 실패
- `blood check` 반복 실패
- S4 판정식 불일치

되돌리기: 워크트리 제거 + `feat/motion-ref` 브랜치 삭제.

## 10. 미확인 (S0-pre·S1에서 실측)

- 실측 N_start(`blood test .`)
- `std.sys.Command` 긴 argv 한도
- `std.json.Cursor`로 ffprobe JSON 파싱
- ffmpeg tile 가용성·PNG 결정성
- 패키지 밖 단독 실행(`blood run hwaro_tools.motion_ref.main` 등) 가능 여부

## 11. 범위 밖

- Muse Video 2 API·과금.

## 12. 가정 (설계 선택)

- S0-pre 격리 복제는 실행별 고유 임시 디렉터리 복사 후 원본·복제본 md5 대조로 해석한다.
- "패키지 밖 단독 실행"은 패키지 배치와 무관한 `blood run <ns>.main` 직접 실행 가능성으로 해석한다.
- 기록 이력: 2026-12-25 이 문서 1개만 main에 커밋·푸시했다(다른 파일 스테이징 없음).
