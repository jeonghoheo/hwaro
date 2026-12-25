# 파일럿 12초 v1 — 레나 마스터 v3 (수준 3 재구축) R1 프리뷰: 사용자 시각 승인 대기

- **상태: 사용자 시각 승인 대기 (preview r1, v3)** — 프리뷰 렌더·검증 완료. **완료 아님·P0 통과 아님·시각 승인 아님.** 빌더·GLB·씬 색보정은 이번 라운드에서 수정하지 않았다(시각 결함은 기록만, 보정은 사용자 판정 후 다음 라운드).
- **날짜**: 2026-12-25
- **대상 GLB**: stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb (md5 1df31f8a9105f16752c74ac8296c0d1e, 6,831,456 B, 17 prims, 4 textures, 52,452 tris, height 1.09512 m). 렌더 전후 md5 불변.
- **마스터 레퍼런스**: stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png (1122×1402, md5 2c9eef7de4f6972e66872187c9913be5)
- **계약 문서**: docs/design/pilot-12s-v1-remodel-v3-r1.md (v3 계약·스파이크 근거) · docs/design/pilot-12s-v1-remodel-v1.md (S0 수치) · docs/review/pilot-12s-v1-remodel-v1-r1.md (G1 결함 목록)
- **필수 문구**: **사용자 시각 승인 대기**.

## 신규 산출물 (이번 라운드)

| 종류 | 경로 |
| --- | --- |
| 씬 | stage3/scenes/teaser_clay_p3_rena_master_v3.js |
| 스모크 | stage3/smoke_teaser_clay_p3_rena_master_v3.sh |
| 프리뷰 PNG | stage3/artifacts/clay_p3/rena_master_v3/front_1080p.png (faceFront, 1920×1080, md5 3d765f9e72f46a854aca9d163f3f2ea7) |
| | stage3/artifacts/clay_p3/rena_master_v3/view34_1080p.png (face34, 1920×1080, md5 10a2a92bdb2b0f49eaabb7b38e858606) |
| | stage3/artifacts/clay_p3/rena_master_v3/side_1080p.png (faceSide, 1920×1080, md5 e4f9fd2cee41803a24f7e4728ef4de25) |
| | stage3/artifacts/clay_p3/rena_master_v3/frontLower_1080p.png (faceFrontLower, 1920×1080, md5 24d1dfe5902d5842852a91b6ba975103) |
| | stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (faceFrontMaster, 1280×1600, md5 a74ec71d8a62e2a1fe9cc62e3c060f90) |
| | stage3/artifacts/clay_p3/rena_master_v3/result.json · result_portrait.json (스모크가 복사) |
| 마스터 대조 | stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r1/compare.png (2324×1568, 3,126,191 B, md5 6de0c911c54dd50853442e953196f56b; 왼쪽 마스터 / 오른쪽 faceFrontMaster 렌더) |
| 이 문서 | docs/review/pilot-12s-v1-remodel-v3-r1.md |

- 기존 파일 무수정: 기존 씬·스모크·빌더·measure·GLB(rena_master_v1·rena_color1 등)·문서·런타임. 신규는 위 표와 이 문서뿐.
- 스모크 계약 변경(사유 기록): v1 스모크는 build_meta의 freckles.implemented=false를 기대했으나, v3 빌드는 주근깨를 head baseColorTexture로 **실제 구현**했고 build_meta 값이 freckles.implemented=true(freckle 1024², 230 blobs, GLB freckle stats: forehead 9145 / nose 5202 / cheek_left 2255 / cheek_right 3675 nonwhite px)이므로 v3 스모크는 이 실제값을 기대한다. 그 외 v3 계약 게이트: prim 17, 텍스처 4장(clay_normal 1024 · fiber_normal 1024 · freckle 1024 · iris 512), baseColorTexture 참조(head→freckle, eye_iris→iris, eye_iris_inner→iris, 공유 texture index), normalTexture 재질 11, iris 내부 #5E451D 슬롯, texture_bytes 상한 134,217,728 유지.

## 실행 명령·소요

