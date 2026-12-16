# 검수 — 티저 바디 B1 (B0 자체 판정·재수정 + 복장·피부 텍스처·13컷 프리뷰) — 2026-12-16

- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/teaser-body` (브랜치 `feat/teaser-body`, 기준 HEAD `ad74ce8` = B0 커밋)
- 검수자: reviewer (`opencode-go/hy4-flash`, 읽기 전용) — 셸 권한 제한으로 정적 검수 + 메인 실측 인용.
- 대상(이번 델타): `docs/design/teaser-body-b1-plan.md`(신규), `stage3/tools/blender/teaser_body_outfit.py`(신규), `build_teaser_body.py`, `stage3/assets/teaser/body/{README.md,build_meta.json,jeongho_body.glb,lena_body.glb}`, `stage3/scenes/teaser_body_scene.js`, `stage3/smoke_teaser_body.sh`, `docs/design/teaser-body-plan.md`(상태줄 1줄).

## 판정

- 1차: **검증됨** — 지적 4건(전부 low: 산출물 누락 1·문서/코드 정합 3).
- 처리: 메인이 4건 국소 수정 → 2차 재검수 **4/4 해소·신규 0**.

| # | 심각도 | 위치 | 내용 | 처리·재확인 |
|---|---|---|---|---|
| 1 | low | `docs/design/teaser-body-b1-plan.md` §4·§3-8 | 검수 문서 `docs/review/teaser-body-b1-2026-12-16.md` 미생성 | 이 문서 생성(2차 확인) |
| 2 | low | `stage3/tools/blender/build_teaser_body.py` write_readme | README 스모크 기록에 `wall_s=21·render_wall_s=5` 하드코딩 → 최종 회차와 불일치 | 해 줄의 하드코딩 시간 제거(실행 회차 로그·artifacts 참조로 변경) 후 README 재생성 — 2차 확인 |
| 3 | low | `stage3/tools/blender/teaser_body_outfit.py` `build_coat_profile` | 미사용 대입 `zc_e, rx_e, ry_e = prof.at(y_meas_end)`(dead assignment) | 해당 줄 삭제·`py_compile` OK·재빌드 md5 동일 — 2차 확인 |
| 4 | low | `build_teaser_body.py` write_readme 한계 목록 | 계획 §6의 '레나 뒷목 스카프 루프 캡슐처럼 보임' 한계가 README에 누락 | README 한계에 1줄 추가·재생성 — 2차 확인 |

## 2차 재검수

- **2차: 4/4 해소·신규 0** — 검수 문서 존재(1), 하드코딩 스모크 시간 제거·README 반영(2), 미사용 대입 삭제(3), README 스카프 루프 한계 추가(4) 모두 확인. 남은 의심: 2차 결과 기록(본 항목으로 반영 완료).

## 메인 재검증 실측 (최종 코드·자산 기준)

```text
$ cd stage3 && bash smoke_teaser_body.sh
  ok    glb determinism jeongho: build1=build2=assets md5=499e21407feb177ebfb76efb23c65631 bytes=3681680
  ok    glb determinism lena: build1=build2=assets md5=7f516708f633ede57015832f00d19d58 bytes=3634876
  ok    determinism: 13/13 frame md5 identical across 2 renders
  ok    distinct: all 13 shots have distinct frame md5
  info  render_wall_s=5
  info  wall_s=22 render_wall_s=5
TEASER BODY OK

$ cd stage3 && cargo test --release
test result: ok. 51 passed; 0 failed

