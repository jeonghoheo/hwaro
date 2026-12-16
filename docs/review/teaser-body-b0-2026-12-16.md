# 검수 — 티저 바디 B0 (MPFB2 CC0 목 아래 전신·손·리그 기술 게이트) — 2026-12-16

- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/teaser-body` (브랜치 `feat/teaser-body`, 기준 `main` `ac0baf1`, 미커밋)
- 검수자: reviewer (`opencode-go/hy4-flash`, 읽기 전용) — 셸 권한 제한(git diff/log/find/file)으로 smoke·cargo test·렌더는 미실행, 메인 실측 인용.
- 대상(이번 델타만): `docs/design/teaser-body-plan.md`, `stage3/tools/blender/teaser_body_common.py`, `build_teaser_body.py`, `stage3/assets/teaser/body/{README.md,build_meta.json,jeongho_body.glb,lena_body.glb}`, `stage3/scenes/teaser_body_scene.js`, `stage3/smoke_teaser_body.sh`.

## 판정

- 1차: **검증됨** — 지적 3건(medium 1·low 2), 전부 문서 정합 문제.
- 처리: 메인이 3건 국소 수정 → 2차 재검수 **3/3 해소·신규 0**.

| # | 심각도 | 위치 | 내용 | 처리·재확인 |
|---|---|---|---|---|
| 1 | medium | `docs/design/teaser-body-plan.md` §4.2 | 'GLB AABB 높이 1.72/1.57' 기준과 목 아래 GLB 실측 AABB(1.4761/1.3359) 불일치 | '명목 조립 신장(본문+헤드)' 1.72/1.57 + 목 아래 GLB AABB 1.476±0.01/1.336±0.01(실측 1.4761/1.3359)로 개정 — 2차 확인 |
| 2 | low | `stage3/assets/teaser/body/README.md` 정규화 bullet | 레나 스케일 0.108745 vs 본문 0.10876 차이를 '동일 규격'으로 단정 | 차이 0.014%·seam z 약 0.5 mm(본문 -0.09321 vs 헤드 ring -0.09269)·build_meta 병기 명시 — 2차 확인 |
| 3 | low | README seam bullet | ring 위상 차이(정호 50 vs 48)를 clamp 행 차이만으로 단정 | 정점 수 50 vs 48·레나 52 vs 52 명시, 원인은 '추정(대체 clamp 행 재측정 미실시)', 조립 검증 미실시 명시 — 2차 확인 |

## 메인 재검증 실측

```text
$ cd stage3 && /usr/bin/time -p bash smoke_teaser_body.sh
  ok    determinism: 8/8 frame md5 identical across 2 renders
  ok    distinct: all 8 shots have distinct frame md5
  info  wall_s=9 render_wall_s=3
TEASER BODY OK
real 8.95

$ cd stage3 && cargo test --release
test result: ok. 51 passed; 0 failed

$ git diff --stat   (빈 출력)  / git diff --check (exit 0)  / git status --short (신규 untracked만)
$ grep -c python3 stage3/smoke_teaser_body.sh → 0 ; grep -c jq → 0
$ md5 -q stage3/assets/teaser/body/{jeongho_body.glb,lena_body.glb}
e87d34fad0bad9459b57cc1b62e82ec4
5655e617758b0d23111b762c2455a685
```

- GLB·스모크: 2회 빌드 md5 동일·assets 일치, extensions 0·단일 임베드 버퍼·임베드 PNG·TEXCOORD_0/JOINTS_0/WEIGHTS_0·JOINTS_1 없음, hwagent 2회 렌더 8/8 md5 일치·8컷 distinct·1920×1080·픽셀 sanity 8/8·로그/샷 순서 확인.
- 비례: 명목 1.7200/1.5700 m(목 아래 AABB 1.4761/1.3359), 두신비 7.239/7.149, 어깨/머리폭 2.354/2.146, 팔 0.440/0.442, 다리 0.475/0.474; 리그 104관절(5지 손·발가락), ≤4 influence·가중치 합 [1.0, 1.0].
- 포즈: 팔꿈치 90°·왼 무릎 1.10 rad·목 0.60 rad+tilt 0.08 rad에서 edge stretch [0.245,2.625]/[0.195,2.388], 붕괴 삼각형 0, 최대·최소는 목 seam 경계·팔꿈치 국소. 클로즈업 `run/teaser_body_closeup_out`(ignored)과 최종 `artifacts/teaser_body/frame_0000..0007.png` 8컷을 메인이 열어 시각 확인(목 아래 바디, 5지 손, 포즈 변형; 찢김·구멍 없음, 팔꿈치 LBS 압축 주름과 목 경계 각짐은 한계로 기록).
- reviewer `verified_points`: build_meta checks 전부 ok·md5 일치, README 두부 타깃 9/10종이 헤드 세션 targets와 정확히 일치, 높이 보정 k 산술 일치, 씬 8컷·kit-only·결정론·pose 반영, smoke 실패 시 exit 1·자기 네임스페이스만 rm·python3/jq 0, git diff 없음.

## 미검증·한계

- 실제 헤드 GLB와의 조립·목 맞물림 렌더 미실시(계약 수치만; 레나 스케일 0.014% 차이, 정호 ring 위상 50 vs 48).
- 스킨 텍스처는 128×128 최소 절차 PNG(계약용, 해부 페인팅 없음). 복장·최종 피부 품질은 B1(사용자 OK 후).
- 테스트 포즈 단일 프레임만(90° 초과 굴곡·달리기/쪼그림 관통 미검증).
- reviewer는 셸 제한으로 smoke·cargo test·렌더 미실행(메인 실측 인용). GLB 바이너리는 직접 열람하지 않고 build_meta·smoke와 대조.
- 커밋·푸시 0.
