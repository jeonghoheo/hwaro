# Teaser body B0 — MPFB2 CC0 neck-down full bodies (정호 172cm · 레나 157cm)

- 기준일: 2026-12-16
- 산출물: jeongho_body.glb, lena_body.glb
- 빌드: blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py (Blender 5.3.0 헤드리스, 외부 프로세스 0, 난수·시계 0)
- 소스: https://github.com/makehumancommunity/mpfb2 @ 232321450cb8f1090efb30dd70465c6749dc94d6 — 번들 에셋 데이터 CC0 1.0 (LICENSE.ASSETS.md), 애드온 코드는 실행하지 않음.

## 사용 데이터 파일 (전부 ignored 사본 stage3/run/teaser_body_src/mpfb2/src/mpfb/data/ 에서 읽음)

- src/mpfb/data/3dobjs/base.obj
- src/mpfb/data/targets/** (head targets, body targets listed per character)
- src/mpfb/data/mesh_metadata/basemesh_vertex_groups.json
- src/mpfb/data/rigs/standard/rig.default.json
- src/mpfb/data/rigs/standard/weights.default.json

## 캐릭터별 타깃

### jeongho (정호)

- 두부 타깃(헤드 세션과 동일): macrodetails/asian-male-young x0.80, macrodetails/caucasian-male-young x0.20, head/head-square x0.60, head/head-rectangular x0.10, chin/chin-bones-incr x0.70, eyes/l-eye-height3-incr x0.45, eyes/r-eye-height3-incr x0.45, eyes/l-eye-scale-incr x0.20, eyes/r-eye-scale-incr x0.20
- 전신 타깃(목 seam 보존 mask, 가중치 0..1): torso/measure-shoulder-dist-incr x1.00, arms/measure-upperarm-length-incr x0.17, arms/measure-lowerarm-length-incr x0.17
- 높이 보정: 목 절단면 피벗 수직 스케일 k=0.95502 (MPFB height 매크로는 발 피벗이라 헤드 정규화와 충돌하므로 사용하지 않음). 결과 발바닥~머리정수리 명목 신장 1.7200 m (목 절단면까지 GLB AABB 1.4761 m), 발바닥 y=0, 좌우 중심 x=0.000000 m, 정면 +Z(glTF Y-up).

### lena (레나)

- 두부 타깃(헤드 세션과 동일): macrodetails/asian-female-young x1.00, head/head-round x0.70, chin/chin-triangle x1.00, chin/chin-width-incr x0.85, eyes/l-eye-height2-incr x1.00, eyes/r-eye-height2-incr x1.00, eyes/l-eye-height3-incr x1.00, eyes/r-eye-height3-incr x1.00, eyes/l-eye-scale-incr x0.60, eyes/r-eye-scale-incr x0.60
- 전신 타깃(목 seam 보존 mask, 가중치 0..1): torso/measure-shoulder-dist-incr x1.00, torso/torso-scale-horiz-incr x0.55, legs/measure-upperleg-height-incr x0.45, arms/measure-upperarm-length-incr x0.65, arms/measure-lowerarm-length-incr x0.60
- 높이 보정: 목 절단면 피벗 수직 스케일 k=0.92973 (MPFB height 매크로는 발 피벗이라 헤드 정규화와 충돌하므로 사용하지 않음). 결과 발바닥~머리정수리 명목 신장 1.5700 m (목 절단면까지 GLB AABB 1.3359 m), 발바닥 y=0, 좌우 중심 x=0.000000 m, 정면 +Z(glTF Y-up).

## 정규화 · neck seam 계약 (헤드 세션 GLB와 맞물림)

- 공용 정규화: base.obj(dm, Y-up, +Z front)에서 eye-midpoint (cx,cy,cz)를 원점으로 빼고 scale_from_dm = 0.10876 m/dm을 곱함. 정호 헤드 세션과 동일(0.10876)이나 **레나 헤드 세션은 0.108745**(차이 0.000015, 0.014%)를 써서 본문 레나와 스케일이 0.014% 다르다 — 본문은 공용 0.10876을 적용하고 헤드 눈간격 기준 0.108745를 build_meta에 함께 기록했다(목 seam 중심 z 차이 약 0.5 mm: 본문 -0.09321 vs 헤드 ring -0.09269). 목 절단면은 헤드 세션과 같은 joint-neck + 0.06 dm 평면이며, 목 ring과 1-ring은 전신 타깃 변위를 0으로 보존하고 ring y를 절단면에 clamp.
- 헤드 GLB 배치: 헤드 로컬 좌표에 translation = (0, head_offset_y_m, 0) (x=0,z=0)을 적용하면 헤드 neck_cut_y_m이 본문 목 seam y와 일치함.

| 항목 | 정호 | 레나 |
|---|---|---|
| scale_from_dm | 0.10876 | 0.10876 |
| cut_plane_y (local, head frame) m | -0.1342 | -0.1317 |
| 본문 발바닥~seam y m | 1.4761 | 1.3359 |
| 헤드 GLB translation y m | 1.6103 | 1.4676 |
| 목 seam 중심 x m | 0.0000 | 0.0000 |
| 목 seam 중심 z m | -0.0992 | -0.0932 |
| 목 seam ring 정점 수 | 48 | 52 |
| 목 seam 둘레(본문 ring) m | 0.4021 | 0.3701 |
| 목 seam 둘레(헤드 ring) m | 0.4092 | 0.3573 |
| 목 seam 평균 반지름 m | 0.0611 | 0.0536 |

- 헤드 GLB 목 ring과 본문 ring은 정점 수가 정호 50 vs 48(위상 다름)·레나 52 vs 52다. 둘레 차이(정호 0.4021 vs 0.4092, 레나 0.3701 vs 0.3573)와 정호 ring 위상 차이의 원인은 헤드 세션 컷 규격(평면 위쪽 행 clamp)과 본문 규격(아래쪽 행 clamp)의 경계 행 처리 차이로 **추정**되며(대체 clamp 행 재측정은 미실시), 실제 헤드 GLB 조립·맞물림 검증은 이 트랙에서 하지 않았다. seam 평면 좌표·중심·반지름은 위 표와 build_meta.json에 기록했고, 헤드 GLB를 얹을 때 translation은 표 값을 기준으로 하되 조립 시 ring 정합 재확인이 필요하다.

## 실측 비례·치수 (계획 §4)

| 항목 | 정호 | 레나 | 합격 범위 |
|---|---|---|---|
| 명목 신장(발바닥~머리정수리) m | 1.7200 | 1.5700 | 정호 1.72±0.01 / 레나 1.57±0.01 |
| GLB AABB 높이(목 절단면까지) m | 1.4761 | 1.3359 | 명목 신장 - 헤드 절단 위 높이 |
| GLB min.y m | 0.00000 | 0.00000 | 0±0.002 |
| GLB x 중심 m | 0.000000 | 0.000000 | 0±0.002 |
| 두신비(명목 신장/헤드 face_h) | 7.239 | 7.149 | 7.1~7.5 |
| 어깨너비/머리폭 | 2.354 | 2.146 | 남 2.2~2.5 / 여 2.0~2.3 |
| 팔 길이 비(어깨관절~손끝/명목 신장) | 0.440 | 0.442 | 0.43~0.46 |
| 다리 길이 비(가랑이~발바닥/명목 신장) | 0.475 | 0.474 | 0.47~0.50 |
| 삼각형 수 | 18348 | 18204 | - |
| 정점 수(UV 분할 후) | 10146 | 10075 | - |
| 리그 관절 수 | 104 | 104 | >=20 + 손가락 |

- 측정 정의: 두신비는 헤드 세션 face_h_m(정호 0.2376, 레나 0.2196) 기준. 어깨너비는 표준 리그 joint-l-shoulder 큐브 중심 x의 2배, 머리폭은 절단면 위 두부 정점 bbox 폭. 팔 길이는 joint-l-shoulder -> joint-l-elbow -> joint-l-hand -> joint-l-finger-3-4 거리 합. 다리 길이는 가랑이(|x|<0.05 dm 중심선 최저 정점)에서 발바닥 min.y까지.

## 리그·스킨

- 표준 리그(rigs/standard/rig.default.json)의 신체 본 104개(얼굴 본 59개 제외): breast.L, breast.R, clavicle.L, clavicle.R, finger1-1.L, finger1-1.R, finger1-2.L, finger1-2.R, finger1-3.L, finger1-3.R, finger2-1.L, finger2-1.R, finger2-2.L, finger2-2.R, finger2-3.L, finger2-3.R, finger3-1.L, finger3-1.R, finger3-2.L, finger3-2.R, finger3-3.L, finger3-3.R, finger4-1.L, finger4-1.R, finger4-2.L, finger4-2.R, finger4-3.L, finger4-3.R, finger5-1.L, finger5-1.R, finger5-2.L, finger5-2.R, finger5-3.L, finger5-3.R, foot.L, foot.R, head, lowerarm01.L, lowerarm01.R, lowerarm02.L, lowerarm02.R, lowerleg01.L, lowerleg01.R, lowerleg02.L, lowerleg02.R, metacarpal1.L, metacarpal1.R, metacarpal2.L, metacarpal2.R, metacarpal3.L, metacarpal3.R, metacarpal4.L, metacarpal4.R, neck01, neck02, neck03, pelvis.L, pelvis.R, root, shoulder01.L, shoulder01.R, spine01, spine02, spine03, spine04, spine05, toe1-1.L, toe1-1.R, toe1-2.L, toe1-2.R, toe2-1.L, toe2-1.R, toe2-2.L, toe2-2.R, toe2-3.L, toe2-3.R, toe3-1.L, toe3-1.R, toe3-2.L, toe3-2.R, toe3-3.L, toe3-3.R, toe4-1.L, toe4-1.R, toe4-2.L, toe4-2.R, toe4-3.L, toe4-3.R, toe5-1.L, toe5-1.R, toe5-2.L, toe5-2.R, toe5-3.L, toe5-3.R, upperarm01.L, upperarm01.R, upperarm02.L, upperarm02.R, upperleg01.L, upperleg01.R, upperleg02.L, upperleg02.R, wrist.L, wrist.R
- 손가락 5지×3절(양손, finger1..5-1..3)+중수골 4(metacarpal1..4), 발가락 5지(양발, toe1..5-1..3), 팔/다리/척추/목 본 포함.
- 웨이트: weights.default.json에서 얼굴 본 제외 후 정점당 상위 4개만 남기고 재정규화(합 1). 실측 최대 영향 4, 최소 1, 정점 가중치 합 범위 [1.000000, 1.000000].
- 테스트 포즈 애니메이션 testpose(24 fps, 0~1.0 s): frame 0/24 rest, frame 12에서 팔꿈치 굽힘 1.57 rad (90°), 왼 무릎 굽힘 1.10 rad, 목·머리 yaw 합 0.60 rad + tilt 0.08 rad.
- 변형 검사 jeongho: 유한=true, 최대 정점 변위 0.6822 m (정점 1044, finger3-3.R:1.00). edge stretch [0.2452, 2.6247] — 1.5 초과 44/19315 엣지(0.23%), 0.5 미만 11. 삼각형 붕괴(면적<1e-12) 0, 면적비 [0.147, 2.607], 최소 면적비 부위 lowerarm01.L.
  - jeongho 최대: ratio=2.6247, rest=1.52 mm -> posed=3.99 mm, mid_hw=(-0.0391, 1.4761, -0.0658), A={neck02:0.44, spine01:0.22, neck01:0.22, head:0.13}, B={neck02:0.45, head:0.21, neck01:0.18, spine01:0.16}
  - jeongho 2위 최대: ratio=2.1411, rest=8.11 mm -> posed=17.37 mm, mid_hw=(-0.3974, 1.1786, -0.0641), A={lowerarm01.R:0.56, upperarm02.R:0.44}, B={lowerarm01.R:0.83, upperarm02.R:0.17}
  - jeongho 최소: ratio=0.2452, rest=11.09 mm -> posed=2.72 mm, mid_hw=(-0.4225, 1.1980, -0.1028), A={lowerarm01.R:0.55, upperarm02.R:0.45}, B={lowerarm01.R:0.84, upperarm02.R:0.16}
  - jeongho 2위 최소: ratio=0.2452, rest=11.09 mm -> posed=2.72 mm, mid_hw=(0.4225, 1.1980, -0.1028), A={lowerarm01.L:0.55, upperarm02.L:0.45}, B={lowerarm01.L:0.84, upperarm02.L:0.16}
- 변형 검사 lena: 유한=true, 최대 정점 변위 0.5838 m (정점 1011, finger3-3.R:1.00). edge stretch [0.1951, 2.3876] — 1.5 초과 67/19172 엣지(0.35%), 0.5 미만 13. 삼각형 붕괴(면적<1e-12) 0, 면적비 [0.127, 2.209], 최소 면적비 부위 lowerarm01.L.
  - lena 최대: ratio=2.3876, rest=2.24 mm -> posed=5.34 mm, mid_hw=(-0.0156, 1.3359, -0.0516), A={neck02:0.47, spine01:0.42, neck01:0.05, clavicle.R:0.05}, B={neck02:0.53, spine01:0.34, head:0.08, neck01:0.05}
  - lena 2위 최대: ratio=2.1390, rest=10.73 mm -> posed=22.95 mm, mid_hw=(-0.3677, 1.0426, -0.1270), A={upperarm02.R:0.74, lowerarm01.R:0.26}, B={lowerarm01.R:0.57, upperarm02.R:0.43}
  - lena 최소: ratio=0.1951, rest=8.64 mm -> posed=1.69 mm, mid_hw=(-0.4135, 1.0753, -0.0753), A={lowerarm01.R:0.51, upperarm02.R:0.49}, B={lowerarm01.R:0.78, upperarm02.R:0.22}
  - lena 2위 최소: ratio=0.1951, rest=8.64 mm -> posed=1.69 mm, mid_hw=(0.4135, 1.0753, -0.0753), A={lowerarm01.L:0.51, upperarm02.L:0.49}, B={lowerarm01.L:0.78, upperarm02.L:0.22}
- 포즈 변형 판정: 붕괴·찢김 없음(정상 LBS 압축·신장). 최대 stretch(정호 2.625 / 레나 2.388)는 (a) 목 절단면 ring 경계의 짧은 엣지(정호 1.52→3.99 mm, 레나 2.24→5.34 mm; neck02/spine01/neck01/head 혼합 웨이트, 열린 절단면 경계라 헤드 조립 시 덮임)와 (b) 팔꿈치 바깥쪽 lowerarm01/upperarm02 전환 엣지(정호 8.11→17.37 mm, 레나 10.73→22.95 mm)에서 발생. 최소 stretch(정호 0.245 / 레나 0.195)는 팔꿈치 안쪽 굽힘 압축(정호 11.09→2.72 mm, 레나 8.64→1.69 mm). 1.5 초과 엣지는 44/19315·67/19172(0.2~0.3%)로 팔꿈치·목 경계에 국소화. 삼각형 면적비 최소 0.147/0.127(팔꿈치 lowerarm01), 붕괴 삼각형 0. run/teaser_body_closeup_out 클로즈업(정호·레나 팔꿈치, 목 seam, 무릎) 시각 확인에서 표면 연속이며 구멍·찢김·관통 없음; 팔꿈치 안쪽 LBS 압축 주름과 목 경계의 미세 각짐만 보인다.

## GLB 계약·md5

- jeongho_body.glb: 844332 B, md5 e87d34fad0bad9459b57cc1b62e82ec4, tris=18348, verts=10146, joints=104, extensionsUsed/Required=0/0, buffers=1, images=1(임베드 PNG), samplers=1(9729), skins=1, animations=['testpose'], ok=true
- lena_body.glb: 841368 B, md5 5655e617758b0d23111b762c2455a685, tris=18204, verts=10075, joints=104, extensionsUsed/Required=0/0, buffers=1, images=1(임베드 PNG), samplers=1(9729), skins=1, animations=['testpose'], ok=true
- 빌드 2회 md5 동일은 stage3/smoke_teaser_body.sh가 run/teaser_body_smoke_build{1,2}에서 재빌드해 현재 assets/teaser/body와 비교한다.

## 재현·검증 명령

```bash
blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py
cd stage3 && bash smoke_teaser_body.sh
```

## 스모크 실행 기록 (실측 1회, 2026-12-16, Blender 5.3.0 headless / Apple Silicon)

- `cd stage3 && bash smoke_teaser_body.sh` → 마지막 줄 `TEASER BODY OK` (exit 0). wall_s=8(전체), render_wall_s=3(hwagent run-scene 2회; 실행마다 wall/ms 소폭 변동).
- 빌드 2회 md5 동일·현재 assets와 동일: jeongho e87d34fad0bad9459b57cc1b62e82ec4 (844332 B), lena 5655e617758b0d23111b762c2455a685 (841368 B).
- hwagent: 2회 렌더 8/8 프레임 md5 일치, 8컷 distinct, 8/8 치수 1920×1080, 픽셀 sanity 8/8, result status=done, render_ms=906/encode_ms=234/mp4_bytes=176888 (실행마다 ms는 소폭 변동).
- 프레임 md5: t0 06c08dc4dd510b466e26501634b8fa74, t1 06400d8c78a68c387f7e3c199fc4be4d, t2 f1371373ee923b1733f227b1014cb8bd, t3 2e7039cd066d6814464426d26fb6a0a9, t4 d10fa5cca33c5bcaf8316cf5c9d898b3, t5 981bbba6cb0446ea2e0d8a5a48e2b9b3, t6 8f7897e92b7dcee42d9b7520b2420a4d, t7 fafad02439e32bb76ca00d7ca483eba2.
- 산출물 복사: artifacts/teaser_body/{frame_0000..0007.png,result.json,summary.json}. js_log TEASER BODY jeongho/lena + 8 SHOT + 8 FRAME 라인, 샷 순서 jh_front, jh_threequarter, jh_side, lena_front, lena_threequarter, lena_side, hand_closeup, test_pose.

## 한계 (미검증)

- 헤드/얼굴/머리카락/복장 없음(B0 범위, 헤드 세션·B1 별도). 목 절단면 위는 제거됨.
- 스킨 텍스처는 임베드 PNG 계약용 최소 절차적 피부 톤(128x128)이며 해부 페인팅·미세 피부 디테일 없음.
- 실제 헤드 GLB와의 조립 렌더는 헤드 세션 산출물 소유라 이 트랙에서 검증하지 않음(배치 계약 수치만 기록).
- 테스트 포즈는 한 프레임(팔꿈치 90°·왼 무릎 1.10 rad·목 0.60 rad + tilt 0.08 rad)만 검증했다. 90° 팔꿈치 안쪽의 LBS 압축 주름(면적비 최소 0.147/0.127, edge 0.245/0.195)과 목 절단면 경계의 4~5 mm 국소 신장은 남아 있으며(찢김·구멍 0), 90° 초과 굴곡·완전 쪼그림·걷기/달리기 관통은 미검증.
- hwaro 프리뷰는 클레이 셰이딩 1920x1080 8컷이며 실제 피부·의상 최종 품질은 B1/사용자 판정 대기.
- MPFB2 height/muscle/weight 매크로 전체 조합 대신 헤드 세션 두부 타깃 + 선택 전신 타깃 + 목 seam 피벗 수직 스케일 보정을 사용(근거 수치는 build_meta.json).
