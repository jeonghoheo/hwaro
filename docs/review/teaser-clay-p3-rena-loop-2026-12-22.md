# 티저 클레이 P3 레나 프로토타입 개선 루프 loop1 검수 — 헤어 하단 띠 끝단 표적 수정 (2026-12-22)

- **범위**: 사용자 승인 개선 루프(최대 3라운드)의 **round 1 = loop1**. 라운드 B의 유일한 잔여 미달 요소 "헤어 하단 띠 끝단(뻣뻣한 사각 탭)"만 표적 수정.
- **판정 성격**: 이 문서는 **수치·기술 게이트만** 기록한다. 시각 판정·채택 판정은 하지 않으며, 최종 상태는 **독립 reviewer 판정 대기**다.
- **기준**: 라운드 B GLB `assets/teaser/clay_p3/rena_proto_b/rena_proto_b.glb` md5 `e48ab41daaea9bfff71e8f42ebe6080c` (보존, 무수정).

## 1. 작업 계약 (loop1)

- 빌더는 B 빌더 복사본에서 **헤어 커튼 하단 관련 구간만** 수정: `hair_curtain_pt`·`hair_curtain_mesh`·`fine_specs`·관련 상수/메타. 통합 코·캡/커튼 헤어·단일판 귀·무채색·S웨이브 0.020+0.009·`HAIR_TSPLIT 0.72`·`HAIR_BANDS 10` 유지. 두꺼운 락 튜브 없음.
- P2/P3 A/B 빌더·씬·스모크·측정·에셋·원본·`stage3/src/**` 무수정. 비공개 사진 미열람. 커밋·푸시 없음.
- 수치 빌드는 **총 3회** 사용(상한 3회 소진, 최종 빌드에서 게이트 통과):
  1. `bb9c32c9c73e…` (초기 T1~T4/T6)
  2. `d9246ae14fc58f1c55659efac902d7e1` (z_end 0.505/0.030/0.024, CURL 0.052, 스캘럽 0.015)
  3. **`85b45c21ee2cae5da008548f5b021ad2`** (최종: 테이퍼 t 0.78→0.94·계수 0.18, 끝 두께 수렴 0.94, 컬럼-u 스캘럽, 잔가닥 밴드 동기) — **채택 빌드**, 추가 빌드 없음.
- loop1 프리뷰 스모크 1팩만 실행(아래 §7). Round C·2차 루프 프리뷰 수정 없음.

## 2. 산출물

| 항목 | 경로 | md5 / 비고 |
|---|---|---|
| 빌더 | `stage3/tools/blender/build_clay_p3_rena_loop1.py` | B 빌더 `685cb778…` 무수정 확인 |
| GLB | `stage3/assets/teaser/clay_p3/rena_loop1/rena_loop1.glb` | `85b45c21ee2cae5da008548f5b021ad2` (6,685,840 B) |
| 메타 | `stage3/assets/teaser/clay_p3/rena_loop1/build_meta.json` | `p3_round: loop1`, prim gate 15 pairs OK |
| 씬 | `stage3/scenes/teaser_clay_p3_rena_loop1.js` | B 씬 복사, GLB 경로만 loop1, 카메라/라이트/GRADE 4뷰 동결 |
| 스모크 | `stage3/smoke_teaser_clay_p3_rena_loop1.sh` | B 스모크 복사, B/A/원본 md5 불변+P3 loop1 게이트 |
| 측정 | `stage3/tools/measure_clay_p3_rena_loop1.mjs` | `b` 인자=B 기준, 기본=loop1 |
| 측정 출력 | `stage3/run/measure_clay_p3_rena_loop_baseline.out` / `stage3/run/measure_clay_p3_rena_loop1.out` | 동일 코드 |
| 프리뷰 | `stage3/artifacts/clay_p3/rena_loop1/` | §7 |
| 백업(B) | `stage3/run/backup_p3_rena_b_v1/` | loop1 착수 전 B 1:1 백업 |

## 3. 측정 정의 (슬라이스·띠 그룹핑·유효성 assert)

