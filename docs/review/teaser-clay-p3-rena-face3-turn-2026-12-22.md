# 티저 클레이 P3 레나 FACE3 TURN — 2조인트 스킨·고개 회전 + 하이브리드 헤어 1라운드 시험 (2026-12-22)

- **목표·계약**: reviewer 초안(사용자 승인) 1라운드 시험. face3 베이스에 planner 확정안 A(단일 메시+스킨 2조인트 유지)를 적용: S1 애니메이션(2조인트 body/head, head_turn yaw 클립), S2 하이브리드 헤어(짧은 하단 띠 + 가닥 25 + fine 27 유지). 시각 판정은 하지 않으며 최종 상태는 **독립 reviewer 판정 대기**.
- **베이스**: `stage3/tools/blender/build_clay_p3_rena_face3.py`(GLB md5 `46c38f2b13361ae5c290b522cea80f6d`, 무수정).
- **신규 산출**: `tools/blender/build_clay_p3_rena_face3_turn.py`, `tools/measure_clay_p3_rena_face3_turn.mjs`, `scenes/teaser_clay_p3_rena_face3_turn.js`, `smoke_teaser_clay_p3_rena_face3_turn.sh`, `assets/teaser/clay_p3/rena_face3_turn/{rena_face3_turn.glb,build_meta.json,README.md}`, `run/measure_clay_p3_rena_face3_turn_base.out`, `run/measure_clay_p3_rena_face3_turn.out`, `artifacts/clay_p3/rena_face3_turn/`, `run/face3_turn_attempt_1/`(S1 보존), `run/face3_turn_final_run{1,2}.log`.

## S0. 백업 (cmp 전건 OK)

`stage3/run/backup_p3_rena_face3_v1/`: face3 빌더·measure·씬·스모크·build_meta 사본 + `md5.txt`(원본4·P2 r1/r2/r3·P3 A/B·loop1/loop2·face1/face2/face3 17개). 사본 5종 `cmp` 전건 OK, 불변 17/17 일치(`bad 0`).

## S1. 애니메이션 증명 (헤어 face3 그대로) — 빌드 `db07c052649f9b5247261780663facb5`

- `run/face3_turn_attempt_1/rena_face3_turn_S1.glb`(+build_meta_S1, 빌더 사본, build.log) 보존. checks 25/25, prims 15, tris 47,280.
- **리그**: armature `face3_turn_rig`, 조인트 `body`(루트, head (0,0.005,0)→tail (0,0.005,0.720))·`head`(child, head=pivot (0,0.005,0.720) Blender = glTF (0,0.720,-0.005)) 수직축 yaw. 단일 메시에 vertex group body/head, Armature modifier.
- **클립**: `head_turn`, 17키 0.25s 간격 LINEAR, θ(t)=18°·sin(2πt/4), duration 4.0s, 채널 1(head rotation), 스킨 1·조인트 2. (Blender 5.3 Action API 변경으로 빌더가 GLB JSON에 결정론적으로 클립을 주입; 키·보간·값은 명세와 동일.)
- **가중치**: w_head=1 — head, ear_left/right, eye_sclera/iris/pupil, lid, brow, lips(hair_cap 포함), fine 00~10, earring(studs); w_head=0 — neck, collar(cowl_inner_roll/scarf_cowl/scarf_shoulder), coat_body, coat_arm_l/r; hair_curtain = 1−sstep(0.72,0.95,t) (정점별 커튼 t); 가닥(hair_lock_*, hair_fine 11~26) = 1−sstep(0.72,0.95,s) (s 진행도). measure `skinHeadW`: head/ears/eyes/lid/brow/lips/earring w=1..1, neck/collar/coat w=0..0, hair_cap·hair_fine w 0..1, weightSumBad=0.

