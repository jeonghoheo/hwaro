# 티저 바디 B0 계획 — MPFB2 CC0 전신(목 아래)·손·리그 기술 게이트

- 기준일: 2026-12-16
- 상태: **B0 완료·검증·커밋(ad74ce8, 2026-12-16)** — B1(자체 판정 재수정·복장·피부 텍스처) 착수: `docs/design/teaser-body-b1-plan.md` (사용자 지시: "이제 니가 보고 이상한거 없는지 판단하에 재수정들어가줘 그리고 옷같은거도 입혀봐")
- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/teaser-body` (브랜치 `feat/teaser-body`, 기준 `main` `ac0baf1`)
- 병행 세션: `teaser` 워크트리(`feat/teaser`)에서 정호·레나 헤드/얼굴 A안 제작 중 — 이 트랙은 그 파일·문서를 건드리지 않는다.
- 참고(read-only 복사, ignored): `stage3/run/teaser_body_ref/` — heads 계획·빌드 스크립트·build_meta·헤드 GLB, `character-anatomy-spec.md`(2026-12-16 개정), `teaser-plan.md`, Stage 12 캐릭터 문서·스크립트.

## 1. 목표와 경계

- MPFB2 CC0 베이스(`makehumancommunity/mpfb2` @ `232321450cb8f1090efb30dd70465c6749dc94d6`)로 정호(172cm)·레나(157cm)의 **목 아래 전신** + 5지 손·발 + 표준 리그/스킨 웨이트 + 테스트 포즈를 만든다.
- 헤드 세션의 `jeongho_head.glb`/`lena_head.glb`를 나중에 목에 맞물릴 수 있도록 같은 base·target·정규화(`scale_from_dm` 0.10876 m/dm)를 쓰고 neck seam 좌표·목 둘레를 문서화한다.
- **헤드/얼굴/머리카락은 만들지 않는다**(헤드 세션 범위). 1차는 **B0 기술 게이트만** 진행하고, 사용자 OK 전에는 B1(복장·피부 텍스처·최종 전신)로 넘어가지 않는다.
- 기존 추적 파일 수정 0 — 신규 파일만 추가. `stage3/src/**` 무수정. 커밋·푸시 0.

## 2. 입력·소스·라이선스

- `stage3/run/teaser_body_src/mpfb2` (ignored 복사본, 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`): `src/mpfb/data/3dobjs/base.obj`, `targets/**`, `rigs/standard/{rig.default.json,weights.default.json}`, `mesh_metadata/**`.
- 번들 에셋 데이터 CC0 1.0(`LICENSE.ASSETS.md`). 애드온 코드는 실행하지 않는다 — 데이터·타깃 가중합·리그/웨이트 JSON 파싱만 사용한다.
- `stage3/run/teaser_body_ref/heads/build_meta.json`의 헤드 세션 타깃 목록·정규화 값과 `teaser_body_ref/character-anatomy-spec.md` §2 비례 목표를 기준으로 삼는다.

## 3. 캐릭터 타깃

- 헤드 세션과 같은 두부 타깃(예: 정호 `macrodetails/asian-male-young` 0.8 + `caucasian-male-young` 0.2, `head/head-square` 0.6, `head/head-rectangular` 0.1, `chin/chin-bones-incr` 0.7; 레나 `macrodetails/asian-female-young` 1.0, `head/head-round` 0.7, `chin/chin-triangle` 1.0, `chin/chin-width-incr` 0.85 … 실제 값은 `heads/build_meta.json`의 `targets`와 대조) + 전신 타깃.
- 키: `targets/macrodetails/height` 등으로(또는 전역 스케일 보정) AABB 높이 1.72 m / 1.57 m. 얼굴·머리 스케일은 헤드 세션 정규화와 어긋나지 않게 한다(정규화 계약 문서화).
- 비례: `character-anatomy-spec.md` §2(성인 7.1~7.5등신, 어깨/팔/다리/손 비율). 리그: MPFB2 표준 리그(`rig.default.json`) + `weights.default.json` 기반, 손가락 본 포함, 정점당 ≤4 영향·가중치 정규화.

## 4. B0 합격 기준 (수치·프리뷰)

1. **무결성**: NaN/Inf 0, 타깃 범위 밖 0, 퇴화 삼각형 0, 극단 변위 없음.
2. **치수**: 명목 조립 신장(본문 + 헤드 절단 위 높이) 정호 1.72±0.01 m·레나 1.57±0.01 m; 목 아래 GLB AABB 높이 정호 1.476±0.01 m·레나 1.336±0.01 m(실측 1.4761/1.3359); `min.y = 0`(±0.002); 좌우 중심 x≈0(±0.002); 정면 +Z(glTF Y-up, 기존 캐릭터 규약).
3. **비례**: 두신비 7.1~7.5 (헤드 정규화 스케일 고정 시 정호 ≈7.24·레나 ≈7.15 예상; 실측 기록), 어깨너비/머리폭 남 2.2~2.5·여 2.0~2.3, 팔 길이 비 0.43~0.46, 다리 길이 비 0.47~0.50.
4. **손·발**: 5지(엄지 대립)·발 구조가 메시·리그 본 목록·프리뷰(손 클로즈업)에서 확인됨.
5. **리그·스킨**: 표준 리그 본 목록(≥20 + 손가락) 기록, 정점당 ≤4 influence, 가중치 합 정규화, 테스트 포즈(팔꿈치 90°·무릎 굽힘·목 회전)에서 붕괴·찢김 0.
6. **GLB 계약**: extensionsUsed/Required 0, 단일 임베드 버퍼(uri 없음), 임베드 PNG, TEXCOORD_0/JOINTS_0/WEIGHTS_0, non-sparse, sampler minFilter/magFilter 9729, JOINTS_1/WEIGHTS_1 없음; **2회 빌드 md5 동일**.
7. **hwaro 프리뷰**: 1920×1080 6~8컷(정호·레나 정면/3·4/측면 + 손 클로즈업 + 테스트 포즈), `hw.kit.clay`+postFX(Stage 11 표면만, kit-only·결정론·`Math.random`/`Date.now` 0), **2회 렌더 md5 전 컷 일치·전 컷 distinct**, `TEASER BODY` 로그.
8. **스모크·회귀**: `cd stage3 && bash smoke_teaser_body.sh` → `TEASER BODY OK`, 스크립트 python3/jq 토큰 0, 기존 추적 파일 수정 0(`git diff` 빈 출력), `git diff --check` clean, `cargo test --release` 51 passed(엔진 무수정).
9. **문서**: `stage3/assets/teaser/body/README.md`에 출처 URL·커밋·CC0·사용 데이터·타깃 목록·정규화/neck seam 계약·실측 수치·md5·명령·한계(미검증) 기록.

## 5. 산출물 (신규 파일만)

- `stage3/tools/blender/teaser_body_common.py` — base/target 로딩·가중합·리그/웨이트 파싱·검증 helpers
- `stage3/tools/blender/build_teaser_body.py` — Blender 5.3 헤드리스 빌드 (`blender -b --factory-startup --python ...`, 외부 프로세스 0, 난수·시계 0)
- `stage3/assets/teaser/body/jeongho_body.glb`, `lena_body.glb`, `build_meta.json`, `README.md`
- `stage3/scenes/teaser_body_scene.js` — 1920×1080 프리뷰 6~8컷
- `stage3/smoke_teaser_body.sh` — 빌드 2회 md5·데몬·hwagent 2회 렌더·치수/로그/결정론 검사 → `TEASER BODY OK`
- `docs/review/teaser-body-b0-2026-12-16.md` (검수 — 메인 작성)
- ignored: `stage3/run/teaser_body_build/`, `stage3/run/teaser_body_smoke/`, `stage3/run/teaser_body_ref/`, `stage3/run/teaser_body_src/`
- **수정 금지**: 기존 추적 파일 전부(README·docs/design·stage3/src/**·기존 scenes/smokes/assets·Cargo.lock). `teaser` 워크트리 접근 금지(참고는 `run/teaser_body_ref/` 복사본만).

## 6. 실행·검증 명령

```bash
blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py
cd stage3 && bash smoke_teaser_body.sh
cd stage3 && cargo test --release
git diff --check && git status --short
```

## 7. 보고 형식

- worker: 첫 줄 `검증됨|미검증|실패` + 근거 명령 1개·출력 1줄 + 스키마 JSON(수치·경로·한계).
- 메인: 산출물 파일 직접 확인(치수·md5·프리뷰 PNG 열람), reviewer 1패스, `docs/review/teaser-body-b0-2026-12-16.md` 기록, `NOW.md` 갱신.
- 사용자 보고: B0 결과 요약 + PNG 경로 + 미검증/한계. B1(복장·피부 텍스처·최종 전신)은 사용자 OK 후 별도 착수.


## 8. 실행 결과 (2026-12-16, 메인 재검증)

- 상태: **B0 완료·검증**(feat/teaser-body 미커밋) — B1(복장·피부 텍스처·최종 전신)은 사용자 판정 후 착수. 커밋·푸시 0.
- 구현: worker(opencode-go/deepseek-v4.1-flash) 1차 빌드·GLB·씬·README → 2차 스모크·포즈 진단·문서 보완. 산출물:
  - `stage3/assets/teaser/body/jeongho_body.glb`(844,332 B, md5 `e87d34fad0bad9459b57cc1b62e82ec4`), `lena_body.glb`(841,368 B, md5 `5655e617758b0d23111b762c2455a685`), `build_meta.json`, `README.md`
  - `stage3/tools/blender/teaser_body_common.py`, `stage3/tools/blender/build_teaser_body.py`, `stage3/scenes/teaser_body_scene.js`, `stage3/smoke_teaser_body.sh`
- 실측(메인 실행): `cd stage3 && bash smoke_teaser_body.sh` → exit 0, 마지막 줄 `TEASER BODY OK`, real 8.95 s(스모크 내부 wall_s=9·render_wall_s=3; ms/wall은 실행마다 소폭 변동). 2회 빌드 md5 동일·assets와 일치, GLB 계약 통과(extensions 0·단일 버퍼·임베드 PNG·JOINTS_0/WEIGHTS_0·JOINTS_1 없음), hwagent 2회 렌더 8/8 md5 일치·8컷 distinct·1920×1080·픽셀 sanity 8/8·`TEASER BODY`/샷 순서 로그.
- 치수·비례: 정호 명목 신장 1.7200 m(목 아래 AABB 1.4761)·레나 1.5700 m(AABB 1.3359), 발바닥 y=0·x 중심 0; 두신비 7.239/7.149, 어깨너비/머리폭 2.354/2.146, 팔 길이 비 0.440/0.442, 다리 길이 비 0.475/0.474; 리그 104관절(손가락·발가락 5지×3절 + 중수골 4), ≤4 influence·가중치 합 1.0. 테스트 포즈(팔꿈치 90°·왼 무릎 1.10 rad·목 0.60 rad+tilt 0.08 rad) edge stretch [0.245,2.625]/[0.195,2.388]·붕괴 삼각형 0 — 최대·최소는 목 seam 경계와 팔꿈치 국소(클로즈업 `run/teaser_body_closeup_out` 시각 확인, 찢김·구멍 0). 상세 수치·부위는 `stage3/assets/teaser/body/README.md`·`build_meta.json`.
- 프리뷰: `stage3/artifacts/teaser_body/frame_0000..0007.png` 8컷(정호·레나 정면/3·4/측면, 손 클로즈업, 테스트 포즈 2샷) — 메인이 8컷 모두 열어 목 아래 바디·5지 손·포즈 변형 확인.
- 회귀: `cargo test --release` 51 passed; `git diff --stat` 빈 출력(추적 파일 수정 0)·`git diff --check` clean; 스모크 python3/jq 토큰 0.
- 목 seam 계약: 헤드 GLB 배치 translation 정호 (0, 1.6103, 0)·레나 (0, 1.4676, 0), cut_plane_y -0.1342/-0.1317. 레나 헤드 스케일 0.108745 vs 본문 0.10876(0.014%, seam z 약 0.5 mm) 차이, 정호 ring 정점 50 vs 48 위상 차이는 README에 명시(실제 조립은 미검증).
- 검수: reviewer(opencode-go/hy4-flash) 1차 `검증됨`·문서 지적 3건(medium 1·low 2) → 메인 국소 수정 → 2차 재검수 3/3 해소·신규 0. 기록 `docs/review/teaser-body-b0-2026-12-16.md`.
- 미검증·한계: 실제 헤드 GLB와의 조립·목 맞물림 렌더는 헤드 세션 소유로 미실시(계약 수치만), 스킨 텍스처는 128×128 최소 절차 PNG(해부 페인팅 없음), 테스트 포즈는 단일 프레임(90° 초과 굴곡·달리기 관통 미검증), 복장·최종 품질은 B1.