- **G4 슬라이스(평면 단면)**: 헤어 프림(`hair_cap`)을 수평면 `y=ymid`로 자른 삼각형-평면 교차 구간을 0.1° az 점유로 채운다. `ymid` 0.43~0.72(0.002 스텝) 스캔, 유효 슬라이스 = `runs≥8`, `realGaps≥7`, `minGap>0.2°`, `maxRun<25°`, `coveredFrac<0.95`. 유효 중 `runs` 최대→`minGap` 최대 선택. `maxRun<25°`가 **상부 단일 시트(폭 144°) 비혼입 = split-only 단면** assert다. B `ymid=0.520`, loop1 `ymid=0.534`.
- **띠 그룹핑**: 커튼 az 범위(측정치 −162°..−18°, 144°)를 10등분한 14.4° 슬롯 = 띠 k. 좌표 중복(노멀 분할로 GLB가 정점을 쪼갬)을 1e-5 m로 제거한 고유 정점 사용.
- **T1 팁 폭비**: `w_split` = 띠의 최대 az 폭(분할 행 t=0.72, 14.4°), `w_tip` = 띠 최하단 0.036 m 창(스캘럽 ±0.015 + 행 기울기 커버)의 az 폭. 비 = `w_tip/w_split`.
- **T2 끝 높이 편차**: 띠별 최저 y의 max−min. 스캘럽 = 최하단 0.030 m에서 0.5° bin별 최저 y의 선형 디트렌드 잔차 반폭.
- **T3 내측 컬**: `r_split` = 띠 중심 az선(±1.7°)의 최대 반경 평균(분할·벤드 포화 반경), `r_bottom` = 같은 중심선 최하단 12 mm의 평균 반경. 차 = `r_bottom − r_split`.
- **T4 팁 두께**: 최하단 8 mm에서 외/내층 정점을 (y, az) 시그니처로 쌍지어 반경차 평균.
- **클리핑**: 띠 정점과 코트·카라 정점군 최근접 거리(≥2 mm = 클립 없음).
- **T6 잔가닥 밀착**: `hair_fine` 고유 정점→`hair_cap` 고유 정점 최근접 거리(메시 격자 간격 포함 근사, ≤25 mm = 고리 없음).
- **참고**: 라운드 B 기준 리터럴(체크포인트 고정값)은 초기 측정 블록의 출력이다. 그 블록은 B에서 리터럴을 그대로 재현하지만(`run/measure_clay_p3_rena_loop_baseline.out`), 스태거·테이퍼가 들어간 loop1에서는 분할 슬라이스가 띠 조각 12개로 쪼개져(평균 분할폭 3.5°, 상단 0.555 위 띠 미포함) 지표가 무의미해진다(loop1에서 T1 0.999·T2 0.079·T3 −0.0101로 오측). 따라서 위 정의로 슬라이스·띠 그룹핑을 확정하고, **B 리터럴 게이트는 그대로 유지**한 채 B도 같은 코드로 재측정해 상대 게이트를 함께 비교했다. 두 기준 모두 loop1이 통과한다(§5).

## 4. 파라미터 변경 (B → loop1, 헤어 하단만)

| 항목 | B | loop1 |
|---|---|---|
| T1 팁 테이퍼 | 없음(띠 사각) | `TIP_WIDTH_FACTOR 0.18`, `sstep(t 0.78→0.94)`로 띠 중심 수렴(끝 6%는 최소폭 유지) |
| T2 길이 스태거 | `zextra_b = ±0.020` | `zextra_b = ±0.045` (진폭 0.045) |
| T2 스캘럽 | 없음 | `0.015·sin(π·u + 1.1b)` (띠 컬럼 파라미터 u 기준, 띠별 위상) |
| z_end 기준 | `0.455 + 0.055·side_f + 0.010·sin` | `0.505 + 0.030·side_f + 0.024·sin` (실측 최저 0.446 ≥ ~0.42) |
| T3 내측 드레이프 | t 0.80 이후 최대 반경 포화 | `−0.052·sstep(0.80→1.0)^1.25` (t>0.80 컬) |
| T4 끝 두께 | `0.015(1−0.80·sstep(0.72→1)) + 0.0016 = 0.0046` | `0.015(1−0.84·sstep(0.72→0.94)) + 0.0004 = 0.0028` |
| 띠 격자 | 5열 | 6열(스캘럽 샘플링) |
| T6 잔가닥 | 25가닥, 밴드 중심 아닌 고정 az, 띠 zextra/위상 미반영 | **27가닥**(흐름 10 + 끝날림 6 + 이마 3 + 관자 8), 흐름·끝날림은 띠 중심 az + `cur_pt_band`로 띠별 phase/zextra/스캘럽 동기 |

유지: 통합 코, 캡/커튼 이음, 단일판 귀, 무채색 팔레트, S웨이브 0.020+0.009, TSPLIT 0.72, BANDS 10, `HAIR_GAP_DEG 1.6`, 코트/카라/눈/입/머리/목 전부.

## 5. 수치 게이트 (B 기준 vs loop1, 동일 측정 코드)

### 5.1 G4 슬라이스·구조

