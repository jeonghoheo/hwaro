> 2026-12-17: 이 문서는 3차 POC 기록이며 최신 상태는 `docs/design/teaser-clay-rena-round4.md`를 본다.
# 티저 클레이 캐릭터 3차 — 레나 클레이 흉상 POC 3차 (2026-12-17)

- 상태: **3차 POC 구현·스모크 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-round3` (브랜치 `feat/teaser-clay-round3`, 기준 `main` `362aee2`)
- 관련: [2차 설계](teaser-clay-round2.md)(역사 기록), [검수](../review/teaser-clay-round3-2026-12-17.md), `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 사용자 피드백(헥스 주석, 2026-12-17)

- #1 (0:14): "얼굴 형태도 너무 동그랗고 좀 사람 형태처럼 만들어 주고 있으면 좋겠어. 그리고 머리카락도 뭔가 덩어리 같은 게 좀 많지 않나? 내가 준 이미지들 보면은 머리 형태들이 다 이래." — 얼굴 ①(둥근 형태)와 머리카락 ②을 지적.
- #2 (0:27): "그리고 몸통도 뭔가. 관절 이거 보면은 조금 연결 부분이 좀 자연스럽지도 않고 비율적인 것도 잘 생각해봐." — 좌우 어깨·소매 연결부를 지적.
- 참고한 사용자 첨부 레퍼런스 6장(저장소 미복사): 사람형 턱·하악선과 매끄럽게 정리된 보브/스컬프트 헤어, 카디건·후디의 자연스러운 어깨-소매 실루엣.

## 1-A. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round3/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, md5 `497f8793295efa87e36e350d92576ddf`)
- 달라진 점 3줄:
  1. 얼굴이 구형에서 턱·하악이 좁아진 사람형 타원으로 바뀌고 코·입·블러시·눈이 새 표면에 밀착.
  2. 헤어가 굵은 튜브 컬·락 덩어리에서 매끄러운 보브 셸+스웁트 프린지+부드러운 웨이브 릿지로 정리.
  3. 몸통이 슬림 torso와 어깨로 말려 들어가는 퍼프 소매로 이어져 어깨 연결부·비율이 정리.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 2. 반영 내역

| 항목 | 2차 | 3차 반영 |
| --- | --- | --- |
| 얼굴형 | 반지름 0.30 구형에 가까운 타원체(HEAD_SY 0.93) | `HEAD_RX=0.252·HEAD_RY=0.268·HEAD_RZ=0.305`, `HEAD_LIFT=0.065`. `head_mesh` 변형 파라메트릭 표면: 아래쪽 `head_taper`로 턱·하악 최대 20% 축소, 상부 5.5% 축소, `head_depth` 아래쪽 5% 얕게, `head_chin_bump`로 앞턱 -Y 0.020 전진. `head_surface_point/head_surface_y/head_normal`를 새 표면에 맞춰 갱신해 눈·눈썹·미소·블러시·코·프린지가 표면에 밀착. |
| 헤어 | 캡 + 굵은 tube 컬 10개 + 어깨 위 굵은 락 3개(덩어리·로프 인상) | 매끄러운 shoulder-length bob 셸 1개(`HAIR_C=(0,0.050,0.985)`, `HAIR_R=(0.305,0.278,0.310)`, 밑단 z≈0.675로 턱선·목 개방) + 넓고 납작한 사이드 스웁트 프린지 1개(`swept_lock` half-width 0.056·thick 0.030) + 셸에 밀착한 부드러운 웨이브 릿지 3개(`hair_lock_front_r/l`·`hair_lock_back`, half-width 0.048~0.058·thick 0.023~0.026). 굵은 튜브 락·별도 캡 컬 제거, 머리띠 없음 유지. |
| 몸통·어깨 | 넓은 A라인 torso(rx 최대 0.362) + 별도 arm lathe 원통 2개 + shoulder ellipsoid 2개가 맞닿아 어깨 연결부·비율 부자연 | `COAT_PROFILE` 슬림 torso(rx 0.238→0.248→0.104, `COAT_SY=0.64`) + `arm_mesh` loft 소매 2개(`ARM_PROFILE` (cx,cy,r,z): 중심 x 0.291→0.205로 어깨 위에서 안쪽으로 말려 들어가고 반지름 0.082→0.006, `coat_arm_r/l`). 별도 shoulder ellipsoid 제거. bbox X ±0.371(2차 ±0.436)로 슬림, 어깨 경사→퍼프 소매→옆면 실루엣 연속. 단추 z 0.365/0.285. |
| 유지 | 팔레트 12재질·노멀맵 2장·카울 3겹·눈 5겹·목·코·입·블러시·진주·엔진 경로 | 동일 유지(엔진 수정 0, 12재질·2 임베드 PNG 1024²·normalTexture 7재질). |