- 스모크 1회차(최초 md5 채취, FIXED_MD5=PENDING): cd stage3 && /usr/bin/time -p bash smoke_teaser_clay_p3_rena_master_v3.sh → rc=0, 마지막 줄 CLAY P3 RENA MASTER_V3 SMOKE OK, real 8.54 s; render_ms 1080p=900/793, portrait=316, texture_bytes=51,352,912.
- FIXED_MD5 고정: 4뷰 3d765f9e…/10a2a92b…/e4f9fd2c…/24d1dfe5…, 세로 a74ec71d….
- 스모크 2회차(최종, 고정 md5 일치 확인): cd stage3 && /usr/bin/time -p bash smoke_teaser_clay_p3_rena_master_v3.sh → rc=0, 마지막 줄 CLAY P3 RENA MASTER_V3 SMOKE OK, real 6.32 s; render_ms 1080p=858/760, portrait=329, texture_bytes=51,352,912 (상한 134,217,728, 장면 그림자 없음).
- S0/v3 게이트 재확인: cd stage3 && node tools/measure_clay_p3_rena_master_v3.mjs → S0_GATE_SUMMARY pass=30 fail=0 total=30.
- compare.png 생성 명령(정확히 이 heredoc, stage3에서 실행; 외부 전송·생성 모델 없음, 렌더 자체는 합성·보정하지 않고 리사이즈 후 나란히 라벨만 합성):
    cd stage3 && python3 - <<'PY'
    from PIL import Image, ImageDraw, ImageFont
    import os
    root = "/Users/heojeongho/Desktop/My/hwaro/stage3"
    master_p = os.path.join(root, "artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png")
    render_p = os.path.join(root, "artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png")
    out_p = os.path.join(root, "artifacts/pilot_12s_v1/remodel_v3/preview_r1/compare.png")
    TW, TH = 1120, 1400
    W, H = 2324, 1568
    canvas = Image.new("RGB", (W, H), (32, 32, 34))
    d = ImageDraw.Draw(canvas)
    def font(sz):
        for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
            if os.path.exists(p):
                try: return ImageFont.truetype(p, sz)
                except Exception: pass
        return ImageFont.load_default()
    f_title, f_label, f_foot = font(24), font(20), font(18)
    master = Image.open(master_p).convert("RGB").resize((TW, TH), Image.LANCZOS)
    render = Image.open(render_p).convert("RGB").resize((TW, TH), Image.LANCZOS)
    canvas.paste(master, (20, 64))
    canvas.paste(render, (1184, 64))
    d.text((20, 18), "RENA MASTER v3 - PREVIEW R1: master candidate.png (left) vs rena_master_v3.glb render (right, same framing, no colour correction)", fill=(235, 235, 235), font=f_title)
    d.text((20, 1474), "MASTER candidate.png (1122x1402, md5 2c9eef7de4f6972e66872187c9913be5) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    d.text((1184, 1474), "V3 RENDER front_master_1280x1600.png (md5 a74ec71d8a62e2a1fe9cc62e3c060f90) resized to 1120x1400", fill=(200, 200, 200), font=f_label)
    d.text((20, 1516), "hwaro clay P3 rena master_v3 (GLB md5 1df31f8a9105f16752c74ac8296c0d1e) | faceFrontMaster fov26 D=1.753 EYE=0.695 | GRADE/LIGHT/clay identical to v1 G1 | status: user visual approval pending", fill=(170, 170, 170), font=f_foot)
    canvas.save(out_p, "PNG")
    print("compare saved", out_p, canvas.size)
    PY
- 씬 조건: v1 마스터 씬과 동일(fov 26, D 1.13/EYE 0.86, 34° az, side [D,EYE,0], frontLower D 0.95/EYE 0.78, portrait D 1.753/EYE 0.695, GRADE aa1/exposure 1.12/aces/bloom0/brightness1.03/contrast1.06/saturation1.00/vignette0.08, LIGHT dir[-0.45,0.55,0.70]/intensity1.25/ambient0.42/shadow false, clay toon bands3/softness0.50/wrap0.55/grain0.050/grainScale16/rim0.30, clear 동일). 씬 색보정 없음.
- Blood 큐: tools/blood/smoke_runner.blood는 읽기 전용 제약이며 화이트리스트에 smoke_teaser_clay_p3_rena_master_v3 이름이 없다. 확장하지 않았고 실행하지 않았다. **정본은 bash smoke**(이 문서의 검증은 bash 스모크).

## baseColorTexture 실제 표시 확인 (직접 육안, front_1080p 확대 포함)

- **표시됨**: 
  - 주근깨(freckle): front_1080p·frontLower_1080p·view34_1080p·front_master에서 이마·코·양 볼에 갈색 반점이 실제로 보인다. head UV(마스터 픽셀 정면 평면)가 마스터 4영역(이마·코·볼 L/R)에 대응해 분포한다. 단, 크기가 크고 뿌옇다(아래 결함).
  - 홍채(iris): front_1080p 눈 확대에서 홍채 원판 안에 방사형 섬유 스트라이프와 바깥 림 어둠이 보인다(512 iris 텍스처의 방사 섬유·림버스 패턴이 렌더에 반영). 동공 원판·흰 하이라이트 점도 분리되어 보인다.
- 결론: 정적 스파이크 판정(clay 경로가 baseColorTexture 표시)이 실제 프레임에서 확인됐다. PBR 경로(head: normal+baseColorTexture)와 레거시 텍스처 경로(iris: baseColorTexture만) 모두 표시됨.

## 마스터 대조 체크리스트 (모든 뷰 PNG·compare 직접 열람)

| 항목 | 판정 | 근거(관찰) |
| --- | --- | --- |
| 실루엣 | **부분 미달** | frontLower에서 볼·둥근 턱은 보이나, 정면 얼굴이 여전히 길고 평면적이며 앞머리 락이 얼굴 양옆을 덮어 마스터의 넓은 이마·둥근 볼 실루엣이 가려짐. |
| 턱 | **통과(부분)** | frontLower에서 짧고 둥근 턱 확인, 뾰족 V턱 아님. 턱-목 경계 음영이 약해 경계가 다소 모호. |
| 목 가림 | **미달** | 목 밑 플레어·두꺼운 크루넥 밴드로 v1 원통은 개선됐으나 앞목(0.1615 m, 0.413×faceH)이 여전히 길게 노출됨. 마스터처럼 머리카락이 목 옆/앞을 감싸지 못함(앞 락은 어깨 앞에서 끊김). |
| 코 | **부분 미달** | frontLower에서 둥근 코끝·콧방울 윤곽은 보이나 콧대·콧구멍·콧방울 주름이 약해 넓고 평평한 클레이 덩어리 인상. 마스터의 작고 읽히는 코보다 큼. |
| 눈썹 단일 아치 | **미달(가림)** | 기하는 좌우 각 1개 아치형 테이퍼 리본(measure brow_components=2 PASS)이나, 얼굴 앞으로 내려온 face1/face2 락에 대부분 가려 정면·34°에서 짧은 막대 조각만 띄엄띄엄 보임. 단일 아치가 시각적으로 읽히지 않음. |
| 홍채 내부/외부 구분 | **부분 미달** | 홍채 텍스처 방사 섬유·림 링·내부 슬롯(#5E451D)/외곽(#72501E) 분리는 렌더에 존재(눈 확대에서 안쪽 원판과 바깥 섬유대 구분 가능). 그러나 두 색 차이가 약해 거의 단일 어두운 갈색으로 보이고 검은 림이 두꺼워 마스터의 밝은 호박-올리브 홍채 인상과 다름. |
| 동공 | **부분 미달** | 동공 원판·하이라이트 점(오른눈 위) 분리 표시. 그러나 눈동자 축이 바깥으로 돌아가 흰자위가 코 쪽(안쪽)에만 초승달로 보이는 외사시 인상 — 정면 응시가 아님(eye ellipsoid가 두개골 법선을 따라 외측 회전한 결과). |
| 주근깨 분포와 농도 | **표시 확인 / 부분 미달** | 이마·코·양 볼 4영역에 실제 표시(분포 일치). 그러나 점이 크고 가장자리가 넓게 번진 뿌연 반점(수도 적어 보임)으로, 마스터의 작고 촘촘한 연갈색 점과 농도·선명도가 다름. |
| 스터드 2개 | **부분 미달** | view34·side에서 오른쪽 귀 플레이트와 작은 회백색 스터드 1개 확인. 정면(front_master·front_1080p)에서는 양쪽 모두 앞머리 락에 가려 보이지 않음(마스터는 정면 양쪽 진주 스터드 노출). 무광 베이지로 진주 광택 없음. |
| 입술 | **미달** | 진홍~암적색 얇은 두 판이 가운데 피부색 틈을 남긴 채 벌어진 인상(부드러운 도톰 입술 아님), 오른쪽 끝단에 톱니형 메시 각짐, 미소는 약한 상승뿐. 로즈-핑크 아님. |
| 락 흐름과 가르마 | **미달** | 가운데 가르마 홈(캡 앞·뒤 메리디언 + PART_AZ -90)은 존재하나 정수리에서 가르마 틈이 벌어져 이마·두피 피부가 삼각형으로 노출(발가리마 인상). 락은 S-웨이브가 읽히지 않는 평평한 판자(리본)로 늘어지고 판 끝이 직각에 가깝게 잘려 겹침. |
| 캡 경계 | **미달** | 캡과 락/언더레이어 사이 계단형 경계·겹침 절단면이 34°·side 상단에서 두드러짐. 캡 상단 매끈 돔과 락 판의 이음새. |
| taper | **통과(기하)** | 락 end factor 0.38–0.42(measure PASS), 정면 앞 락 끝이 가늘어짐. 다만 판자 형태라 자연스러운 말림(컬)은 없음. |
| 무광 | **통과(부분)** | 광택·플라스틱 하이라이트 없음(무광). 노멀 grain이 거칠고 균일해 석고/스티로폼 질감, 피부 주황·머리 어두운 진홍(GRADE 상속, v1과 동일 조건). |
| 이음새 | **미달** | 락-캡 계단, 락 겹침 절단면, 가르마 틈 피부 노출, 입술 끝 톱니, 눈꺼풀-홍채 경계. 상의·어깨는 매끈해 큰 이음새 없음(개선). |
| 배경 | **조건부 통과** | front_master 배경 밝은 회색(약한 비네트)으로 마스터 #B7B5B3에 근사. 4뷰 클로즈업은 기존 color1의 어두운 clear 관례 유지. |
| 크루넥 | **부분 통과** | 두꺼운 크루넥 밴드(토러스)+핑크 상의 확인(v1 얇은 고리 대비 개선). 다만 밴드가 도넛처럼 목을 조르는 형태이고 상의 색이 마스터보다 흐리고 밝음. |
| 어깨 돌출 | **통과(개선)** | v1의 어깨·팔 별도 덩어리/절단 돌출 없음. 경사진 어깨와 매끈한 상의 실루엣 확인(front_master 하단). |
| 측면/34° 붕괴 | **부분 미달** | 메시 깨짐·구멍은 없음. 그러나 side에서 앞머리 락 판이 얼굴 옆·프로필을 가려 측면 얼굴이 읽히지 않고, 락 판 끝·겹침 계단·뒤 판자들이 두드러짐. 34°에서 락 판이 눈썹·관자를 덮음. 가는 thin 스트랜드가 머리 위/뒤로 튀어나옴(안테나). |

## 정량 게이트 판정

- node tools/measure_clay_p3_rena_master_v3.mjs → **S0_GATE_SUMMARY pass=30 fail=0 total=30** (S0 21 유지 + v3 9, 프리뷰 라운드 재실행에서도 동일).
- 빌드 메타 계약(스모크 1b): contract v3, p3_round master_v3, palette 14 hex, S0 approval/source, checks 30/30, freckles=true(v3 실제값), iris inner #5E451D, 17 prims / 4 images / 4 textures / 11 pbr prims, stage_status "승인 대기" 포함, GLB md5 일치 통과. prim 17쌍 meta==GLB 통과.

## 시각 결함 목록 (이번 라운드 미수정, 기록만)

1. **가르마 틈 두피 노출**: 정수리 가운데 가르마에서 캡이 벌어져 이마·두피 피부가 삼각형/사각형 조각으로 보임(front_master·front_1080p 상단, compare 우측 상단). 발가리마·헬멧 분할 인상.
2. **눈(시선·홍채)**: 눈동자가 외측으로 치우쳐 흰자위가 안쪽에만 초승달로 보임(외사시 인상). 홍채 내부/외부 색 구분 약함, 전체 어두운 갈색, 검은 림·눈꺼풀 피부 롤이 두꺼워 마스터의 밝은 호박-올리브 눈과 다름.
3. **눈썹 가림**: 단일 아치 리본이 얼굴 앞으로 내려온 락 판에 가려 정면·34°에서 보이지 않거나 끝 조각만 보임.
4. **락이 판자(리본)**: 물결(S-wave) 없이 평평한 판이 직선으로 늘어지고 끝 절단면이 겹층처럼 보임. 캡·락 root 경계의 계단 이음새(34°·side).
5. **thin 스트랜드 안테나**: 가는 실(strand)이 머리 위·뒤로 곧게 튀어나옴(front_1080p 좌우 상단, view34 우상단, side 우측).
6. **주근깨 과대·뿌연 얼룩**: 점이 크고 번져 얼굴이 얼룩진 패치처럼 보임. 마스터의 작고 촘촘한 점 아님.
7. **입술**: 얇은 진홍 판 + 가운데 피부색 틈(벌어진 홈), 오른쪽 끝 톱니 각짐, 미소 약함.
8. **정면 스터드 가림**: 앞머리 락이 양쪽 귀·스터드를 정면에서 가림(34°·side에서만 1개 보임).
9. **코**: 넓고 평평한 덩어리, 콧구멍·콧방울 주름 약함.
10. **목**: 앞목이 길게 노출(락이 목을 감싸지 않음).
11. **질감·색**: 노멀 grain 거침(석고/스티로폼), 피부 강한 주황·머리 어두운 진홍(GRADE/LIGHT 상속 — v1과 동일 조건이며 이번 라운드에서 씬 색보정 금지).
12. **상의**: 크루넥 밴드가 도넛처럼 두껍고 목을 조름, 상의 색 흐림.

## 첫 컷(front master) PNG 경로 · 달라진 점 3줄

- **첫 컷(front master)**: stage3/artifacts/clay_p3/rena_master_v3/front_master_1280x1600.png (faceFrontMaster, 1280×1600, md5 a74ec71d8a62e2a1fe9cc62e3c060f90). 마스터 대조: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r1/compare.png (md5 6de0c911c54dd50853442e953196f56b).
- 달라진 점 1: **머리** — v1 G1의 매끈 캡+곧은 커튼·가르마 없음에서 가운데 가르마 캡+14개 swept 락 구조로 바뀌어 가르마와 락 분리가 생겼으나, 락이 물결 없는 평평한 판자로 얼굴 앞까지 내려와 눈썹·귀·스터드를 가리고, 가르마 틈으로 두피가 노출되며, 가는 스트랜드가 안테나처럼 튀어나온다.
- 달라진 점 2: **얼굴** — v1에 없던 주근깨가 이마·코·양 볼에 실제 표시(baseColorTexture)되고 짧고 둥근 턱·볼 윤곽·홍채 방사 텍스처·내부 슬롯이 보이나, 주근깨는 크고 뿌옇고, 홍채는 내부/외부 구분이 약하며 눈이 바깥으로 쏠려 보이고 눈썹 아치는 락에 가려 안 보인다. 입술은 여전히 진홍 얇은 판+가운데 틈.
- 달라진 점 3: **목·상의** — v1의 원통 목+얇은 칼라 고리+돔 상의·절단 팔에서 목 밑 플레어+두꺼운 크루넥 밴드+경사 어깨의 매끈한 상의로 개선(어깨 돌출 없음); 다만 앞목은 여전히 길게 노출되고 상의 색은 더 흐리다.

## Blood 큐 판정

- tools/blood/smoke_runner.blood 존재(읽기 전용). 신규 smoke_teaser_clay_p3_rena_master_v3 이름은 화이트리스트에 없어 Blood 경유 실행 불가(확장 금지). 본 계약의 정본은 bash smoke_teaser_clay_p3_rena_master_v3.sh이며 이 문서의 검증은 bash 스모크다.

## 검증 기록

- bash smoke_teaser_clay_p3_rena_master_v3.sh (stage3): rc=0, 마지막 줄 **CLAY P3 RENA MASTER_V3 SMOKE OK**; 4뷰 1920×1080 각각 2회 렌더 md5 동일 + FIXED_MD5 일치(3d765f9e…/10a2a92b…/e4f9fd2c…/24d1dfe5…), 세로 1280×1600 2회 렌더 md5 동일 + FIXED_PORTRAIT_MD5 일치(a74ec71d…), 4뷰 서로 상이, dims 검증, js_log 계약(v3 GLTF load prims=17 bytes=6831456, GLTF_PBR prims=17 pbr_prims=11 textures=4, 4뷰+portrait frame 라인, CLAY11, POSTFX_HDR, finish/shadow 없음), texture_bytes 51,352,912 ≤ 134,217,728.
- 렌더 전후 GLB md5: master_v3 1df31f8a9105f16752c74ac8296c0d1e 불변, master_v1 2d71d0329533e4b3bc38d375ee0c0841 불변, color1 a8789e9c4c693700a2cd78dfad83e60d 불변, candidate.png 2c9eef7de4f6972e66872187c9913be5 불변. 보존 GLB md5 불변식(원본 4 + P2 r1/r2/r3 + P3 proto/loop1/loop2/face1/face2/face3/face3_turn/color1/master_v1/master_v3) 전부 통과.
- build_meta 계약(v3): 30/30, freckles.implemented=true, iris inner #5E451D, prim 17쌍 meta==GLB 통과.
- measure 재실행: S0_GATE_SUMMARY pass=30 fail=0 total=30.
- 모든 뷰 PNG(front_1080p·view34_1080p·side_1080p·frontLower_1080p·front_master_1280x1600)와 compare.png 직접 열람·판정 완료.
- 정리: 스모크 데몬 shutdown·sock 삭제(trap), run/clay_p3_master_v3_smoke_root·로그·임시 파일 삭제. git status --short는 이번 신규 v3 파일만.

## 판정

- **사용자 시각 승인 대기** — 프리뷰 r1 렌더·검증 완료. 시각 결함은 위 목록에 기록만 했고 빌더·GLB·씬 색보정은 수정하지 않았다. 보정은 사용자 판정 후 다음 라운드에서 진행한다. P0 완료 아님.