| 지표 | B 리터럴(체크포인트) | B 재측정(v8) | **loop1** | 게이트 | 판정 |
|---|---|---|---|---|---|
| 슬라이스 | y[0.50,0.52] | ymid=0.520 | ymid=0.534 | — | — |
| bandsDetected | 9 | 10 | **10** | ≥8 | 통과 |
| realGaps | 8 | 9 | **9** | ≥7 | 통과 |
| minGapDeg | 0.80 | 0.60 | **0.70** | >0.2 | 통과 |
| maxRunDeg | 13.90 | 14.10 | 13.80 | <25(split-only) | 통과 |
| coveredFrac | 0.762 | 0.789 | 0.359 | <0.95 | 통과 |
| sliceValid(splitOnly,noSheetMixed) | true | true | **true** | true | 통과 |
| thickLockParts | 0 | 0 | **0** | 0 | 통과 |
| fineStrands | 25 | 25 | **27** | ≥25 | 통과 |
| cap grooves retained | true(0.0064 m, 4 peaks) | true | **true(0.0064 m, 4 peaks)** | 유지 | 통과 |

### 5.2 개선 게이트 (B 대비)

| # | 지표 | B 리터럴 | 게이트(리터럴 기준) | B 재측정(v8) | 게이트(v8 기준) | **loop1(v8)** | 판정 |
|---|---|---|---|---|---|---|---|
| ① | T1 평균 팁폭비 | 1.264 | ≤0.632 | 0.900 | ≤0.450 | **0.351** | 통과 (0.39×B) |
| ② | T2 띠 끝 높이 편차 | 0.0771 m | ≥0.1157 m | 0.0810 m | ≥0.1215 m | **0.1228 m** | 통과 (1.52×B) |
| ③ | T3 `r_bottom−r_split` | −0.0015 m | ≤−0.0165 m | −0.0259 m | ≤−0.0409 m | **−0.0734 m** | 통과 (B보다 0.0475 m 작음) |

- loop1 T1 per-band ratio: `[0.160, 0.308, 0.525, 0.207, 0.160, 0.580, 0.259, 0.306, 0.757, 0.244]` (max 0.757, mean 0.351; meanWsplit 14.40°, meanWtip 5.047°). 일부 띠의 max 0.757은 최단 띠(스캘럽 창 포함) 때문이며 평균 게이트는 통과.
- loop1 T2 띠별 최저 y: `[0.482,0.514,0.530,0.446,0.451,0.525,0.492,0.481,0.569,0.561]` → 편차 0.1228 m, 최저 0.446 m(≥~0.42 유지), 최고 0.569 m. 스캘럽 반폭 mean 0.0135 m, max 0.0156 m (파라미터 진폭 0.015, 계약 0.008~0.015; max는 기저 곡률 포함).
- loop1 T3: r_split 0.2926 m, r_bottom 0.2192 m, 차 −0.0734 m (B −0.0259 m).
- **T4 팁 두께**: B 0.0046 m → **loop1 mean 0.0027 m** (min 0.0022 / max 0.0033, 계약 0.0025~0.0030; min은 두께 변조 ±20% 때문). 통과.
- **클리핑**: loop1 minDistToCoat 0.038 m, minDistToCollar 0.031 m, <2 mm 0개 → `clipFree=true` (B 0.0421/0.0774). 코트/카라 클립 없음.
- **T6 잔가닥**: fineStrands 27, 고유 정점 3846, y 범위 [0.468,1.032](새 띠 끝 0.446~0.569와 정합), 표면 최근접 거리 mean 0.005 m / max 0.022 m ≤0.025 → `hugOK=true` (템플 철사 고리 재발 없음).

### 5.3 비헤어 회귀 (B 대비)

- `measure ... b`(B)와 loop1 출력에서 헤어·파일 라인을 제외한 전체 diff = **헤더 라운드 라벨, bust bbox z min(−0.3053→−0.3057), totalTris 46016→47280**(헤어 열·가닥 증가분) 3건뿐. 나머지 전 항목 동일: faceW/coatW 0.434, eyeW/faceW 0.204, eyeH 0.0399, ear 돌출 0.0133, ear gap −0.0169, neck exposed 0.0398(diam 0.1292), nose continuous true / maxStep2mm 0.00262, mouthW/faceW 0.265, 소재 15/이미지 2/텍스처 2, 중립 그레이 178..200.

## 6. 한계·주의

- loop1은 **수치 게이트만** 확인했다. 띠 끝의 자연스러운 가늘이 실물 관찰과 맞는지, 스태거가 시각적으로 과하지 않은지 등은 **독립 reviewer·사용자 시각 판정 대기**다.
- T2 편차 게이트는 v8 기준 0.1228 vs 0.1215로 여유 1.3 mm로 작다(리터럴 기준으로는 0.1228 vs 0.1157, 여유 7 mm). 빌드 상한 3회를 소진해 추가 조정은 하지 않았고, 수치를 그대로 보고한다.
- T1 maxRatio 0.757(최단 띠)과 T4 min 0.0022(두께 변조)는 게이트 밖 참고치로 남긴다.