| S1 게이트 | 실측 | 판정 |
|---|---|---|
| 빌드 exit 0 / prims 15 | ok, prim gate 15 pairs | 통과 |
| 비헤어 13 primPosMd5 face3 동일 | 전 15 prim 동일(헤어도 동일) | 통과 |
| restSkinResidualMax ≤1e-6 | **2.09e-8** | 통과 |
| 클립 계약 | clips=1, head_turn, duration 4.0, keys 17(0.25 간격), interp LINEAR, channels=1, target head rotation, skins=1, joints body,head | 통과 |
| t별 yaw (GLB 채널 실측: yaw=2·atan2(qy,qw)) | t=0 **0°**, t=1 **+18.0°**, t=2 0°, t=3 **−18.0°**, maxYawErr 0.0000°, qNormMin 1.0 | 통과 |

## S2. 하이브리드 헤어 (planner 수치 그대로)

- 상부 시트 TSPLIT 0.72 유지. 하단 10띠: t 0.72→**0.82** 종료, taper **0.55** (sstep t 0.74→0.82), gap sstep(0.72,0.84,t)로 끝 1.48°.
- 가닥 **25개**(`hair_lock_00..24`): 짝수 띠 2개(u=−0.5,+0.5)·홀수 띠 3개(u=−0.62,0,+0.62), 총 10+15=25. P0=띠 끝 z−6mm, P1=바깥 +6mm, P2~P4=몸 유도(r_coat(az,z,COAT_SY 0.64) 표면 + 오프셋 6→10→14mm, 방사 웨이브 10mm·sin(2π·1.25s+0.7k)·sstep(0.15,0.40,s), 끝 z=0.425+0.030·side_f+0.024·sin(az·2.3+25°)+0.045·sin(1.9·band+0.9)). 5점 Catmull-Rom.
- 단면: 원형 radial=8, 반경 9.5→3.2mm rounded cap(swept_tube 재사용). **편차 1건**: `samples_per_seg` 4→**6** — planner radial=8·samples4면 가닥 tris=6,800로 게이트 `lock_tris>9000` 미달(모순)이어서 샘플만 6으로 올림 → `lockTris=10,000` (>9000) · 점 수는 5점 Catmull-Rom 유지.
- fine 27 유지: 흐름(fine 11~20) t≤0.76 절단(6점), 끝 플라이(fine 21~26)는 가닥 #1,#5,#9,#13,#17,#21의 끝 중심선 마지막 구간에 재앵커.
- 검사식: `hair_cap_sheet_only_ok`를 `hair_hybrid_ok`로 교체(구 검사는 가닥을 금지해 하이브리드에서 실패하는 것이 정상이므로 교체; checks 키 수 25 유지). `anim_contract_ok`가 `no_skins_anims` 대체.
- `lock_root_gap_max` 정의: 가닥 뿌리 구(중심 P0=띠 끝 z−6mm, 반경 9.5mm)와 가장 가까운 hair_curtain 정점의 **표면 간격** max(0, min_dist(P0,curtain verts) − 9.5mm)의 25가닥 최대 → **0.0** (뿌리 구가 띠 끝과 겹침, ≤0.003 통과). meta `hair_hybrid`에 기록.

### S2 최종 빌드 · 게이트

- GLB `assets/teaser/clay_p3/rena_face3_turn/rena_face3_turn.glb` md5 **`1b36231f5b16b28ccf28a8d86e991897`** (7,856,448 B), 최종 파라미터 빌드 2회 md5 동일(`run/face3_turn_final_run{1,2}.log`), checks 25/25, prim gate 15 pairs, verts 41,930, **tris 56,680 ≤70,000**, p3_round=face3_turn.
- 빌드 횟수: S1 증명 1회 + S2 구현 빌드(빌더 체크 구현 버그 2회 실패 후 성공·보존) + 최종 확정 2회. **수치 파라미터 조정 0회**(planner 수치 그대로).

