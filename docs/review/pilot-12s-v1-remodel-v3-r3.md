# 파일럿 12초 v1 — 레나 마스터 v3 (수준 3 재구축) R3 보정 프리뷰: 사용자 시각 승인 대기

- **상태: 사용자 시각 승인 대기 (R3 보정 프리뷰)** — 완료 아님·일치 선언 아님·P0 통과 아님. 제작/판정 분리: 이 문서는 게이트 표와 증거만 반환하며, 최종 판정은 메인 에이전트가 compare를 직접 대조한 뒤 한다. R4 자동 진행 가정 없음.
- **날짜**: 2026-12-25
- **대상 GLB(재생성)**: stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb (md5 3293c22d06c2fefcfd0b1e7b2446450a, 6,979,576 B, 17 prims, 4 textures, 58,520 tris, height 1.09512 m). 렌더 전후 md5 불변.
- **build_meta**: md5 46dc065cd90874fb4c293522a185f0af · **README**: md5 84410d888da353b5e73d318343ce21b3
- **마스터 레퍼런스**: stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png (md5 2c9eef7de4f6972e66872187c9913be5)
- **계약 문서**: docs/design/pilot-12s-v1-remodel-v3-r1.md (R3 기록 추가) · R2 검수 docs/review/pilot-12s-v1-remodel-v3-r2.md · R1 스냅샷 preview_r1/
- **필수 문구**: **사용자 시각 승인 대기**.

## 신규·갱신 산출물

| 종류 | 경로 | md5 |
| --- | --- | --- |
| GLB | stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb | 3293c22d06c2fefcfd0b1e7b2446450a |
| build_meta | stage3/assets/teaser/clay_p3/rena_master_v3/build_meta.json | 46dc065cd90874fb4c293522a185f0af |
| README | stage3/assets/teaser/clay_p3/rena_master_v3/README.md | 84410d888da353b5e73d318343ce21b3 |
| 뷰 PNG | stage3/artifacts/clay_p3/rena_master_v3/front_1080p.png (faceFront 1920×1080) | 81b6316de16901790f75be7446110a0d |
| | stage3/artifacts/clay_p3/rena_master_v3/view34_1080p.png (face34 1920×1080) | 44a3e0c8f89e69110e870eeb86b25834 |
| | stage3/artifacts/clay_p3/rena_master_v3/side_1080p.png (faceSide 1920×1080) | f6524e941e4ceeebbcf01c2d771ef516 |
| | stage3/artifacts/clay_p3/rena_master_v3/frontLower_1080p.png (faceFrontLower 1920×1080) | ceabf4dd05ffb961862bb5f88eed5da7 |
| | stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (faceFrontMaster 1280×1600) | fbd8a61d47979cccf91897a7a8e93b91 |
| | result.json · result_portrait.json (스모크 복사) | — |
| compare R3 | stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r3/compare.png (2324×1568, 3,302,489 B) | b925b4d771dd3c9711f58f6d6d5f4f18 |
| R2 스냅샷(보존) | stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r2/{build_clay_p3_rena_master_v3_r2.py, measure_clay_p3_rena_master_v3_r2.mjs, build_meta_r2.json (md5 2228ef2e3b8c575046489bc2c3340999), README_r2.md, compare.png (86fdce67…), views/front_1080p.png, views/view34_1080p.png, views/side_1080p.png, views/frontLower_1080p.png, views/front_master_1280x1600.png (2ac2f28a…)} | — |
| 씬(수정 없음) | stage3/scenes/teaser_clay_p3_rena_master_v3.js (GLB 경로 동일) | — |
| 갱신 | stage3/tools/blender/build_clay_p3_rena_master_v3.py · stage3/tools/measure_clay_p3_rena_master_v3.mjs(R3 albedo hex + 사유 주석) · stage3/smoke_teaser_clay_p3_rena_master_v3.sh(R3 md5·hex·prim 표·FIXED) | — |
| 이 문서 | docs/review/pilot-12s-v1-remodel-v3-r3.md | — |

