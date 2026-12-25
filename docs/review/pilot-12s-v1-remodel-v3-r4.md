# 파일럿 12초 v1 — 레나 마스터 v3 (수준 3 재구축) R4 보정 프리뷰: 사용자 시각 승인 대기

- **상태: 사용자 시각 승인 대기 (R4 보정 프리뷰, 접근 변경 + iter2)** — 완료 아님·일치 선언 아님·P0 통과 아님. 제작/판정 분리: 이 문서는 게이트 표와 증거만 반환하며, 최종 판정은 메인 에이전트가 compare를 직접 대조한 뒤 한다. R5 자동 진행 가정 없음.
- **날짜**: 2026-12-25
- **대상 GLB(재생성)**: stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb (md5 a4425407c13dc41246c3601cb8d80e40, 7,106,776 B, 17 prims, 4 textures, 63,264 tris, 40,650 verts, height 1.09512 m). 렌더 전후 md5 불변.
- **build_meta**: md5 a1d25add197a92cd16c914d3989087cc · **README**: md5 473e80b69367ab675a6828ca27b16f5c
- **마스터 레퍼런스**: stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png (md5 2c9eef7de4f6972e66872187c9913be5)
- **계약 문서**: docs/design/pilot-12s-v1-remodel-v3-r1.md (md5 1220311c67294b6aff17a2d6d3211a46, R4 기록 추가) · R3 검수 docs/review/pilot-12s-v1-remodel-v3-r3.md · R3 스냅샷 preview_r3/ (compare b925b4d771dd3c9711f58f6d6d5f4f18, views front_master fbd8a61d47979cccf91897a7a8e93b91, 보존)
- **필수 문구**: **사용자 시각 승인 대기**.

## 신규·갱신 산출물

| 종류 | 경로 | md5 |
| --- | --- | --- |
| GLB | stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb | a4425407c13dc41246c3601cb8d80e40 |
| build_meta | stage3/assets/teaser/clay_p3/rena_master_v3/build_meta.json | a1d25add197a92cd16c914d3989087cc |
| README | stage3/assets/teaser/clay_p3/rena_master_v3/README.md | 473e80b69367ab675a6828ca27b16f5c |
| 뷰 PNG | stage3/artifacts/clay_p3/rena_master_v3/front_1080p.png (faceFront 1920×1080) | 1cc759c414011687fd92bed15847ce16 |
| | stage3/artifacts/clay_p3/rena_master_v3/view34_1080p.png (face34 1920×1080) | cf98c1263befdaf7d2ce03307fe45081 |
| | stage3/artifacts/clay_p3/rena_master_v3/side_1080p.png (faceSide 1920×1080) | 342c90146d3164a2dc1e5c163ce85f36 |
| | stage3/artifacts/clay_p3/rena_master_v3/frontLower_1080p.png (faceFrontLower 1920×1080) | 2788d1a34af339ea5c8d9dbdd8c40e52 |
| | stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (faceFrontMaster 1280×1600) | 60fe683858b617e5c2a080d2bd3d2dbe |
| | result.json · result_portrait.json (스모크 복사) | — |
| compare R4 | stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r4/compare.png (2324×1568, 3,311,776 B) | ea580a24e97b7483d9645793a045468b |
| R4 스냅샷 | stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r4/{build_clay_p3_rena_master_v3_r4.py (56aec64e896b16cb1303ac9ba4f97cc2), measure_clay_p3_rena_master_v3_r4.mjs (190fa01b7847ce57ce5f26e33b7caffb), build_meta_r4.json (a1d25add…), README_r4.md (473e80b6…), compare.png (ea580a24…), views/ 5 PNG} | — |
| 씬(수정 없음) | stage3/scenes/teaser_clay_p3_rena_master_v3.js (GLB 경로 동일, md5 4ff29a20c5e9ccb53aa5d047a799763c) | — |
| 갱신 | stage3/tools/blender/build_clay_p3_rena_master_v3.py · stage3/tools/measure_clay_p3_rena_master_v3.mjs (R4 albedo hex·사유 주석) · stage3/smoke_teaser_clay_p3_rena_master_v3.sh (R4 md5·hex·prim 표·FIXED) | — |
| 이 문서 | docs/review/pilot-12s-v1-remodel-v3-r4.md | — |