## 7. 4뷰 프리뷰·스모크 (loop1, 1920×1080)

### 7.1 4뷰 PNG (1920×1080, `stage3/artifacts/clay_p3/rena_loop1/`)

| 뷰 | 경로 | md5 | bytes |
|---|---|---|---|
| front | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_loop1/front_1080p.png` | `18f2a22820420eafa6f2d1baa6aa6852` | 815,951 |
| 34 | `.../rena_loop1/view34_1080p.png` | `6d754c16114fce461ccdbb708d4283dd` | 763,019 |
| side | `.../rena_loop1/side_1080p.png` | `33994d5640540a3b84423dec73226057` | 486,048 |
| back | `.../rena_loop1/back_1080p.png` | `eb3d02b0d6c21ee8696af49920979ca3` | 694,426 |

### 7.2 스모크 (`bash smoke_teaser_clay_p3_rena_loop1.sh`)

- 1차 실행(`run/smoke_clay_p3_rena_loop1_1.out`): exit 0, 마지막 줄 **`CLAY P3 RENA LOOP1 SMOKE OK`**, FIXED_MD5는 PENDING 상태로 렌더 md5 취득.
- FIXED_MD5 4값을 위 md5로 채운 뒤 2차 실행(`run/smoke_clay_p3_rena_loop1_2.out`): exit 0, 마지막 줄 **`CLAY P3 RENA LOOP1 SMOKE OK`**, 4뷰 2회 렌더 md5 일치 + FIXED_MD5 일치, 1920×1080, 4뷰 구분.
- 게이트: 원본4·P2 r1/r2/r3·P3 A(`4dd69ae9…`)·P3 B(`e48ab41d…`) md5 불변, P3 loop1 GLB `85b45c21…` — loop1 prim gate 15 pairs meta==GLB, meta `loop1`/neutral_palette/2 images/2 textures, scene kit-only·deterministic·4뷰, js_log 계약, `render_ms=667/653 texture_bytes=44362408 cap=134217728`(프로토 단독 로그, 동등성 게이트 아님, 그림자 없음).
- 프리뷰 1팩만 실행했고 PNG 시각 판정은 하지 않는다.

## 8. 판정

| 항목 | 판정 |
|---|---|
| T1~T4·T6·G4·클리핑·비헤어 회귀 수치 게이트 | **통과** (§5) |
| 시각 판정(형태·자연스러움·개선폭) | **미판정 — 독립 reviewer 판정 대기** |
| 최종 상태 | **독립 reviewer 판정 대기** (완료·채택 표기 아님) |

## 9. 검증 명령

```sh
cd stage3
node tools/measure_clay_p3_rena_loop1.mjs b > run/measure_clay_p3_rena_loop_baseline.out
node tools/measure_clay_p3_rena_loop1.mjs > run/measure_clay_p3_rena_loop1.out
bash smoke_teaser_clay_p3_rena_loop1.sh   # 마지막 줄 CLAY P3 RENA LOOP1 SMOKE OK
md5 -q assets/teaser/clay_p3/rena_loop1/rena_loop1.glb
```

## 8. loop1 독립 블라인드 판정 (reviewer, 2026-12-22) — 메인 기록

- 절차: loop1 PNG와 B PNG를 중립 폴더(set1/set2, 뷰별 동일 명칭)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다. worker 수치·자기평가·이전 판정은 전달하지 않았다. 매핑(secret): set1 = Round B, set2 = loop1.
- 기술 게이트(메인 재검증): 스모크 재실행 CLAY P3 RENA LOOP1 SMOKE OK, GLB md5 85b45c21ee2cae5da008548f5b021ad2, 비헤어 지표 전부 B와 동일, hairTail 상대 개선(T1 평균 팁폭비 0.351, T2 끝높이 스프레드 0.1228m, T3 r차 -0.0734m).
- 블라인드 결과(항목2 하위 4기준):

| 기준 | B(set1) | loop1(set2) | 근거 |
|---|---|---|---|
| 2a taper | false | **true** | loop1 back에서 가닥 폭이 끝으로 갈수록 감소; B는 사각 절단면 |
| 2b stagger | false | **true** | loop1 back 중앙과 양옆 끝 높이 다름; B는 거의 일렬 |
| 2c 몸쪽 낙하 | false | false | loop1 side에서 안쪽으로 꺾이나 등과 크게 이격; B는 날개처럼 돌출 |
| 2d 느슨한 웨이브 | false | false | loop1 back·side 날카로운 고드름형 끝; B는 뻣뻣한 사각 탭 |

- 나머지 항목(비례·목, 귀, 코, 표정, 무채색)은 양 세트 모두 통과 — 회귀 없음.
- 비교 소견: loop1(set2) 우세. 단 양쪽 모두 어깨 부근에서 끝나며 가슴까지 내려오는 긴 머리로 읽히지 않음 (loop1에서 z_end 기준이 올라 끝이 짧아진 것도 원인).
- 루프 규칙 적용: boolean 전환 +2회(진행 있음)로 정체 아님 → loop2 진행. 잔여 표적은 2c·2d 및 길이 인상. 같은 하위 기준이 loop2에서도 미달이면 동일 접근 3차 시도 금지, 중단하고 대안 접근을 제안한다.
- 상태: **독립 reviewer 판정 기록 완료 · 사용자 시각 승인 대기** (완료·채택 아님).


## 9. 개선 루프 loop2 — 조건부 2라운드 (2026-12-22) — 수치 선검증 미통과·중단

- **대상**: loop1 잔여 결함 2건 — (2c) 끝의 과도한 안쪽 컬(갈고리), (2d) 날카로운 고드름형 끝 + 길이 인상(가슴 길이 미달). §8 판정은 보존하며, 이 절은 loop2 시도 기록이다.
- **백업(순서 0)**: `stage3/run/backup_p3_rena_loop1_v1/`에 loop1 빌더·measure·씬·스모크·build_meta·루프 문서 사본 + `md5.txt`(원본4·P3 A·P3 B·loop1 GLB). 사본 6종 md5 1:1 대조 완료(`BACKUP_LOOP1_VERIFY_DONE`). loop1 원본 파일·GLB·P3 A/B·원본4는 loop2 작업 후에도 md5 불변.
- **신규 파일**: `stage3/tools/blender/build_clay_p3_rena_loop2.py`, `stage3/tools/measure_clay_p3_rena_loop2.mjs`(loop1 hairTail 코드 동일 정의·기준선은 `measure_clay_p3_rena_loop_baseline.out` 재사용), `stage3/scenes/teaser_clay_p3_rena_loop2.js`, `stage3/smoke_teaser_clay_p3_rena_loop2.sh`, `stage3/assets/teaser/clay_p3/rena_loop2/{rena_loop2.glb,build_meta.json,README.md}`, `stage3/run/measure_clay_p3_rena_loop2.out`.

### 9.1 loop2에서 바꾼 헤어 하단 파라미터 (S1~S5 선택값)

| # | 항목 | 선택값 | loop1 |
|---|---|---|---|
| S1 | 팁 테이퍼 폭 계수 | `TIP_WIDTH_FACTOR 0.45` | 0.18 |
| S1 | 수렴 방식 | **끝 거리 기준**: 끝 24 mm까지 0.45 일정 폭, 끝 24→38 mm에서 sstep으로 완전 폭 복귀(끝에 점 없음·수렴을 더 이르게·완만하게) | t 0.78→0.94 sstep |
| S1 | 컬럼 스캘럽 | `0.006·sin(πu+1.1b)` | 0.015 |
| S2 | 내측 컬 | `CURL_DEPTH 0.030`, `sstep(0.72→1.0)^1.5` 전 구간 완만(최대 반경 포화 후 갈고리 없음) | 0.052, t>0.80 후크 |
| S3 | 길이 | z_end 기준 `0.505→0.417`, `+0.030·side_f+0.024·sin`, zextra `±0.045` 유지(위상 0.4→0.9) | 0.505 기준 |
| S4 | 끝단 길이 파동 | `0.002·sin(2π·1.5t+0.9u+1.1b)·sstep(0.78→1.0)` (반경 S웨이브 0.020+0.009 유지) | 없음 |
| S5 | 잔가닥 | 27가닥, `cur_pt_band`로 새 표면·새 팁·새 길이·스캘럽·끝파동 동기(표면 밀착 max 0.024 m) | 27가닥 |
| S5/T4 | 끝 두께 | 두께 수렴 끝 0.94 고정 → 끝 0.0028(실측 평균 0.0027) | 0.0028 |
| — | 띠 격자 | 띠 열 6→14열(스캘럽·팁 단면 분해능; tris 51,440 ≤ 70,000) | 6열 |

### 9.2 수치 빌드 3회 기록 (프리뷰 전 상한 3/3 소진)

| 빌드 | GLB md5 | T1 평균 | T2 scallop 평균 | T2 spread | T3 r차 | 밴드 bottom 평균/최저 | T4 평균 | 결과 |
|---|---|---|---|---|---|---|---|---|
| #1 | `d64db11e09e8fb124623ca0ee6daf901` | 0.451 ✗ | 0.0088 ✗ | 0.1409 ✓ | −0.0523 ✓ | 0.4251 / 0.358 ✓ | 0.0027 ✓ | 실패(T1<0.50, scallop>0.008) |
| #2 | `7ba1ce2c3b964d2314e804277e0d6628` | 0.499 ✗ | 0.0054 ✓ | 0.1414 ✓ | −0.0524 ✓ | 0.4250 / 0.357 ✓ | 0.0027 ✓ | 실패(T1 0.001 부족; 거리 테이퍼 길이 부호 버그로 일정 0.45가 됨) |
| **#3** | **`84ef34d22bc6a26bd05adc1f81b4db8c`** | **0.570 ✓** | **0.0089 ✗** | **0.1414 ✓** | **−0.0521 ✓** | **0.4250 / 0.357 ✓** | **0.0027 ✓** | **실패(T2 scallop 0.0009 초과)** |

- #3 빌드 계약: checks 25/25(`checks_all_pass=true`), prim gate 15 pairs, tris 51,440 ≤ 70,000, `p3_round=loop2`, 무채색 팔레트 유지.
- #3 G4/구조: slice(planeCrossSection) ymid 0.472 · bandsDetected **10** · realGaps **9** · minGapDeg **0.50** · maxRunDeg 14.10 · coveredFrac 0.634 · sliceValid=true; thickLockParts **0**; fineStrands **27**(≥25); cap grooves true(0.0064 m·4 peaks); clipFree=true(코트 0.0361 m, 카라 0.0674 m); fine hugOK=true(max 0.024 m); T1 maxRatio 0.666.
- #3 비헤어 회귀: B 기준선과 헤어·파일 라인 제외 diff = `bust bbox z min(−0.3053→−0.3057)`·`totalTris(46016→51440)` 2건뿐. 나머지 항목 전부 동일.

### 9.3 합격 기준 대조 (B → loop1 → loop2 #3)

| 지표 | B | loop1 | loop2 #3 | 게이트 | 판정 |
|---|---|---|---|---|---|
| T1 평균 팁폭비 | 0.900 | 0.351 | **0.570** | 0.50~0.70 | 통과 |
| T2 끝높이 스프레드 | 0.0810 | 0.1228 | **0.1414** | ≥0.1215 | 통과 |
| T2 scallop 평균 | 0.0003 | 0.0135 | **0.0089** | ≤0.008 | **미달 (+0.0009)** |
| T3 r_bottom−r_split | −0.0259 | −0.0734 | **−0.0521** | −0.060~−0.040 | 통과 |
| bandBottomY 평균 / 최저 | 0.4786 / 0.439 | 0.5051 / 0.446 | **0.4250 / 0.357** | 평균≤0.43, 최저≥0.34 | 통과 |
| T4 두께 평균 | 0.0046 | 0.0027 | **0.0027** | 0.0025~0.0030 | 통과 |
| bandsDetected/realGaps/minGap | 10/9/0.60 | 10/9/0.70 | **10/9/0.50** | ≥8/≥7/>0.2 | 통과 |
| sliceValid / thickLock / fine / grooves | true/0/25/true | true/0/27/true | **true/0/27/true** | 유지 | 통과 |
| clipFree / fine hug | true/— | true/true(0.022) | **true/true(0.024)** | ≥2mm/≤0.025 | 통과 |

### 9.4 중단 사유·상태

- **중단**: 빌드 상한 3/3 소진 + T2 scallop 평균이 #1(0.0088)·#3(0.0089)에서 2회 미달. ⑥ 규칙에 따라 추가 빌드·프리뷰·스모크를 진행하지 않는다.
- **프리뷰 미생성**: `artifacts/clay_p3/rena_loop2/` 없음, loop2 스모크 미실행(FIXED_MD5·EXPECT_P3_L2는 PENDING 상태로 남김). 첫 컷 PNG 없음 — 시각 판정·서술 없음.
- **임의 완화 없음**: 게이트 수치를 조정하지 않고 실측 그대로 보고한다. 참고 후보(메인 지시 시에만): T1이 0.570으로 여유가 있어 S4 끝파동 `0.002→0.0012`(scallop ≈−0.0008~0.001) 또는 `0.001`이면 scallop ≤0.008에 들 것으로 예상되나, 빌드 상한 소진으로 실행하지 않았다.
- **판정란**: **수치 선검증 미통과로 중단 — 독립 reviewer 판정 대상 아님(프리뷰 없음)**. 시각 판정 없음.

### 9.5 loop2 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_loop2.py
/opt/homebrew/bin/node tools/measure_clay_p3_rena_loop2.mjs > run/measure_clay_p3_rena_loop2.out
md5 -q assets/teaser/clay_p3/rena_loop2/rena_loop2.glb   # 84ef34d22bc6a26bd05adc1f81b4db8c
# 스모크(loop2)는 수치 게이트 미통과로 실행하지 않음
```