| S2 게이트 | baseline face3 | turn | 판정 |
|---|---|---|---|
| hair_hybrid_ok | sheets 2 / locks 0 | **sheets=2, locks=25, grvParts=27, namesOk=true, fine=27, lockTris=10000, lockRootGapMax=0.0, totalTris=56680** | 통과 |
| 비헤어 13 primPosMd5 | — | sameCount 13 (head..coat) / changed=[hair_cap,hair_fine] | 통과 |
| 상부 시트 t≤0.72 | — | changedBandVerts=2910, yMaxChanged=0.632, vertsAboveChanged=5712, **missingAbove=0 (max|Δ|=0)** | 통과 |
| eyeOpening / irisRimW / irisW | 0.0217 / 0.0316 / 0.0259 | 0.0217 / 0.0316 / 0.0259 | 통과 |
| normalScaleGate / effP50Tilt | head 0.650 / 9.57° | head 0.650 / 9.57° | 통과 |
| paletteHex | eye_pupil #969696, 타 불변 | 동일 | 통과 |
| 몸/얼굴 지표(proportion·mouth·ear·neck·nose·grain·structure) | — | baseline과 exact (diff는 hair/노드/tris뿐) | 통과 |
| skin weights | — | restSkinResidualMax 2.08e-8, weightSumBad 0, hair_cap·hair_fine 0..1 | 통과 |

## 프리뷰 1팩 (스모크 2회 확정)

- 씬 `scenes/teaser_clay_p3_rena_face3_turn.js`: face3 씬의 카메라(FOV 26·D/EYE/LOOK)·LIGHT·GRADE·clay 동일, 자산 turn GLB, 8프레임 = 4 클로즈업 뷰(t=0) + head_turn 회전 프레임 turn_t0..t3(time 0,1,2,3), `model.pose(time,"head_turn")` 사용.
- 스모크 `smoke_teaser_clay_p3_rena_face3_turn.sh`: 1차(`run/smoke_clay_p3_rena_face3_turn_1.out`, PENDING→md5 취득; 초기 1회는 8뷰 distinct 기대가 yaw 0 중복(t0/t2=rest) 때문에 실패→ turn 전용 6 distinct + t0/t2==rest·t1≠rest 검사로 수정) → FIXED_MD5 8값 실측 채움 → 2차(`run/smoke_clay_p3_rena_face3_turn_2.out`) exit 0, 마지막 줄 **`CLAY P3 RENA FACE3 TURN SMOKE OK`**, 8프레임 2회 렌더 md5 일치·FIXED 일치, 1920×1080, `render_ms=1413/1455 texture_bytes=44362408≤134217728`, 원본4·P2 3종·P3 A/B·loop1/loop2·face1/face2/face3 md5 불변.
- **회전 반영 실증**: turn_t0·turn_t2 PNG md5 = faceFront(rest)와 동일(yaw 0 at t=0,2), turn_t1(+18°)·turn_t3(−18°)는 rest와 상이 → 엔진 pose 스키닝이 실제 렌더에 반영됨.

| # | shot | time | 파일(`.../stage3/artifacts/clay_p3/rena_face3_turn/`) | md5 | bytes |
|---|---|---|---|---|---|
| 0 | faceFront | 0 | `front_1080p.png` | `00d4f65f0142246574d48d27080dd7d7` | 913,606 |
| 1 | face34 | 0 | `view34_1080p.png` | `902d5ff0d8214f1d45260b873d9f4011` | 950,972 |
| 2 | faceSide | 0 | `side_1080p.png` | `301d94deb7802bcfba9b983ede3395bf` | 947,689 |
| 3 | faceFrontLower | 0 | `back_1080p.png` | `489fa4c96efce5d41308ded6a4556329` | 1,167,481 |
| 4 | turn_t0 | 0 | `turn_t0_1080p.png` | `00d4f65f0142246574d48d27080dd7d7` | 913,606 |
| 5 | turn_t1 | 1 | `turn_t1_1080p.png` | `533fcd09940fbf2c1dfe0f2fe9653872` | 921,884 |
| 6 | turn_t2 | 2 | `turn_t2_1080p.png` | `00d4f65f0142246574d48d27080dd7d7` | 913,606 |
| 7 | turn_t3 | 3 | `turn_t3_1080p.png` | `a49aa0f266f9b58b72ab8c39625cc331` | 922,319 |