- compare R3 생성 명령(정확히 이 heredoc, stage3에서 실행; 렌더 합성·보정 없음, 리사이즈+라벨만):
    cd stage3 && python3 - <<'PY'
    from PIL import Image, ImageDraw, ImageFont
    import os
    root = "/Users/heojeongho/Desktop/My/hwaro/stage3"
    master_p = os.path.join(root, "artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png")
    render_p = os.path.join(root, "artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png")
    out_p = os.path.join(root, "artifacts/pilot_12s_v1/remodel_v3/preview_r3/compare.png")
    TW, TH = 1120, 1400; W, H = 2324, 1568
    canvas = Image.new("RGB", (W, H), (32, 32, 34)); d = ImageDraw.Draw(canvas)
    def font(sz):
        for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
            if os.path.exists(p):
                try: return ImageFont.truetype(p, sz)
                except Exception: pass
        return ImageFont.load_default()
    f_title, f_label, f_foot = font(24), font(20), font(18)
    master = Image.open(master_p).convert("RGB").resize((TW, TH), Image.LANCZOS)
    render = Image.open(render_p).convert("RGB").resize((TW, TH), Image.LANCZOS)
    canvas.paste(master, (20, 64)); canvas.paste(render, (1184, 64))
    d.text((20, 18), "RENA MASTER v3 - PREVIEW R3 (reviewer-point correction): master candidate.png (left) vs rena_master_v3.glb R3 render (right, same framing, no scene colour change)", fill=(235, 235, 235), font=f_title)
    d.text((20, 1474), "MASTER candidate.png (1122x1402, md5 2c9eef7de4f6972e66872187c9913be5) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    d.text((1184, 1474), "R3 RENDER front_master_1280x1600.png (md5 fbd8a61d47979cccf91897a7a8e93b91) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    d.text((20, 1516), "hwaro clay P3 rena master_v3 R3 (GLB md5 3293c22d06c2fefcfd0b1e7b2446450a) | faceFrontMaster fov26 D=1.753 EYE=0.695 | GRADE/LIGHT/clay identical to v1 G1/R1/R2 | R3 albedo render-match hair #DDA988 skin #FFB59A top #FCC2B6 lips #F8A698 iris-inner #B87F36 | status: user visual approval pending", fill=(170, 170, 170), font=f_foot)
    canvas.save(out_p, "PNG")
    print("R3 compare saved", out_p, canvas.size)
    PY

## 실행 명령·소요

- 빌더 2회(결정론): cd stage3 && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_master_v3.py (2회) → GLB 3293c22d06c2fefcfd0b1e7b2446450a 동일, build_meta 46dc065cd90874fb4c293522a185f0af 동일, README 84410d888da353b5e73d318343ce21b3 동일. 빌드 출력: CLAY_P3_V3_BUILD ok bytes=6979576 md5=3293c22d06c2fefcfd0b1e7b2446450a verts=37547 tris=58520 materials=17 images=4 textures=4 pbr_prims=11 height=1.0951 checks=30_all_pass.
- measure 2회: cd stage3 && node tools/measure_clay_p3_rena_master_v3.mjs (2회) → 출력 diff 동일, S0_GATE_SUMMARY pass=30 fail=0 total=30.
- 스모크 2회(R3 최종 FIXED_MD5 고정 후): cd stage3 && /usr/bin/time -p bash smoke_teaser_clay_p3_rena_master_v3.sh → 1회 rc=0 real 5.59 s (render_ms 1080p=835/775 portrait=320), 2회 rc=0 real 5.43 s (render_ms 1080p=794/781 portrait=331); 둘 다 CLAY P3 RENA MASTER_V3 SMOKE OK, texture_bytes 51,352,912 ≤ 134,217,728.
- (R3 내 albedo 샘플링 2회 반복: 후보1 빌드→PIL 샘플→후보2 빌드→PIL 샘플→최종. 기하·텍스처는 후보1에서 확정.)

## 렌더 색 샘플링(PIL) 전후 수치

front_master_1280x1600.png에서 PIL/numpy로 샘플(머리: front 아래앞 락 영역 및 전체 머리 마스크 R>90·G<0.72R·B<0.55R 평균; 피부: 이마 패치 (560..720, 180..270) 중앙값; 상의: (720..820, 1250..1350) 중앙값; 입술: (540..720, 690..730) 중앙값).

| 대상 | 목표(RGB) | R2 렌더 | R3 후보1 | R3 최종(후보2) | 최종 albedo |
| --- | --- | --- | --- | --- | --- |
| 머리 앞락 | (173,111,76) 전후 | (168,113,67) 전체 / 앞락 (166,111,65) — 금발 과밝음 지적 | #CF9471 → 앞락 (151,79,35) | **#DDA988 → 앞락 (164,104,60)**, 전체 머리 (173,112,70) | #DDA988 (R1 #8B3C1A와 R2 #E6B594 사이, 후보2) |
| 피부 이마 | (231,168,130) | (210,154,97) 황색 편향 | #FFC2B4 → (222,182,165) 과분홍 | **#FFB59A → (222,169,133)** | #FFB59A (S0 #E7A882) |
| 상의 | (217,167,151) | (190,138,109) 흐림 | #F5C6C0 → (207,170,161) | **#FCC2B6 → (211,166,150)** | #FCC2B6 (S0 #D9A797) |
| 입술 | (189,91,72) | (180,96,83) | #F8A698 → (182,95,74) | 유지 | #F8A698 (S0 #BB5945) |
| 홍채 내부 | amber 가독 | #5E451D 어두움 | #B87F36 | 유지 | #B87F36 (S0 #5E451D; 외곽 #72501E 유지) |

- 샘플링 2회 상한 준수(머리·피부·상의 각 후보1→후보2 후 확정). 잔여: 머리 앞락 평균 (164,104,60)은 목표 (173,111,76)보다 R −9/G −7/B −16(전체 머리 평균 173,112,70은 목표 근접); 정확히 목표를 맞추려면 R2 이상의 밝은 albedo가 필요해 "금발" 지적과 충돌하므로 후보2에서 멈춤. 피부 R −9, 상의 R −6.
- albedo 보정 사유·새 목표 hex는 measure 헤더·출력 주석, builder P3_BASE 주석·build_meta.albedo_render_match, 설계 문서 R3 기록에 명시(S0 실측 hex는 S0.hex·meta에 보존; color_all17_exact 게이트는 R3 목표 hex 검사). 씬 GRADE/LIGHT/clay 무수정.

## reviewer 지적 5건 해결/잔존 판정 (전 R3 뷰 PNG·compare 직접 열람)

| # | 지적 | 판정 | 근거·관찰 |
| --- | --- | --- | --- |
| 1 | frontLower: 턱 끝 뾰족·볼 평평·코끝 각짐 | **해결(부분)** | 아래턱 확폭(measure chin_lower/faceW 0.2276 ← 0.2029, jaw30/faceW 0.3246 ← 0.2986; S0 밴드 0.1745–0.2345 / 0.2706–0.3306 이내) + 턱끝 라운드, 볼 프로파일 0.027·볼 애플 0.0068·광대 0.0052·하부 볼 0.0040·턱끝 0.0048; 코끝 0.0146(폭 0.0142)·콧방울 0.0108·콧구멍 0.0028·주름 0.0040(중앙 돌출 ≤0.030 유지). frontLower·front_master에서 둥근 턱·볼·코끝 확인. 잔존: 얼굴 전체 길이 인상·정면 중앙 평면감 일부, 콧구멍 디테일 단순. |
| 2 | 금갈색 판형 머리·가는 직선 락·정수리 경계 | **해결(부분)** | 18개 두꺼운 원형 단면 S자 튜브(링 8 r0 0.032–0.035 + 중간층 6 r0 0.025–0.026 + 앞프레임 4 r0 0.025–0.027), radial 0.020–0.028/lateral 0.018–0.022·cycles 2.25–2.75; 뿌리 캡 매립 + 커버 2.8mm·홈 2.4°/2.4mm; 색 #DDA988(앞락 164,104,60 / 전체 173,112,70). 락 물결·두께·코퍼 톤 확인(front_master·view34·side). 잔존: 마스터의 풍성한 웨이브 매스보다 볼륨·밀도 낮음, 정수리 락 겹침 이음새 일부, 색은 여전히 마스터보다 밝은 코퍼. |
| 3 | 목 양옆 빔·어깨 낮음(긴 원통) | **부분 해결(게이트 충돌 명시)** | 목 확폭(mid r 0.0537→0.0572, neck_width/faceW 0.3718; S0 밴드 ≤0.3776 근접), 승모근 플레어 0.112@0.418, 코트 어깨선 z≈0.487·소매 캡 z≈0.478 상향, 크루넥 torus top 0.4885, 안쪽 face2 락 2가닥이 목 옆(x 0.07–0.09, z 0.456–0.576) 하강. **게이트-시각 충돌**: S0 neck_len/faceH 0.4052(하한 0.400 → 칼라 top 최대 0.4905, 추가 여유 2.0 mm=0.005×0.3912), 게이트 미완화로 칼라 추가 상향 불가. 앞목 노출 잔존(front_master). |
| 4 | 홍채 검은 타원·흰자 밖 돌출·올리브/시선 불명확 | **해결(부분)** | 홍채 스택 축소: rim 0.0232/0.0230, outer 0.0208/0.0215, inner 0.0130/0.0134, pupil 0.0072, highlight 0.0020 → irisDia/IPD 0.278(S0 밴드 0.270–0.320), pupil/iris 0.112(S0 0.13±0.05); 흰자 안·눈꺼풀 경계 안 정렬; 홍채 중심 유지(IPD/faceW 0.5002, 게이트 여유 내). R3 iris 텍스처(밝은 중심+밝은 올리브 외곽 밴드+얇은 어두운 경계 링) + 내부 #B87F36 → front_1080p·view34·frontLower에서 amber 내부 링/올리브 외곽/검은 동공/하이라이트·양안 대칭 시선 확인. 잔존: 외곽 밴드가 마스터 밝은 그레이그린~헤이즐보다 여전히 어둡고 전체 크기가 작음. |
| 5 | 입술 분리 두 띠·오른쪽 틈 | **해결** | 단일 lips_volume(ellipse_lock_mesh 롤 15중심, 입꼬리 접합·중앙 커브·cupid-bow dip·미소 lift 7.2 mm) + 짧은 매립 크리스(0.5 mm, 끝 내부). 분리 띠·오른쪽 틈·톱니 없음(frontLower·front_1080p·side·compare); 렌더 (182,95,74) vs 목표 (189,91,72). |

## 회귀 금지(R2 개선 유지) 확인

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| 양안 정면 시선 | 유지(통과) | front_1080p·frontLower·view34 |
| 단일 아치 눈썹 노출 | 유지(통과) | front_1080p·view34·frontLower |
| 양쪽 스터드 노출 | 유지(통과) | front_master·front_1080p·view34·side |
| 주근깨 크기 축소 | 유지+개선(통과) | σ 0.70–1.40 px·α 0.28–0.52·core (196,186,160); nonwhite 2,993 px; front_1080p·frontLower에서 작은 점 읽힘 |
| 머리끝 테이퍼 | 유지(통과) | measure hair_taper 0.5177(밴드 0.50–0.70), end factor 0.38–0.42 |
| 틈 없는 입술 표면 | 유지+개선(통과) | 단일 볼륨, 틈 없음 |
| 가르마 두피 노출 해소 | 유지(통과) | front_master 상단 두피 구멍 없음 |
| 안테나 가닥 제거 | 유지(통과) | 8개 스트랜드 ring 락 표면 밀착; 전 뷰에서 튀어나온 가닥 없음 |
| 정량 게이트 30/30 | 유지(통과) | S0_GATE_SUMMARY pass=30 fail=0 total=30 |

## 게이트 표 (형상/얼굴 부품/표면/정량·결정론)

### 형상

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 실루엣·턱·코·볼 볼륨 | **미달**(부분 — 개선) | stage3/artifacts/clay_p3/rena_master_v3/frontLower_1080p.png, front_master_1280x1600.png, side_1080p.png |
| 락 물결·가르마·앞머리 커버리지 | **미달**(부분 — 개선) | front_master_1280x1600.png, view34_1080p.png, side_1080p.png |
| 목 가림 | **미달**(부분 — 게이트 충돌 명시) | front_master_1280x1600.png, frontLower_1080p.png |
| 어깨·크루넥 | **통과** | front_master_1280x1600.png, view34_1080p.png |

### 얼굴 부품

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 눈썹 단일 아치 노출 | **통과** | front_1080p.png, view34_1080p.png |
| 홍채 내부/외부 구분·동공·하이라이트·정면 시선 | **통과**(외곽 밝기는 마스터보다 어두움 — 부분) | front_1080p.png, frontLower_1080p.png, view34_1080p.png |
| 입술 로즈 미소와 틈 없음 | **통과** | front_1080p.png, frontLower_1080p.png, side_1080p.png |
| 진주 스터드 2개 노출 | **통과** | front_master_1280x1600.png, view34_1080p.png, side_1080p.png |

### 표면

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 주근깨 작고 선명한 분포 | **통과**(마스터보다 약간 적고 연함) | front_1080p.png, frontLower_1080p.png |
| 무광 질감 | **통과**(grain 거침 잔존) | front_1080p.png, view34_1080p.png |
| 이음새 없음 | **미달**(부분 — 정수리 락 겹침·캡-락 전환 미세 이음새 잔존) | view34_1080p.png, side_1080p.png |
| 전체 색톤 | **통과**(개선 — 피부·상의·머리·입술 렌더 샘플 목표 근접; 잔여 편차 위 표) | front_master_1280x1600.png, pilot_12s_v1/remodel_v3/preview_r3/compare.png |

### 정량·결정론

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| measure fail=0 | **통과** — S0_GATE_SUMMARY pass=30 fail=0 total=30 (2회 diff 동일) | measure stdout |
| 빌더·스모크 2회 md5 동일 | **통과** — GLB·meta·README 2회 동일, 스모크 2회 FIXED 5장 일치·2렌더 md5 동일 | 빌더/스모크 로그 |
| 삼각형·텍스처 상한 | **통과** — 58,520 ≤ 70,000 · height 1.09512 · 4 images ≤1024 · texture_bytes 51,352,912 ≤ 134,217,728 | build_meta·스모크 |
| 기준선 파일 불변 | **통과** — candidate 2c9eef7d… · metrics 34b7c1ee… · master_v1 2d71d032… · color1 a8789e9c… | md5 |

- **게이트 충돌 명시**: S0 neck_len/faceH 하한 0.400(현재 0.4052, 칼라 top 0.4885/최대 0.4905) 때문에 칼라를 더 올려 목을 가리는 접근은 불가. 게이트는 완화하지 않았고, 목 폭·승모근·어깨선·안쪽 락으로만 대응했다.

## 첫 컷(front master) · 마스터·R2 대비 달라진 점 3줄

- **첫 컷(front master)**: stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (md5 fbd8a61d47979cccf91897a7a8e93b91). 대조: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r3/compare.png (md5 b925b4d771dd3c9711f58f6d6d5f4f18); R2 compare는 preview_r2/compare.png.
- 달라진 점 1: **머리** — R2의 가는 금발 기 락·얇은 물결에서 18개 두꺼운 S자 코퍼 락(#DDA988, 앞락 샘플 164,104,60)으로 바뀌어 판형·금발 인상이 줄고 물결·볼륨이 생겼다; 다만 마스터의 풍성한 적층 웨이브와 진한 구리-레드보다는 여전히 밝고 얇다.
- 달라진 점 2: **얼굴** — 아래턱·볼·턱끝이 넓고 둥글어지고 코끝·콧방울이 둥글게 복원, 홍채가 흰자·눈꺼풀 안으로 들어가며 amber 내부/올리브 외곽/동공/하이라이트로 읽히고, 입술은 분리 두 띠에서 틈 없는 단일 로즈-핑크 볼륨(입꼬리 접합·미소)으로 바뀌었다; 피부도 황색에서 벗어나 따뜻한 클레이 톤(브릭 샘플 222,169,133 vs 목표 231,168,130)이 됐다.
- 달라진 점 3: **목·어깨** — 목이 넓어지고 승모근·어깨선이 올라갔으며 안쪽 락 2가닥이 목 옆을 따라 내려와 목이 짧아 보인다; 다만 S0 목 게이트 하한 때문에 앞목 노출은 남아 있고 상의는 밝은 핑크로 정리(211,166,150 vs 목표 217,167,151).

## Blood 큐 판정

- R1/R2와 동일: tools/blood/smoke_runner.blood 화이트리스트에 이름이 없어 Blood 경유 실행 불가(읽기 전용, 확장 금지). 정본은 bash smoke_teaser_clay_p3_rena_master_v3.sh이며 이 문서의 검증은 bash 스모크다.

## 검증 기록

- 빌더 2회: GLB 3293c22d06c2fefcfd0b1e7b2446450a 동일(6,979,576 B, 58,520 tris, height 1.09512, checks 30/30), build_meta 46dc065cd90874fb4c293522a185f0af 동일, README 84410d888da353b5e73d318343ce21b3 동일.
- measure 2회: 출력 diff 동일, S0_GATE_SUMMARY pass=30 fail=0 total=30 (color_all17_exact R3 17hex, faceW/H 0.7866, chin_lower 0.2276, jaw30 0.3246, ipd 0.5002, iris_dia 0.278, pupil 0.1121, brow 0.1715/0.3504, neck_len 0.4052, neck_width 0.3718, nose_len 0.238, lips_w 0.4019, lips_y 0.2274, hair_len 2.2093, hair_taper 0.5177 전 PASS).
- 스모크 2회(FIXED 고정): rc=0 ×2, CLAY P3 RENA MASTER_V3 SMOKE OK, 4뷰 1920×1080 + 세로 1280×1600 2회 렌더 md5 동일 & FIXED md5 일치(front 81b6316d… · 34 44a3e0c8… · side f6524e94… · frontLower ceabf4dd… · portrait fbd8a61d…), js_log 계약(GLTF prims=17, GLTF_PBR prims=17 pbr=11 textures=4, CLAY11, POSTFX_HDR, finish/shadow 없음) 통과, texture_bytes 51,352,912 ≤ 134,217,728.
- 렌더 전후 GLB md5 불변(3293c22d…); 보존 GLB 불변식(원본 4 + P2 r1/r2/r3 + P3 preserved + master_v1/master_v3) 통과. 기준선 candidate 2c9eef7d… · master_metrics 34b7c1ee… 불변.
- 스모크 meta 게이트(R3): contract v3, palette 14 hex R3 목표, checks 30/30, freckles=true, iris inner #B87F36(S0 #5E451D 기록), 17 prims/4 images/4 textures/11 pbr, tris 58520/height 1.09512, stage_status 승인 대기, GLB baseColorTexture refs 통과; prim 17쌍 meta==GLB 통과.
- 모든 R3 뷰 PNG 5장·compare R3·compare R2 직접 열람 후 판정. 정리: 스모크 데몬 shutdown·sock 삭제, run/clay_p3_master_v3_smoke_root·로그·임시 파일 삭제. git status --short는 v3 파일만(추적 파일 수정 0).

## 판정

- **사용자 시각 승인 대기** — R3 보정 프리뷰 렌더·검증 완료. 완료·일치 선언 아님. 최종 판정은 메인 에이전트가 compare 직접 대조 후 한다.