### 9.6 loop2 보완 빌드 #4 (S4 끝파동 진폭 1개만 변경) — 전 게이트 통과

- **보존(착수 전)**: `stage3/run/backup_p3_rena_loop2_build3/`에 #3 빌더(`bc6e5618fca02d7eb56a825ef7b0c49a`)·GLB(`84ef34d22bc6a26bd05adc1f81b4db8c`)·build_meta(`1143010666f51e53bf29bee070b59af7`) + `md5.txt` 복사·대조. §9.1~9.5 및 #3 기록은 그대로 보존.
- **#3 대비 변경 1개**: `END_WAVE_AMP 0.002 → 0.001` (S4 끝단 길이 파동 진폭). 그 외 파라미터·구조·상수 무변경(빌더 diff는 해당 상수·설명 문자열 3곳뿐).
- **빌드 #4**: 동일 파라미터 2회 실행 GLB md5 동일 — **`c94e64882b0159d8e40f37d84d631dde`** (6,801,780 B), checks 25/25(`checks_all_pass=true`), prim gate 15 pairs, tris 51,440 ≤ 70,000, `p3_round=loop2`, 무채색 팔레트 유지. 이번 빌드로 빌드 시도 종료(추가 빌드 없음).

| 지표 | B | loop1 | loop2 #3 | **loop2 #4** | 게이트 | 판정 |
|---|---|---|---|---|---|---|
| T1 평균 팁폭비 | 0.900 | 0.351 | 0.570 | **0.572** (max 0.671) | 0.50~0.70 | 통과 |
| T2 스프레드 | 0.0810 | 0.1228 | 0.1414 | **0.1419** | ≥0.1215 | 통과 |
| T2 scallop 평균 | 0.0003 | 0.0135 | 0.0089 | **0.0079** (max 0.0144) | ≤0.008 | 통과 |
| T3 r_bottom−r_split | −0.0259 | −0.0734 | −0.0521 | **−0.0521** | −0.060~−0.040 | 통과 |
| bandBottomY 평균 / 최저 | 0.4786 / 0.439 | 0.5051 / 0.446 | 0.4250 / 0.357 | **0.4250 / 0.356** | ≤0.43 / ≥0.34 | 통과 |
| T4 두께 평균 | 0.0046 | 0.0027 | 0.0027 | **0.0027** (0.0023~0.0033) | 0.0025~0.0030 | 통과 |
| bandsDetected/realGaps/minGap | 10/9/0.60 | 10/9/0.70 | 10/9/0.50 | **10/9/0.50** | ≥8/≥7/>0.2 | 통과 |
| sliceValid / thickLock / fine / grooves | true/0/25/true | true/0/27/true | true/0/27/true | **true/0/27/true** | 유지 | 통과 |
| clipFree / fine hug | true/— | true/true(0.022) | true/true(0.024) | **true/true(0.024)** | ≥2mm/≤0.025 | 통과 |