## 판정

| 항목 | 판정 |
|---|---|
| S0 백업 / S1 애니 증명 / S2 하이브리드 헤어·얼굴 유지 / 스모크 프리뷰 | **통과** (기술 게이트) |
| 시각 판정(하이브리드 헤어 형태·고개 회전 시 어색함/분리 여부) | **미판정 — 독립 reviewer 판정 대기** |
| 최종 상태 | **독립 reviewer 판정 대기** (채택·B안 전환 표기 아님) |

## 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_face3_turn.py   # 최종 2회 md5 동일 1b36231f…
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face3_turn.mjs face3 > run/measure_clay_p3_rena_face3_turn_base.out
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face3_turn.mjs turn > run/measure_clay_p3_rena_face3_turn.out
bash smoke_teaser_clay_p3_rena_face3_turn.sh   # CLAY P3 RENA FACE3 TURN SMOKE OK
md5 -q assets/teaser/clay_p3/rena_face3_turn/rena_face3_turn.glb
```

## 판정 (독립 블라인드 reviewer, 2026-12-22) — 메인 기록

- 절차: turn PNG와 face3 PNG를 중립 폴더(hairturn_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장 비교 + 회전 프레임 2장(turnframes)을 열람 판정했다. 매핑(secret): set1 = turn(1b36231f), set2 = face3(46c38f2b). 메인은 스모크 재실행 CLAY P3 RENA FACE3 TURN SMOKE OK, GLB md5 불변, 애니 yaw t1 +18°/t3 −18°, 스킨 잔차 2.077e-8, 비헤어 13 prim 동일, stage3/src diff 0을 직접 재검증했다.
- 블라인드 결과:

| 기준 | turn(set1) | face3(set2) | 근거 |
|---|---|---|---|
| H1 몸 밀착 | false | false | turn front·view34에서 가닥이 옆으로 뻗어 떠 있음 |
| H2 웨이브·끝 | false | false | turn back(lower)에서 직선 막대·사각 절단면; face3도 납작한 시트 끝 잔존 |
| F1 얼굴 유지 | true | true | 열린 눈·동공 대비·눈썹·미소 유지 |
| R1 회전 frame_a | false | — | 귀 위 들뜬 선, 오른쪽 하단 길게 튀어나온 가는 선 |
| R1 회전 frame_b | false | — | 왼쪽 하단 고립된 가는 곡선, 가닥 사이 틈 |

- 회귀: 머리 하단 외 차이 없음. 비교: face3 우세·구분 가능 — 하이브리드 가닥이 face3 시트 끝보다 나쁘게 판정됐다.
- 메인 결정: 초안 중단 조건(몸 밀착·웨이브·기존 얼굴 유지 중 하나라도 미달 시 중단)에 따라 **1라운드 시험을 실패로 종료하고 turn 후보를 채택하지 않는다.** face3 GLB 46c38f2b…가 그대로 최종 후보로 남는다.
- 기술 성과 분리: 애니메이션 계약 자체는 수치·엔진 재생으로 증명됐다(스킨 2조인트, head_turn 4.0s, yaw ±18.0°, restSkinResidualMax 2.077e-8, t1/t3 렌더 상이). 그러나 회전 프레임 시각 결함과 하이브리드 헤어 실패로 이 GLB를 채택할 수는 없다. 애니만 face3 헤어와 분리해 재시험하는 것은 별도 승인 사항이며, 본 라운드에서는 하지 않았다.
- 상태: **시험 중단·후보 기각 · 사용자 결정 대기** (완료·채택 아님).
