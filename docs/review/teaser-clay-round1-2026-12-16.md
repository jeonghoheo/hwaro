# 검수 — 티저 클레이 캐릭터 1차: 레나 클레이 흉상 POC (2026-12-16)

- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay` (브랜치 `feat/teaser-clay`, 기준 `main` `f05f6c7`, 미커밋)
- 검수자: reviewer (읽기 전용, Code Mode `agent()`, 에이전트 기본 모델). 셸 제한으로 테스트·md5 재실행 불가 → **정적 대조 검수** + 메인 실측 인용.
- 대상 델타(신규만): `docs/design/teaser-clay-round1.md`, `stage3/tools/blender/build_clay_rena.py`, `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `stage3/artifacts/clay_rena/result.json`(+PNG).

## 판정

- reviewer 1차: **검증됨** — 실제 결함은 low 2건(문구·주석)뿐, high/medium 0.
- reviewer 확인 요지: 기준 `f05f6c7` 대비 추적 파일 diff 0(엔진·기존 자산/씬/스모크/baseline 수정 0), 신규 파일만 존재; 문서 수치(GLb 579,188B·verts 14,124·tris 19,732·materials 9·height 1.2458)와 build_meta·README 일치, checks 21키 전부 true; 팔레트 9색·roughness·GLB 계약·bbox/높이·part 구성 일치; analytic primitives 와인딩 정상, blush 법선 정렬·head_surface_y·단추 y·결정론(랜덤/시계/외부파일 0)·계약검사 논리 결함 없음; 씬 설정(clay toon/clay 값, postFX, light, camera, yaw, clear) 문서와 완전 일치, 키트 전용·RNG/Date 0; 스모크가 빌드 2회 md5·씬 정적검사·cargo build·자기 namespace 데몬·렌더 2회 md5/dims·로그/waiver·artifacts 복사까지 종단 검증하며 타 namespace 침범 0.

| # | 심각도 | 위치 | 내용 | 조치 |
|---|---|---|---|---|
| 1 | low | `stage3/tools/blender/build_clay_rena.py`(README 생성 문구) ↔ `docs/design/teaser-clay-round1.md`, `stage3/assets/teaser/clay/README.md` | "계약 21개 통과 시에만 출력" 문구가 부정확 — GLB를 먼저 export하고 검사 후 meta/README를 쓰므로 실패 시 GLB가 남을 수 있음 | 문서·빌더 README 문구를 "export 후 검사해 통과 시에만 build_meta·README 기록, 실패 시 빌드 실패·출력 GLB는 계약 미검증"으로 정정(기본 빌드 재실행으로 asset README 갱신) |
| 2 | low | `stage3/scenes/teaser_clay_rena_scene.js:1`, `stage3/smoke_teaser_clay_rena.sh:2-3` | 주석의 `Lena`·`1080x1080->1920x1080` 표기 불일치(기능 영향 없음) | 주석을 `Rena`·`1920x1080`으로 정정 |

## 메인 재검증에서 추가 발견·수정

- 검수 후 작업 트리 루트에서 문서의 명령(`bash stage3/smoke_teaser_clay_rena.sh`)으로 스모크를 재실행했더니, 스모크가 `cd "$ROOT"` 뒤 상대경로 `BASH_SOURCE[0]`로 자기 파일 토큰 검사를 하면서 `grep: stage3/smoke_teaser_clay_rena.sh: No such file`로 실패했다(스크립트 자체 `$BASH_SOURCE` 상대경로 버그, reviewer 정적 검수에서 미포착).
- 수정: 스크립트 시작 시 `SELF_PATH`를 절대경로로 고정하고 `cd` 뒤 그 경로를 사용. 이후 루트에서 실행해 **`CLAY RENA SMOKE OK`** 재확인.

## 메인 최종 재검증 (실측, 2026-12-16)

```text
$ cd ~/.local/share/opencode/worktree/e49238/teaser-clay && bash stage3/smoke_teaser_clay_rena.sh
  ... (모든 ok 항목 통과) ...
  ok    glb build determinism: 2 builds md5 identical (4cd02949d36679a3416a74fabdd746c3) bytes=579188
  ok    1080p determinism: 2 renders md5 identical (4a7f3f6e2783f6f1dae303bca035b4f3)
  ok    1080p dims: DIMS OK ... got=1920x1080 want=1920x1080
  ok    render_ms=116/113 texture_bytes=16588800
  ok    artifacts/clay_rena: rena_clay_1080p.png + frame_0000.png + result.json + anim.mp4
CLAY RENA SMOKE OK
$ bash stage3/regress.sh        → BASELINE OK (4)
$ git diff --check              → exit 0
$ md5 -q stage3/assets/teaser/clay/rena_clay.glb stage3/assets/teaser/clay/build_meta.json stage3/artifacts/clay_rena/rena_clay_1080p.png
  4cd02949d36679a3416a74fabdd746c3
  8dcddcc508485f498734ed1fae862d96
  4a7f3f6e2783f6f1dae303bca035b4f3
$ git status --short → 신규 5항목만: docs/design/teaser-clay-round1.md, stage3/assets/teaser/clay/, stage3/scenes/teaser_clay_rena_scene.js, stage3/smoke_teaser_clay_rena.sh, stage3/tools/blender/build_clay_rena.py
```

- GLB `rena_clay.glb`: 579,188 B, md5 `4cd02949d36679a3416a74fabdd746c3` (2회 빌드 일치), verts 14,124, tris 19,732, materials 9, height 1.2458; build_meta md5 `8dcddcc508485f498734ed1fae862d96`.
- 1컷 `stage3/artifacts/clay_rena/rena_clay_1080p.png`: 1920×1080, md5 `4a7f3f6e2783f6f1dae303bca035b4f3` (2회 렌더 일치), 최신 스모크 render_ms 116/113(직전 실행 142/117 — 회차 변동), texture_bytes 16,588,800. 메인이 PNG를 직접 열어 확인: 레나 클레이/비닐 흉상 1컷(구리빛 클레이 웨이브 머리·크림 머리띠·점 눈·아치 눈썹·작은 코·미소·둥근 블러시·민트 코트·크림 카울·진주 귀걸이, 따뜻한 베이지 배경, 3/4 구도).

## 미검증·한계

- reviewer는 셸 제한으로 스모크/회귀/md5 재계산을 직접 실행하지 못함(메인 실측 인용).
- 정적 단일 메시·리그/모프/애니메이션/텍스처 0, 참조의 미세 클레이 지문·펠트 섬유·복잡한 옷 주름 생략, hwaro 실시간 셰이더(경로추적 소프트 섀도 없음).
- 사용자 시각 판정 전. 커밋·푸시 0. 레퍼런스 이미지 저장소 복사 0.