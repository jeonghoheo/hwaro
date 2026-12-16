# 3차 검수 — 에이전트 파이프라인 Phase 1 (hwagent + python-free 티저 스모크 + 문서) (2026-12-15)

- 대상(delta): `stage3/examples/hwagent.rs`, `stage3/Cargo.toml`, `stage3/smoke_teaser_characters.sh`, `docs/design/teaser-plan.md`, `docs/design/agent-pipeline-plan.md`
- 산출물: `stage3/artifacts/teaser_chars/frame_0000..0004.png`, `result.json`, `summary.json`; 로그 `stage3/run/teaser_chars_rev3_main_smoke.log`
- 검수자: reviewer (`opencode-go/hy4-flash`), 읽기 전용
- **판정: 검증됨 (메인 수정·재검증 완료)** — reviewer 1차 판정은 `미검증`(지적 4건: medium 2·low 2)이었고, 메인이 전건 수정 후 스모크를 재실행해 확인했다.

## reviewer 1차 지적 및 처리 (4건)

| # | 심각도 | 위치 | 문제 | 처리 |
|---|---|---|---|---|
| 1 | medium | `docs/design/teaser-plan.md` §9 | 문서의 `render_ms=369`/`encode_ms=170`이 당시 `result.json`(`540`/`187`)과 불일치(실행마다 변동하는 값) | 메인 최종 재검증 실행 후 현재 `result.json` 값(`render_ms=366`, `encode_ms=171`)으로 갱신하고 회차별 변동 목록 명시 |
| 2 | medium | `docs/design/agent-pipeline-plan.md` §3 | "`engine.rs` `TEX_MAX_PX=4096` 텍스처 픽셀 캡" 주장이 코드에 없음(4096은 `store.rs:61-62` 렌더 width/height 상한) | 해당 불렛을 렌더 캔버스 상한(`store.rs:61-62`)으로 정정하고 텍스처 픽셀 상한은 "코드에서 미확인"으로 표기. Blender export 검증 목록의 "텍스처 크기 제한" 문구도 제거 |
| 3 | low | `stage3/examples/hwagent.rs` | `runs=1`이어도 `determinism_ok=true`가 될 수 있음(실제 스모크는 runs=2라 영향 없음) | `determinism_ok = cfg.runs >= 2 && same == cfg.frames`로 수정 |
| 4 | low | `stage3/smoke_teaser_characters.sh` | 측정 출력이 `jq`에 하드 의존 | `jq` 블록 제거(hwagent가 이미 `-- measurements` 출력을 tee), 스크립트 내 `jq`/`python3` 토큰 0. 요약 존재 확인으로 대체 |

## 메인 최종 재검증 (수정 후)

```text
$ cd .../teaser/stage3 && /usr/bin/time -p bash smoke_teaser_characters.sh
real 5.16
...
-- measurements
   frames=5 res=1280x720 out=artifacts/teaser_chars
   md5 t0=e6a601f72caa0e0c8358d6db0b55975e
   md5 t1=016c598d27d171e85f5fc3ab8313a865
   md5 t2=722de8e703797296453bfde55b276142
   md5 t3=7eaef96aec37d317ee5cf8f595147f71
   md5 t4=a0d7861963dd9fe4b1e554b1223b96bf
   result render_ms=366 encode_ms=171 mp4_bytes=170064 fps=24/1 status=done
HAGENT OK
TEASER CHARACTERS OK
```

- exit 0, 2회 렌더 5/5 md5 일치, 5장 고유, PNG 1280×720, `summary.json` `determinism_ok=true`·`distinct_md5=true`.
- `grep -c python3 smoke_teaser_characters.sh` → `0`, `grep -c jq smoke_teaser_characters.sh` → `0`.
- 시스템 `md5 -q` 5개 = hwagent md5 5개 일치. `git diff --check` clean.
- `git status --short`: `M stage3/Cargo.toml` + 신규 `docs/design/agent-pipeline-plan.md`, `docs/design/teaser-plan.md`, `stage3/examples/hwagent.rs`, `stage3/scenes/teaser_characters_scene.js`, `stage3/smoke_teaser_characters.sh` (+ 기존 `docs/review/teaser-opening-rev1.md`). 엔진 `src/**`·기존 스모크·tools·자산·사진 수정 0, 커밋 0.

## 성능 실측 (로컬 1회성, 일반화 아님)

- 수정 전 python3 기반 스모크 3회: 19.86 / 19.28 / 19.12 s (python3 토큰 5).
- 수정 후 hwagent python-free 스모크 3회: 3.52 / 5.08 / 3.42 s + 메인 최종 1회 5.16 s (python3 0).
- 렌더 자체(`render_ms`/`encode_ms`)는 엔진 무변경으로 변동 범위 내 동일(관측 366~583 / 170~432 ms), `mp4_bytes=170064`·프레임 md5 5개 불변.

## 미검증 / 남은 항목

- Blender 5.3.0 헤드리스 자산 빌드·`.glb` export→`hw.kit.gltf` 로드·렌더는 **미실행·미검증**(문서에 제약과 미확인 항목 명시). 다음 단계.
- Blender 내장 `bpy` 사용 범위(에셋 빌드 시에만)는 사용자 확인 사항(기본안으로 진행).
- 기존 다른 스모크/regress의 python3 제거(Phase 2·3), Stage 10~12 본 작업 미착수.
- 1920×1080·20~24초 최종 렌더 시간, 타이틀/오디오 합성 미구현.