- #4 슬라이스: 평면 단면 ymid 0.474 · maxRunDeg 14.20 · coveredFrac 0.653 · sliceValid=true. 클립: 코트 0.0361 m, 카라 0.0675 m. 잔가닥 hug max 0.024 m.
- #4 비헤어 회귀(B 기준선, 헤어·파일 라인 제외 diff): `bust bbox z min(−0.3053→−0.3057)`·`totalTris(46016→51440)` 2건뿐, 나머지 전 항목 동일.

#### 9.6.1 4뷰 프리뷰 (1920×1080, `stage3/artifacts/clay_p3/rena_loop2/`, 이 1팩만)

| 뷰 | 경로 | md5 | bytes |
|---|---|---|---|
| front | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_loop2/front_1080p.png` | `7ef065c381e070bd6663c552647e1f10` | 811,440 |
| 34 | `.../rena_loop2/view34_1080p.png` | `65282227d867a1d461d12d8935524240` | 757,773 |
| side | `.../rena_loop2/side_1080p.png` | `50213609d61dee7dffd95fb9500953c5` | 492,269 |
| back | `.../rena_loop2/back_1080p.png` | `735308cdd5ecf3d9d1cd9f496efaaf2a` | 695,022 |

#### 9.6.2 스모크 (`bash smoke_teaser_clay_p3_rena_loop2.sh`)

- FIXED_MD5·EXPECT_P3_L2(`c94e64882b0159d8e40f37d84d631dde`)·prim 삼각형 수(`hair_cap 17112`, `hair_fine 7584`)를 #4 실측으로 채움.
- 1차(`run/smoke_clay_p3_rena_loop2_1.out`, FIXED=PENDING): exit 0, 마지막 줄 **`CLAY P3 RENA LOOP2 SMOKE OK`**, 4뷰 2회 렌더 md5 일치 확인·md5 취득.
- FIXED_MD5 4값 채운 뒤 2차(`run/smoke_clay_p3_rena_loop2_2.out`): exit 0, 마지막 줄 **`CLAY P3 RENA LOOP2 SMOKE OK`**, 4뷰 2회 렌더 md5 일치 + FIXED_MD5 일치, 1920×1080, 4뷰 구분.
- 게이트: 원본4·P2 r1/r2/r3·P3 A(`4dd69ae9…`)·B(`e48ab41d…`)·loop1(`85b45c21…`) md5 불변, P3 loop2 prim gate 15 pairs meta==GLB, meta loop2/neutral_palette/2 images/2 textures, scene kit-only·deterministic·4뷰, js_log 계약, `render_ms=420/407 texture_bytes=44362408 cap=134217728`(프로토 단독 로그, 동등성 게이트 아님, 그림자 없음).

#### 9.6.3 상태

- **#4 전 수치 게이트 통과, 프리뷰 1팩 완료. 상태: 독립 reviewer 판정 대기.**
- 시각 판정은 하지 않는다. loop2에서 (2c)·(2d)·길이 인상이 실제로 개선됐는지는 블라인드 reviewer·사용자 판정 대기이며, 수치 통과는 성공 선언이 아니다.
- §9.4의 '#3 중단' 기록은 #3 시점 기록으로 보존. 추가 빌드(#5)·loop3 없음.

## 10. loop2 독립 블라인드 판정 (reviewer, 2026-12-22) — 메인 기록

- 절차: loop2 PNG와 loop1 PNG를 중립 폴더(loop2_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다(길이 기준 e 추가). 매핑(secret): set1 = loop2, set2 = loop1.
- 기술 게이트(메인 재검증): 스모크 재실행 CLAY P3 RENA LOOP2 SMOKE OK, GLB md5 c94e64882b0159d8e40f37d84d631dde, 전 수치 게이트 통과, 비헤어 회귀 없음.
- 블라인드 결과(항목2 하위 a~e):

| 기준 | loop1(set2) | loop2(set1) | 근거 |
|---|---|---|---|
| 2a taper | true | **false(회귀)** | loop2 back 중앙에 넓고 잘린 띠 잔존; loop1은 넓은 띠가 갑자기 뾰족해짐 |
| 2b stagger | true | true | 양쪽 모두 back 끝 높이 다름 |
| 2c 몸쪽 낙하 | false | false | loop2 side에서 등과 끝 사이 크게 뜸; loop1은 날개처럼 벌어짐 |
| 2d 느슨한 웨이브 | false | false | loop2 side 판 아래 고드름형 끝; loop1은 각진 접힘·사각 띠형 컬 |
| 2e 긴 머리 | false | false | loop2는 back 어깨 아래까지 내려오나 front 가슴 길이 인상 부족; loop1은 카울 하단 높이에서 끝남 |

- 나머지 항목(비례·목, 귀, 코, 표정, 무채색)은 양 세트 모두 통과 — 헤어 외 회귀 없음.
- 비교 소견: 길이와 몸쪽 밀착 인상은 loop2(set1) 우세, 두 세트는 구분 가능. 단 양쪽 모두 헤어 항목 미달.
- 루프 규칙 적용: ① 2a true→false 회귀 발생 ② 2c·2d가 동일 T 접근으로 2라운드 연속 미달 ③ boolean 순전환 0. planner 규칙에 따라 **개선 루프를 중단·보고**한다(동일 접근 loop3 금지, 자동 재시도 없음). 기준선은 boolean 최량인 loop1 폴더로 고정하고 loop2 산출은 보존한다.
- 진행 요약: B 0/4 → loop1 2/4(2a·2b) → loop2 1/4(2b만, 2a 회귀·2e 인상 개선).
- 대안 접근 후보(사용자 승인 대기, 미실행): 시트 끝단 자체가 탭/고드름으로 읽히는 구조적 한계이므로, 하단 띠는 상부에서 끝나게 하고 띠 끝에서 2~3개의 원형 단면 가닥으로 분기해 몸을 따라 길게 늘어뜨리는 hybrid로 전환한다(면 끝이 아닌 가닥 끝이라 사각 탭·고드름형이 원천적으로 없음). 채택 시 새 접근 1라운드로 별도 승인받아 진행한다.
- 상태: **루프 중단·보고 · 사용자 시각 승인 대기** (완료·채택 아님).