$ git diff --check → exit 0 (clean)
$ git status --short → 이 트랙 소유 수정 8파일 + 신규 2파일만
$ grep -c python3 stage3/smoke_teaser_body.sh → 0 ; grep -c jq → 0
```

- GLB 최종: 정호 3,681,680 B / md5 `499e21407feb177ebfb76efb23c65631` / tris 101,368 / verts 52,169 / prims 2·materials 2·images 2(512 PNG)·joints 104 / bounds max.y 1.4761·min.y 0·x 중심 0; 레나 3,634,876 B / md5 `7f516708f633ede57015832f00d19d58` / tris 99,868 / verts 51,408 / 같은 계약 / bounds max.y 1.33589·min.y 0. `build_meta.json` ok=true·체크 87/87(실패 0). 가중치 최대 4·합 [1,1]·zero 0.
- 복장: 정호 34파트(42,023v/83,020t) — 파카·양털 칼라 밴드+퍼프 30·크림 터틀넥·남색 목도리·5지 장갑·팬츠·부츠·숄더 캡 등; 레나 31파트(41,333v/81,664t) — 민트 A라인 코트·벨트/버클·진주 단추 5+포켓 2·크림 목도리·5지 장갑·레깅스·털부츠(털 링+퍼프 20)·숄더 캡 등. 팔레트 32셀·lin_to_srgb 인코딩.
- seam 계약 불변: 정호 1.4761 m/perimeter 0.4021/ring 48/offset 1.6103/명목 1.72; 레나 1.33589/0.3701/52/1.46761/1.57. testpose(복장 포함) 정호 stretch 2.6247·min area 0.1466·붕괴 0; 레나 2.3876·0.0829·0.
- 프리뷰 13컷 `stage3/artifacts/teaser_body/frame_0000..0012.png` 1920×1080, 2회 렌더 13/13 md5 일치·distinct 13·pixel sanity 13/13·result done. 메인이 13프레임을 직접 열어 B0 결함(피부 인코딩·과한 grain·각진 실루엣) 및 1~4차 시각 결함(어깨 구멍·평판 챙·부츠/팬츠 레이어·떠 있는 실선·손목 커프스·배경 노란 구체·마블링·뾰족/과부풀 어깨·부츠 토 박스) 해소 확인: 어깨·겨드랑이 배경 비침 0, 누드 부위 미노출, 손목 피부 노출 0, 떠 있는 실선 0.

## 검수자 확인 사항 (1차 verified_points 요약)

- build_meta ok=true 87건/0건, aggregate md5·bytes·tris·verts·파트 수가 README·계획 §6·스모크 로그와 동일.
- 스모크: `bad()`→exit 1, 정리 범위는 `artifacts/teaser_body`·`run/teaser_body_smoke_*`만(`run/teaser_body_ref|src` 미건드림), kit-only·난수 0·8-bit finish·2회 렌더 md5·distinct·샷 순서 검사 실질적.
- 씬: hw.kit gltf/clay/postFX, tonemap none·bloom 0, 13 shot 정의, `Math.random`/`Date.now`/`new Date` 0.
- 코드 대조: ±0.30 m 슬리브 blend, lin_to_srgb 인코딩(빌드·아틀라스), knee_band/leg_seams 제거, shoulder_caps·boot_foot_boxes·glove_wrist_bands 코드+메타 존재, pose_parts 35/32 = body 1 + 복장 34/31.
- 범위: `stage3/src/**`·다른 스모크/자산·다른 워크트리 무수정(메인 인용), 헤드/얼굴/머리카락/머리띠/귀걸이/안경은 헤드 세션 범위로 제외.

## 미검증·한계

- 실제 헤드 GLB와의 조립·목 맞춤 렌더 미실시(계약 수치만; 레나 헤드 스케일 0.108745 vs 본문 0.10876, 정호 ring 50 vs 48 문서화 유지).
- 머리띠·귀걸이·안경 미포함(헤드 세션). 천·주름 물리 시뮬레이션 없음, 단일 testpose 프레임만 검증.
- 시각 한계: 어깨 요크가 넓고 구조적인 편(각지게 보일 수 있음), 후드·양털 칼라·칼라 밴드·소매 이음새·부츠 앞코는 단순화된 절차적 클레이 조형, 레나 뒷목 스카프 루프가 두툼한 캡슐처럼 보임. 최종 품질 판정은 사용자 대기.
- reviewer는 셸 권한 제한으로 스모크·cargo test·GLB 바이너리 직접 열람을 하지 않고 메인 실측 인용·build_meta 대조로 검수했다.