### 새 헬퍼(모두 결정론 analytic)

- `swept_lock`: Catmull-Rom 곡선을 따라 타원 단면(폭·두께, 중심 방향으로 두께 정렬)을 가진 납작한 락 메시. 기존 `swept_tube`처럼 결정론적 ring·cap 생성.
- `arm_mesh`: (cx, cy, r, z) 프로파일을 원형 ring으로 loft하고 양끝 cap을 닫는 소매 메시. 어깨 쪽에서 중심이 안으로 들어오며 반지름이 줄어 자연스러운 set-in sleeve 실루엣을 만든다.
- 기존 `swept_tube`는 눈썹·미소에만 사용.

## 3. 계약·검증

- `stage3/smoke_teaser_clay_rena.sh`: Hwaro SUN_LEN 제한 때문에 소켓 경로를 `$ROOT/run/...`에서 `/tmp/clay_rena_smoke_$$.sock`으로 변경(한 줄). 빌드 스크립트의 자체 검사 25개(필수 구성 그룹 `mint_coat`=coat_body·coat_arm_r·coat_arm_l로 갱신)는 개수·키 유지.
- 실행:
  ```sh
  cd ~/.local/share/opencode/worktree/e49238/teaser-clay-round3
  bash stage3/smoke_teaser_clay_rena.sh      # -> CLAY RENA SMOKE OK
  cd stage3 && bash regress.sh                # -> BASELINE OK (4)
  ```
- **스모크 실측(메인)**: Blender 빌드 2회 md5 동일, `checks=25_all_pass`, 1920×1080 2회 렌더 md5 동일, `DIMS OK`, GLTF images=2 textures=2·GLTF_PBR prims=12 pbr_prims=7·TEXTURE 2건, clay/finish 로그·waiver 확인, `CLAY RENA SMOKE OK`.
- **GLB·이미지**: GLB `rena_clay.glb` 5,887,496 B·md5 `99ef36d7a36e2f03660eb33cb8ea9afb`, verts 13,868·tris 20,144·materials 12·primitives 12·images/textures 2/2·height(glTF Y) 1.2950·bbox X ±0.371; `build_meta.json` 12,923 B·md5 `6fe5274e3c07b253a6621587ca0a8d7b`; `README.md` 7,193 B·md5 `e77a3239eb4de414cc13541cf6f001c9`; 1컷 `stage3/artifacts/clay_rena/rena_clay_1080p.png` 623,036 B·md5 `497f8793295efa87e36e350d92576ddf`(2회 렌더 일치), render_ms 192/183(2회차 183은 스모크 stdout 로그 기준; 회차 변동 있음, 직전 회차 189/183), texture_bytes 27,773,608, anim.mp4 51,152 B·md5 `6e9b15594f73fd30f4b3871174b21c7f`.
- **회귀**: `cd stage3 && bash regress.sh` → `DIFFSCENES` 없음, `BASELINE OK (4)`; 엔진 `stage3/src/**`·baseline·기존 자산 변경 0.

## 4. 레퍼런스 대조·한계

- 맞는 방향: 얼굴이 구형에서 벗어나 턱·하악이 좁아진 사람형 타원이 되었고, 헤어는 튜브 컬 덩어리 대신 매끄러운 보브 셸 + 스웁트 프린지로 정리(레퍼런스 3 보브 계열), 몸통은 슬림 torso와 어깨로 말려 들어가는 퍼프 소매로 분리된 관절 없이 실루엣이 이어짐.
- 한계: 정적 단일 메시·리그/모프 없음, 베이스컬러/러프니스 등 색상 텍스처 없음(임베드 노멀맵 2장만), 머리카락은 셸+릿지 수준으로 가닥 디테일 없음, 의상 주름·장식 단순, PBR clay는 roughness 무시. **사용자 시각 승인 대기**(승인 전 완료 표기 금지).

## 5. 변경 파일

- 수정: `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `stage3/assets/teaser/clay/README.md`, `stage3/assets/teaser/clay/build_meta.json`, `stage3/assets/teaser/clay/rena_clay.glb`, `docs/design/teaser-clay-round2.md`(상단 대체 안내 1줄).
- 신규: `docs/design/teaser-clay-round3.md`, `docs/review/teaser-clay-round3-2026-12-17.md`.
- 산출물(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`.
- 미변경: `stage3/src/**`·기존 baseline·기존 자산·`stage3/assets/teaser/body/**`·정호/다른 씬.