- compare R4 생성 명령(정확히 이 heredoc, stage3에서 실행; 렌더 합성·보정 없음, 리사이즈+라벨만):
    cd stage3 && python3 - <<'PY'
    from PIL import Image, ImageDraw, ImageFont
    import os
    root = "/Users/heojeongho/Desktop/My/hwaro/stage3"
    master_p = os.path.join(root, "artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png")
    render_p = os.path.join(root, "artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png")
    out_p = os.path.join(root, "artifacts/pilot_12s_v1/remodel_v3/preview_r4/compare.png")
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
    d.text((20, 18), "RENA MASTER v3 - PREVIEW R4 (approach-change correction, iter2): master candidate.png (left) vs rena_master_v3.glb R4 render (right, same framing, no scene colour change)", fill=(235, 235, 235), font=f_title)
    d.text((20, 1474), "MASTER candidate.png (1122x1402, md5 2c9eef7de4f6972e66872187c9913be5) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    d.text((1184, 1474), "R4 RENDER front_master_1280x1600.png (md5 60fe683858b617e5c2a080d2bd3d2dbe) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    l1 = "hwaro clay P3 rena master_v3 R4 (GLB md5 a4425407c13dc41246c3601cb8d80e40) | faceFrontMaster fov26 D=1.753 EYE=0.695 | GRADE/LIGHT/clay identical to v1 G1/R1/R2/R3"
    l2 = "R4 iter2 albedo render-match hair #CC8B78 skin #FFB59A top #FCC2B6 lips #FFA39A iris-outer #85803F iris-inner #B87F36 | status: user visual approval pending"
    for line, y in ((l1, 1514), (l2, 1540)):
        d.text((20, y), line, fill=(170, 170, 170), font=f_foot)
    canvas.save(out_p, "PNG")
    print("R4 compare saved", out_p, canvas.size)
    PY

## 실행 명령·소요

- 빌더 2회(결정론): cd stage3 && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_master_v3.py (2회) → GLB a4425407c13dc41246c3601cb8d80e40 동일, build_meta a1d25add197a92cd16c914d3989087cc 동일, README 473e80b69367ab675a6828ca27b16f5c 동일. 빌드 출력: `CLAY_P3_V3_BUILD ok ... bytes=7106776 md5=a4425407c13dc41246c3601cb8d80e40 verts=40650 tris=63264 materials=17 images=4 textures=4 pbr_prims=11 height=1.0951 checks=30_all_pass`.
- measure 2회: cd stage3 && node tools/measure_clay_p3_rena_master_v3.mjs (2회) → 출력 diff 동일, `S0_GATE_SUMMARY pass=30 fail=0 total=30`.
- 스모크 2회(R4 최종 FIXED_MD5 고정 후): cd stage3 && /usr/bin/time -p bash smoke_teaser_clay_p3_rena_master_v3.sh → 1회 rc=0 real 5.66 s (render_ms 1080p=766/803 portrait=308), 2회 rc=0 real 5.27 s (render_ms 1080p=780/763 portrait=306); 둘 다 CLAY P3 RENA MASTER_V3 SMOKE OK, 46 ok / 0 FAIL, texture_bytes 51,352,912 ≤ 134,217,728.
- (R4 내 반복 2회: iter1 빌드·렌더 → PIL 샘플·확대 크롭 검사에서 입술 사이 피부 띠(~2 mm)·입꼬리 구슬·승모근 파츠 피부 렌즈·앞락 2가닥 상의 뚫림(갈색 삼각형)·머리 과포화 오렌지·입술 B 부족 발견 → 빌더 수정(접근 변경 유지) → iter2 빌드·렌더·샘플 → 확정.)

## 렌더 색 샘플링(PIL) — iter1 → iter2, 마스터 같은-마스크 대조

front_master_1280x1600.png에서 PIL/numpy로 샘플. 머리는 마스크 2종으로 렌더와 마스터 candidate.png에 **동일 적용**(가정: R3까지 쓰던 목표 (173,111,76)은 이전 기준값이므로 R4는 같은-마스크 실측을 목표로 사과-대-사과 비교):
- narrow 마스크 R>90·G<0.72R·B<0.55R: cap-top (0..0.22H, 0.20..0.80W), 앞락 좌/우 (0.36..0.62H, 0.20..0.34W / 0.66..0.80W), whole (0.15..0.85W).
- broad 마스크 R>110·G<0.80R·B<0.68R, 같은 ROI.
- 피부 이마 (560..720, 180..270) 중앙값 · 입술 (540..720, 690..730) 중앙값 · 상의: R3 ROI (720..820, 1250..1350)는 R4 앞락이 지나가 상의가 아니므로 **클리어 패치 (640..760, 1350..1450) 중앙값**으로 변경(가정·문서화).

| 대상 | 목표(RGB, 출처) | R4 iter1 (#D18F5E / #FFA38E) | R4 iter2 최종 | 최종 albedo |
| --- | --- | --- | --- | --- |
| 머리 narrow cap / 앞락 L·R / whole | 마스터 같은 마스크: (156.4,78.2,43.9) / (146.4,70.8,37.3)·(153.5,77.0,42.6) / (161.3,86.8,51.8) | (162.9,85.2,27.6) / (154.5,74.3,20.2)·(159.0,79.4,25.2) / (165.9,88.3,35.4) | **(158.6,80.4,53.0) / (149.6,69.4,43.6)·(154.6,74.9,47.7) / (161.5,83.7,55.5)** | **#CC8B78** (iter2) |
| 머리 broad cap / 앞락 L·R / whole | 마스터: (169.4,93.2,58.1) / (154.9,77.5,42.8)·(162.3,84.2,48.5) / (172.8,99.8,65.4) | (181.1,110.9,59.6) / (160.0,81.7,29.1)·(159.0,79.5,25.3) / (178.3,106.0,57.1) | **(178.1,107.5,77.4) / (155.6,77.2,50.4)·(154.7,75.0,47.8) / (174.4,101.7,72.0)** | #CC8B78 |
| 피부 이마 | (231,168,130) (R3 기준) | (222,169,133) | (222,169,133) | #FFB59A (R3 유지, R −9 잔여) |
| 상의(클리어 패치) | (217,167,151) (R3 기준) | — (구 ROI는 앞락) | (218,178,163); 하부 패치 (600..760,1480..1560) (216,176,161) | #FCC2B6 (R3 유지, G/B +11~12 잔여) |
| 입술 | (189,91,72) (R3 기준) | (187,90,61) | **(186,90,76)** | **#FFA39A** (iter2) |
| 홍채 외곽/내부 | 올리브 외륜 + amber 내부 (리뷰 지적) | #85803F / #B87F36 | #85803F / #B87F36 | 외곽 #85803F (R4, S0 #72501E 보존), 내부 #B87F36 (R3, S0 #5E451D 보존) |

- 2회에서 확정(머리: iter1 #D18F5E → iter2 #CC8B78; 입술: iter1 #FFA38E → iter2 #FFA39A; skin/top/iris-inner는 R3 유지). 잔여: 머리 cap-top broad는 렌더 조명으로 마스터보다 밝고, 마스터 같은-마스크 narrow 대비 최종 Δ는 cap (+2,+2,+9), 앞락 (+3,−1,+6)/(+1,−2,+5), whole (+0,−3,+4) 수준. 입술은 B +4. 상의 샘플은 G/B +11~12 남음(알베도 미변경).
- albedo 보정 사유·새 목표 hex는 measure 헤더·출력 주석, builder P3_BASE 주석·build_meta.albedo_render_match, 설계 문서 R4 기록에 명시(S0 실측 hex는 S0.hex·meta에 보존; color_all17_exact 게이트는 R4 목표 hex 검사). 씬 GRADE/LIGHT/clay 무수정.

## reviewer R3 지적 5건 해결/잔존 판정 (전 R4 뷰 PNG·R4/R3 compare 직접 열람, iter1·iter2 확대 크롭 확인)

| # | 지적 | 판정 | 근거·관찰 |
| --- | --- | --- | --- |
| 1 | 긴 중안부·평평한 볼·각진 턱/코끝 | **해결(부분)** | 이목구비 수직선 재구성: eye_line/faceH 0.5583(S0 0.558), nose_len/faceH 0.2085, lips_y 0.203(S0 0.211±0.03). head_wide 초타원(p=2.6) 하부 전환+2단 jaw cut+볼/광대/하부볼/턱/턱끝 분리 relief, head 128×80. measure chin_lower/faceW 0.2165·jaw30/faceW 0.3054(S0 밴드 내), builder nose 돌출 0.0298≤0.030·연속. frontLower·front_master·side에서 둥근 턱끝·풀어진 볼·코끝 볼 확인. 잔존: 얼굴 전체 길이·좁은 인상(faceW/faceH 0.7866), 코끝·콧구멍 디테일이 마스터보다 단순. |
| 2 | 가는 앞락 끈·판처럼 뭉친 정수리 | **해결(부분)** | 락 20개(링 8 + 중간 6 + 얼굴 프레임 6=3/측, r0 0.027–0.037, end 0.46–0.50 chunky tips), 캡 볼륨·커버 강화, auburn-copper #CC8B78(마스터 같은-마스크 근접). **iter2**: 앞락 6가닥 하단 웨이포인트 전방 이동으로 iter1의 상의 뚫림(갈색 삼각형 2개소) 제거 — front_master 크롭에서 깨끗한 상의 확인. 잔존: 마스터의 풍성한 적층 웨이브보다 물결 수·질감 단순, 락 끝이 가슴 중간에서 끝나 마스터(화면 하단까지)보다 짧아 보임, broad cap 샘플은 렌더 조명으로 약간 밝음. |
| 3 | 긴 원통 목·목 옆 비움 | **미달(부분 — 게이트 충돌 명시)** | 크루넥 torus 0.094/0.0175 @ z 0.4715(top 0.4885→0.4890, +0.5 mm), 소매 캡 z 0.478→0.486(+8 mm), 안쪽 앞락 2가닥이 목 옆 하강, 목 lathe 하부 확폭 유지. **iter1의 별도 승모근(trapezius) skin lathe는 크루넥 앞에 피부 렌즈로 삐져나와 iter2에서 제거**(충돌·시각 악화). **게이트 충돌**: neck_len/faceH = 0.4039 (S0 하한 0.400 → 칼라 top 최대 0.4905, 여유 1.5 mm=0.005×0.3912), 게이트 미완화로 추가 상향 불가. 잔존: 앞목 노출·원통 인상. |
| 4 | 얇은 단일 색면 입술·미소/아래입술 소실 | **해결** | 두 롤 연결: 윗입술 0.8 mm 앞 overhang(경계 음영), z ~6 mm 겹침(전폭), 아랫입술 더 두껍게(0.0108/0.0080), 입꼬리 lift 7.5 mm, 입꼬리 접합 롤 0.0060→0.0046 m·입술 앞면 뒤 매립. **iter1의 두 롤 사이 피부 틈(~2 mm)·구슬 입꼬리는 iter2에서 수정** — 8× 확대 크롭에서 피부 픽셀 없음 확인. 렌더 (186,90,76) vs 목표 (189,91,72). 잔존: 경계가 어두운 음영선보다 밝은 융기선으로 읽힘, 입꼬리 미세 요철. |
| 5 | 짙은 갈색 외륜·흰자 밖 홍채 돌출 | **해결(부분)** | 홍채 외곽 **#85803F**(올리브 그린-브라운)·내부 #B87F36(amber), R4 그라디언트 텍스처(밝은 중심 → 밝음~짙은 올리브 외곽 + 섬유 + 얇은 림버스 링, std 36.763). 스택 축소(rim 0.0212/0.0032/0.0217, outer 0.0190/0.0034/0.0211, inner 0.0124/0.0026/0.0128, pupil 0.0070, highlight 0.0018), sclera 0.0206. 홍채 중심 유지(IPD/faceW 0.5001, IPD 0.1539). front/frontLower/view34에서 올리브 외륜·amber 내부·동공·하이라이트가 흰자·눈꺼풀 안에 정렬. 잔존: irisDia/IPD 0.2732(S0 밴드 0.270–0.320 하단 근접)·마스터보다 작고 흰자 노출이 많음. |

## 회귀 금지(R3 유지) 확인

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| 양안 정면 시선 | 유지(통과) | front_1080p·frontLower·view34 (홍채 중심 IPD 0.5001) |
| 단일 아치 눈썹 노출 | 유지(통과) | brow_above_eye 0.1716(S0 0.169±0.045), front_1080p·view34 |
| 양쪽 스터드 노출 | 유지+개선(통과) | earring 336 tris, front_master·view34·side |
| 주근깨 크기 축소 | 유지+대비 상향(통과) | sigma 0.70–1.40 유지, alpha 0.30–0.56, core (186,168,138); nonwhite 3,404 px(영역 1522/833/320/608); front_1080p·frontLower |
| 머리끝 테이퍼 | 유지(통과) | measure hair_taper 0.596(밴드 0.50–0.70), end factor 0.46–0.50 |
| 틈 없는 입술 표면 | 유지(iter1 회귀 → iter2 복원, 통과) | 8× 확대 크롭에서 롤 사이 피부 없음; front_1080p·frontLower·side |
| 가르마 두피 노출 해소 | 유지(통과) | front_master·view34 상단 두피 없음 |
| 안테나 제거 | 유지(통과) | fine 8개 ring 락 표면 밀착, 전 뷰 가닥 튐 없음 |
| 정량 게이트 30/30 | 유지(통과) | measure 2회 diff 동일 |

## 게이트 표 (형상/얼굴 부품/표면/정량·결정론)

### 형상

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 실루엣·턱·코·볼 볼륨 | **미달(부분 — 개선)** | stage3/artifacts/clay_p3/rena_master_v3/frontLower_1080p.png, front_master_1280x1600.png, side_1080p.png |
| 락 물결·가르마·앞머리 커버리지 | **미달(부분 — 개선)** | front_master_1280x1600.png, view34_1080p.png, side_1080p.png |
| 목 가림 | **미달(부분 — 게이트 충돌 명시)** | front_master_1280x1600.png, frontLower_1080p.png |
| 어깨·크루넥 | **통과**(iter2 크루넥 앞 피부 렌즈·상의 뚫림 제거 확인) | front_master_1280x1600.png, view34_1080p.png |

### 얼굴 부품

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 눈썹 단일 아치 노출 | **통과** | front_1080p.png, view34_1080p.png |
| 홍채 내부/외부 구분·동공·하이라이트·정면 시선 | **통과**(올리브 외륜·amber 내부 확인; 크기는 마스터보다 작음 — 부분) | front_1080p.png, frontLower_1080p.png, view34_1080p.png |
| 입술 로즈 미소와 틈 없음 | **통과**(아랫입술 볼륨·미소·틈 없음; 경계는 밝은 융기선) | front_1080p.png, frontLower_1080p.png, side_1080p.png |
| 진주 스터드 2개 노출 | **통과** | front_master_1280x1600.png, view34_1080p.png, side_1080p.png |

### 표면

| 항목 | 판정 | 근거 PNG |
| --- | --- | --- |
| 주근깨 작고 선명한 분포 | **통과**(대비 상향, 마스터보다 약간 적음) | front_1080p.png, frontLower_1080p.png |
| 무광 질감 | **통과**(clay grain) | front_1080p.png, view34_1080p.png |
| 이음새 없음 | **통과(부분 — 정수리 락 겹침·캡-락 미세 경계 잔존)** | view34_1080p.png, side_1080p.png |
| 전체 색톤 | **통과**(개선 — auburn-copper·올리브 홍채·로즈 입술; 피부 R −9, 상의 G/B +11~12 잔여) | front_master_1280x1600.png, pilot_12s_v1/remodel_v3/preview_r4/compare.png |

### 정량·결정론

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| measure fail=0 | **통과** — S0_GATE_SUMMARY pass=30 fail=0 total=30 (2회 diff 동일) | measure stdout |
| 빌더·스모크 2회 md5 동일 | **통과** — GLB·meta·README 2회 동일, 스모크 2회 2렌더 md5 동일·FIXED 5장 일치 | 빌더/스모크 로그 |
| 삼각형·텍스처 상한 | **통과** — 63,264 ≤ 70,000 · height 1.09512 · 4 images ≤1024 · texture_bytes 51,352,912 ≤ 134,217,728 | build_meta·스모크 |
| 기준선 파일 불변 | **통과** — candidate 2c9eef7de4f6972e66872187c9913be5 · metrics 34b7c1ee20f0d055e62ef95d4d632855 · master_v1 2d71d0329533e4b3bc38d375ee0c0841 · color1 a8789e9c4c693700a2cd78dfad83e60d | md5 |

- **게이트 충돌 명시**: S0 neck_len/faceH 하한 0.400(현재 0.4039, 칼라 top 0.4890 / 최대 0.4905 → 여유 1.5 mm) 때문에 칼라를 더 올려 앞목을 가리는 접근 불가. 게이트는 완화하지 않았고, 목 폭·크루넥 밴드 두께(+0.5 mm)·어깨선 상향(+8 mm)·목 옆 앞락으로만 대응했다. 추가로 S0 iris_dia/IPD 밴드(0.270–0.320) 하단 근접(0.2732)으로 세로 홍채 추가 축소 불가 → 가로 반지름으로 축소.

## 첫 컷(front master) · 마스터·R3 대비 달라진 점 3줄

- **첫 컷(front master)**: stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (md5 60fe683858b617e5c2a080d2bd3d2dbe). 대조: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r4/compare.png (md5 ea580a24e97b7483d9645793a045468b); R3 compare는 preview_r3/compare.png (b925b4d771dd3c9711f58f6d6d5f4f18).
- 달라진 점 1: **머리** — R3 18개 밝은 코퍼 락에서 R4 20개(링 8+중간 6+얼굴 프레임 6=3/측) 두꺼운 S자 락·강화된 정수리 볼륨·auburn-copper #CC8B78(마스터 같은-마스크 샘플에 근접)로 바뀌었고, 앞락 6가닥이 상의 앞으로 빠져나와 가슴 위를 덮는다; 다만 마스터의 적층 웨이브 질감·길이보다 단순·짧다.
- 달라진 점 2: **얼굴** — 이목구비 수직선이 S0 마스터 비율로 이동(눈선 0.5583·코끝 0.2085·입술 0.203), 초타원 턱끝+광대·하부볼 분리 볼륨으로 턱·볼이 둥글어졌고, 홍채는 올리브 외륜 #85803F+amber 그라디언트로 축소·정렬됐으며, 입술은 피부 틈 없는 두 롤(아랫입술 볼륨·입꼬리 7.5 mm 상승)로 미소가 읽힌다.
- 달라진 점 3: **목·상의** — 크루넥 밴드가 두꺼워지고(상단 0.4890)·어깨 캡이 올라갔으며(0.486) 깨끗한 크루넥이 됐다(iter1 승모근 피부 렌즈·앞락 뚫림 삼각형 제거); 다만 목 길이는 S0 게이트 하한(0.4039 vs 0.400)으로 잔존한다.

## Blood 큐 판정

- R1~R3와 동일: tools/blood/smoke_runner.blood 화이트리스트에 이름이 없어 Blood 경유 실행 불가(읽기 전용, 확장 금지). 정본은 bash smoke_teaser_clay_p3_rena_master_v3.sh이며 이 문서의 검증은 bash 스모크다.

## 검증 기록

- 빌더 2회: GLB a4425407c13dc41246c3601cb8d80e40 동일(7,106,776 B, 63,264 tris, 40,650 verts, height 1.09512, checks 30/30), build_meta a1d25add197a92cd16c914d3989087cc 동일, README 473e80b69367ab675a6828ca27b16f5c 동일.
- measure 2회: 출력 diff 동일, S0_GATE_SUMMARY pass=30 fail=0 total=30 (color_all17_exact R4 17hex, faceW/H 0.7866, chin_lower 0.2165, jaw30 0.3054, eye_line 0.5583, ipd 0.5001, iris_dia 0.2732, pupil 0.1101, brow_above 0.1716, neck_len 0.4039, neck_width 0.3718, nose_len 0.2085, lips_w 0.4147, lips_y 0.203, hair_len 2.2154, hair_taper 0.596 전 PASS).
- 스모크 2회(FIXED 고정): rc=0 ×2, CLAY P3 RENA MASTER_V3 SMOKE OK, 4뷰 1920×1080 + 세로 1280×1600 2회 렌더 md5 동일 & FIXED md5 일치(front 1cc759c4… · 34 cf98c126… · side 342c9014… · frontLower 2788d1a3… · portrait 60fe6838…), 46 ok / 0 FAIL, js_log 계약(GLTF prims=17, PBR prims=17 pbr=11 textures=4, CLAY11, POSTFX_HDR, finish/shadow 없음) 통과, texture_bytes 51,352,912 ≤ 134,217,728.
- 렌더 전후 GLB md5 불변(a4425407c13dc41246c3601cb8d80e40); 보존 GLB 불변식(원본 4 + P2 r1/r2/r3 + P3 preserved + master_v1/master_v3) 통과. 기준선 candidate 2c9eef7d… · master_metrics 34b7c1ee… · rena_master_v1 2d71d032… · rena_color1 a8789e9c… 불변.
- 스모크 meta 게이트(R4 iter2): contract v3, palette 14 hex R4 iter2 targets, checks 30/30, freckles=true, iris inner #B87F36(S0 #5E451D kept)·outer #85803F(S0 #72501E kept), 17 prims/4 images/4 textures/11 pbr, tris 63264/height 1.09512, stage_status 승인 대기, GLB baseColorTexture refs 통과; prim 17쌍 meta==GLB 통과.
- 모든 R4 뷰 PNG 5장·compare R4·R3 compare 직접 열람, iter1·iter2 확대 크롭(입술 8×, 크루넥, 4뷰 시트) 확인 후 판정. 정리: 스모크 데몬 shutdown·sock 삭제, run/clay_p3_master_v3_smoke_root·로그·임시 파일 삭제. git status --short는 v3 파일만(추적 파일 수정 0).

## 판정

- **사용자 시각 승인 대기** — R4 보정 프리뷰(접근 변경, iter2) 렌더·검증 완료. 완료·일치 선언 아님. 최종 판정은 메인 에이전트가 compare 직접 대조 후 한다.
