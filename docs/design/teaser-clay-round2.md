> 2026-12-17: 이 문서는 2차 POC 기록이며 최신 상태는 `docs/design/teaser-clay-round3.md`를 본다.
# 티저 클레이 캐릭터 2차 — 레나 클레이 흉상 POC 2차 (2026-12-16)

- 상태: **2차 POC 시각 검토 반영(비율·색·촉감 조정) 완료 — 스모크 통과, 사용자 시각 판정 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay` (브랜치 `feat/teaser-clay`, 기준 `main` `f05f6c7`)
- 관련: `docs/design/teaser-clay-round1.md`(1차 역사 기록), `docs/design/teaser-plan.md`(레나 "초록/헤이즐 눈", 홍채 `[0.39,0.63,0.39]` 계열), `docs/design/character-anatomy-spec.md`("레나 헤이즐/그린 홍채"), `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 피드백과 최종 반영 내역

### 1-1. 1차 피드백(유지 사항)

| # | 피드백 | 반영(유지) |
| --- | --- | --- |
| 1 | 머리띠 제거 | `headband` 토러스 파트·`HEADBAND_Z` 상수·필수 그룹 문구 제거(새 장식 없음). 머리카락은 크라운 클린 상태. 계약 `headband_absent` 유지. |
| 2 | 눈색이 검정 단색이 아니라 레나의 헤이즐/그린 | `clay_eye` 검정 타원 제거. 얼굴 법선(`n.to_track_quat('-Y','Z')`, 로컬 -Y=바깥)에 정렬된 레이어드 타원체 5겹: 흰자 `clay_sclera #F8F0E4` → 올리브 림 `clay_iris_rim #3F4D33` → 헤이즐/그린 홍채 `clay_iris_hazel #7FA25C` → 따뜻한 짙은 갈색 동공 `clay_pupil #2B211C` → 진주 하이라이트 `clay_pearl #FFF7E8`. 파트명 `sclera_r/l`, `iris_rim_r/l`, `iris_r/l`, `pupil_r/l`, `eye_hi_r/l`. 눈 레이어 5재질은 roughness 0.84~0.95, metallic 0, 노멀맵 없음(매끈). |
| 3 | 부드러운 질감·미세 클레이 지문·섬유 촉감 | 결정론적 임베드 노멀맵 2장(1024×1024)을 GLB에 넣고 기존 Stage 11 PBR clay normal 경로로 렌더(엔진 수정 0). §2 참조. |

### 1-2. 2차 메인 시각 검토 반영(이번 조정)

| # | 검토 지적 | 반영 |
| --- | --- | --- |
| a | 눈이 너무 작고 고립돼 보임 | 눈 5겹 구조·재질·얼굴 법선 정렬 유지, 약 **1.15배 확대**. 중심 `x = ±0.105`, `EYE_Z = 0.905 + HEAD_LIFT = 0.955`. 로컬 반지름: 흰자 `(0.039, 0.011, 0.038)`, 올리브 림 `(0.0258, 0.0045, 0.0315)`, 헤이즐/그린 홍채 `(0.0208, 0.0040, 0.0266)`, 동공 `(0.0100, 0.0030, 0.0136)`, 진주 하이라이트 `(0.0052, 0.0018, 0.0060)`. 앞면 겹침 간격은 흰자→림 0.0012, 림→홍채 0.0010, 홍채→동공 0.0010 유지(로컬 y 중심 흰자 0, 림 -0.0077, 홍채 -0.0092, 동공 -0.0112; 로컬 z 림/홍채/동공 -0.0010). 하이라이트는 로컬 `(-0.0072, 계산된 y, +0.0078)`에서 홍채 앞 surface보다 0.0008 앞. 렌더에서 양안이 커지고 흰자·녹색 홍채·하이라이트가 또렷하며 표정이 덜 멍해 보임. |
| b | 눈썹·입이 검정에 가깝게 보임 | `clay_brow_mouth` `#6B3427` → **`#824A36`**(따뜻한 중간 클레이 브라운; 눈썹·미소 공용). 눈썹: `x = side*(0.056 + 0.104*u)`(바깥 0.160), `z = 1.028 + 0.016*sin(pi*u) + 0.004*u`, 두께 0.0112→끝 0.0088, 얼굴 표면 밀착(-0.002). 새 눈 상단(`0.955 + 0.038 = 0.993`)과 눈썹 아래(약 1.0168) 사이 간격이 렌더에서 보이고 부드러운 아치로 읽힘. |
| c | 목이 길고 원통 페그처럼 보이며 스카프 상단이 평평함 | `HEAD_LIFT` `0.070 → 0.050`: head 중심 z 0.930, `HAIR_C` z 0.955, `EYE_Z` 0.955, 모든 얼굴·머리 파트(ears·nose·eyes·brows·smile·blush·pearls·hair locks) +0.050. 흉상 높이 1.2958(`HEIGHT_RANGE (1.10,1.36)` 유지). `NECK_PROFILE = [(0.092,0.545),(0.087,0.600),(0.085,0.650),(0.089,0.700)]`, scale `(1.0,0.92,1.0)`, loc `(0,0.005,0)`. 새 크림 토러스 `cowl_inner_roll`: major 0.105, minor 0.022, loc `(0.0,-0.002,0.590)`, scale `(1.0,0.93,1.0)`, rot `(0,0,0)`, seg_major 32, seg_min 10, 재질 `clay_knit_cream`, 설명 `"torus (inner cowl roll hugging neck base)"`. cowl(중심 z 0.535)/lower fold(0.492)/shoulders(0.452)/coat 상단 profile은 기존 값 유지. 필수 그룹 `scarf_cowl`에 `scarf_shoulder`·`cowl_inner_roll` 포함. inner roll 상단 z=0.612에서 턱 밑(≈0.643)까지 약 0.03 unit의 목이 보이며, 렌더에서 목이 두꺼운 내부 롤·카울에 자연스럽게 안기고 카울 상단이 둥글게 마감됨(roll z 미세조정 불필요, 가시 목 0.025 이상 확보). |
| d | 피부 클레이 노멀 grain이 거칠어 "부드러운" 느낌이 덜함 | 노멀맵 생성 알고리즘·2장 공유·12재질 매핑·임베드 구조 유지. `clay_normal` 최대 기울기 목표 30°→**24°**, `fiber_normal` 45°→**38°**로 낮춰 피부의 스투코/사포 느낌을 줄이고 지문 패치·펠트 섬유 융기는 1080p에서 은은하게 보이도록 조정. 빌더 통계 가이드 체크·문서·실측값 갱신(§2). 씬 `hw.kit.clay` grain 0.055는 유지(스모크 로그·문서 동일). |

부수 조정:
- 씬 카메라 `SHOT`: `pos [0.35, 0.738, 2.85]`, `look [0.0, 0.648, 0.0]`, fov 30, rot `[0,-0.26,0]`, scale 1.0. 머리끝·가슴 절단면 여백이 1차처럼 자연스러움(렌더 확인).
- `hw.kit.clay`: toon bands 3/softness 0.50, wrap 0.56, grain **0.055**(유지), grainScale 16, rim 0.15.
- `HEIGHT_RANGE=(1.10,1.36)`, 실측 높이 **1.2958** unit.
- 코트 단추 2개는 내려진 카울에 위 단추가 반쯤 가리던 문제를 고쳐 `z = 0.405`(위)·`0.315`(아래)로 이동(둘 다 완전히 보임).

## 2. 임베드 노멀맵 2장 — 부드러운 촉감 조정

- **생성(유지)**: 빌더 안에서 numpy 2.3.4(Blender 5.3 번들) + 결정론적 정수 해시만 사용. `np.random`·시계·외부 데이터 파일 의존 0. 1024×1024 높이장을 만든 뒤 중앙차분으로 접선공간 노멀맵 생성: `N = normalize((-dh/dx, -dh/dy, 1))`, 인코딩 `R=0.5+0.5Nx, G=0.5+0.5Ny, B=0.5+0.5Nz`(이미지 행 y가 아래로 증가하는 UV와 엔진 TBN `T=dP/du, B=dP/dv`에 일관). PNG는 자체 결정론적 writer(zlib/struct, 8-bit RGB, filter 0)로 생성.
- **`clay_normal`**(부드러운 클레이): 저주파 클레이 바디 undulation + 중간 덩어리 fbm + 정수 해시 미세 그레인 + 얕은 손자국/툴 프레스 11개 + 지문 소용돌이 패치 5개(둥근/아치형 융기, 주기 5.2~6.6 px, 국소 소프트 마스크, 워프로 불규칙화). 최대 기울기 목표 **24°**(상위 10% 기울기를 캡), 실측 평균 B **250.27**, 최대 기울기 **24.00°**(p50 14.39°, p90 24.00°, 캡 10.00%).
- **`fiber_normal`**(펠트/울): 부드러운 울 바디 fbm + 미세 펠트 퍼지 + 짧고 구불구불한 섬유 융기 760개(길이 8~28 px, 폭 1~3 px, 대부분 양의 융기, 일부 얕은 골). 최대 기울기 목표 **38°**(상위 10% 캡), 실측 평균 B **243.40**, 최대 기울기 **38.00°**(p50 22.61°, p90 38.00°, 캡 10.00%).
- **Blender 연결(유지)**: 시스템 임시 디렉터리(`tempfile.mkdtemp`)에 PNG 생성 → `bpy.data.images.load` → `colorspace_settings.name='Non-Color'` → Image Texture → Normal Map(Strength 1.0) → Principled BSDF Normal. 같은 이미지 datablock을 여러 재질이 공유하고 export 후 임시 디렉터리 삭제(작업 트리에 PNG 잔존 0). Blender exporter가 재질마다 텍스처 엔트리를 중복 생성하므로 export 직후 GLB JSON에서 `(source,sampler)` 기준으로 texture 엔트리를 합치고 `normalTexture.index`를 재매핑해 **images=2, textures=2**로 정규화한다(결정론적, binary chunk 불변).
- **재질 매핑(12슬롯, 유지)**:
  - `clay_normal` → clay_skin, clay_blush, clay_brow_mouth, clay_button.
  - `fiber_normal` → clay_hair_copper, clay_coat_mint, clay_knit_cream.
  - 노멀맵 없음(매끈) → clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil, clay_pearl.
- **엔진 경로**: GLB normalTexture 슬롯만 가진 재질 7종 → Stage 7 PBR 파이프라인 + Stage 11 `hw_clay_pbr`(base/normal/occlusion/emissive 샘플, metallic-roughness/roughness 무시). 엔진 코드 수정 0. 데몬 로그로 로드·적용 확인: `GLTF ... images=2 textures=2`, `GLTF_PBR ... prims=12 pbr_prims=7 jpeg_images=0 textures=2`, `TEXTURE label=...#image0/#image1 ... format=Rgba8Unorm bytes=5592404 level0=4194304`.
- **텍스처 메모리**: 디코드 RGBA 4 MiB × 2 = 8 MiB, mip 포함 업로드 5,592,404 B × 2 = 11,184,808 B. 1080p aa2+outline 프레임 총 `texture_bytes=27773608`(기존 16,588,800 + 11,184,808; 128 MiB 예산 이내).
- **계약 검사(25개, 전부 통과 시에만 출력)**: 기존 검사 유지·갱신 + 임베드 PNG 2장(1024×1024, uri 없음, mimeType image/png, 디코드 4 MiB×2·합계 8 MiB, 이름 clay_normal/fiber_normal), textures 2, normalTexture 전용(다른 텍스처 슬롯 0)·재질별 기대 이미지 매핑·normalTexture.scale 1, material 8~14슬롯(12), 노멀맵 통계 가이드(**clay_normal mean B 245..253·max tilt 19..24.25°; fiber_normal mean B 235..248·max tilt 32..38.25°**), bbox·높이 1.10~1.36, 필수 구성(eyes 10파트·neck 포함·`scarf_cowl`에 `scarf_shoulder`·`cowl_inner_roll` 포함·coat shoulders 포함), `headband_absent`, `eye_layer_materials_ok`, `external_file_dependencies_zero`("외부 URI 0, 모든 데이터 단일 버퍼 임베드" 의미로 갱신). 옛 `no_images`/`no_textures` 키 제거.

## 3. "촉감을 더 사실적으로 재현하는 방법" 로드맵

이번에 한 것: 두 1024×1024 공유 노멀맵(클레이 그레인/손자국/지문 패치, 펠트/울 섬유)의 기울기를 낮춰 부드러운 촉감으로 조정 + 재질별 매핑 + 엔진 normal 경로 종단 검증.
이번에 안 한 것(후보):

1. **지오메트리 레벨** — 클레이 손자국·툴 마크를 실제 메시 변형/비대칭 실루엣으로, 펠트 섬유 클럼프·니트 립·스카프 짜임을 형상으로, 실제 보포 실/리본 레이어로 실루엣깨기. (현재 실루엣은 매끄러운 analytic 프리미티브)
2. **텍스처 레벨** — 부위별/파트별 UV 아틀라스에 지문을 손끝·뺨·옷자락 등 위치에 국소 배치, 베이스컬러 미세 색 변이·스페클, 오클루전/캐비티 맵, 파트별 노멀 강도·스케일 차등. (현재는 지배축 전역 평면 UV 공유 맵)
3. **엔진 레벨(선택, 이번 범위 밖)** — 오브젝트 공간 트리플래너 마이크로 노멀/러프니스/디테일 셰이더 옵트인, 클레이 셰이더의 roughness 맵 활용, 소프트 섀도/접촉 음영.
4. **제작 파이프라인** — Blender Geometry Nodes 디스플레이스먼트·스컬프 스탬프 베이크로 노멀·AO 맵 굽기, 2K/4K 해상도와 128 MiB 텍스처 예산 트레이드오프.

현재 한계:
- PBR clay 경로(`hw_clay_pbr`)는 metallic-roughness/roughness를 무시한다(Stage 11 문서화). 노멀맵만으로 요철을 표현.
- 엔진 normal-map 경로는 Stage 11에서 비백색 노멀맵이 미검증이었으나, 이번 스모크로 특정 자산 1종(`rena_clay.glb`, normalTexture 2장)에서 로드·적용을 검증했다. 일반 자산·임의 노멀맵 조합은 여전히 범위 밖.
- 실시간 hwaro 클레이 셰이더라 경로추적급 소프트 섀도/간접광 없음.
- 노멀맵은 전역 UV 평면 투영 기반 공유 맵이라 지문이 손끝에 국소 배치된 것이 아니고, 실제 섬유 메시·보풀 실이 없다. 전역 투영 이음새가 실루엣 근처에서 보일 수 있다.
- 통계 가이드의 "평균 B"와 "최대 기울기"는 수학적으로 강하게 결합(최대 24°면 평균 B는 대략 245~255 범위)되어, 최대 기울기 가이드(클레이 24°, 섬유 38°)를 상한으로 두고 상위 10% 기울기를 캡해 평균 B 가이드(245~253 / 235~248)도 맞췄다. 캡된 10%는 기울기 크기만 제한되고 방향은 유지된다.
- `clay_normal`/`fiber_normal`은 1024×1024이며, 노멀맵 없음 5재질(진주·눈 레이어)은 매끈하다.

## 4. 실행 명령

```sh
cd ~/.local/share/opencode/worktree/e49238/teaser-clay
blender -b --factory-startup --python stage3/tools/blender/build_clay_rena.py 2>&1 | tail -3
bash stage3/smoke_teaser_clay_rena.sh 2>&1 | tail -30
cd stage3 && bash regress.sh
cd .. && git diff --check; echo CHECK=$?
md5 -q stage3/assets/teaser/clay/rena_clay.glb stage3/assets/teaser/clay/build_meta.json stage3/artifacts/clay_rena/rena_clay_1080p.png
```

스모크가 수행하는 것: Blender 빌드 2회 md5 일치·`checks=25_all_pass`·메타/README 존재, 씬 정적 검사(키트 전용·RNG 0·경로/로그), `cargo build --release --bins --examples`, 자체 데몬 소켓에서 1080p 2회 렌더 md5 일치, `stage11_check dims`, 결과 로그 `TEASER CLAY RENA`, `TEASER FRAME`, `GLTF ... images=2 textures=2`, `GLTF_PBR ... prims=12 pbr_prims=7 jpeg_images=0 textures=2`, `TEXTURE #image0/#image1` 2건 + `Rgba8Unorm bytes=5592404 level0=4194304`, `CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.15`, `FINISH11 aa=2 outline=on ...`, waiver 2종, `artifacts/clay_rena` 복사.

## 5. 실측값 (최종, 2026-12-16)

- 빌더 출력: `CLAY_RENA_BUILD ok ... bytes=5955548 md5=da4c492d90bcd73befcc9074f28dd654 verts=15780 tris=21956 materials=12 images=2 textures=2 height=1.2958 checks=25_all_pass` (Blender 5.3.0, 2회 빌드 md5 동일).
- 노멀맵 통계: `CLAY_RENA_TEX clay_normal mean_b=250.27 max_tilt_deg=24.00 p50=14.39 p90=24.00 clamped=10.00%`, `CLAY_RENA_TEX fiber_normal mean_b=243.40 max_tilt_deg=38.00 p50=22.61 p90=38.00 clamped=10.00%`.
- GLB `stage3/assets/teaser/clay/rena_clay.glb`: **5,955,548 B**, md5 **`da4c492d90bcd73befcc9074f28dd654`**(2회 빌드 동일), verts 15,780, tris 21,956, materials 12(primitives 12), images 2 / textures 2(임베드 PNG 1024×1024, 디코드 4,194,304 B × 2 = 8,388,608 B), extensionsUsed 0, skins/animations 0, 단일 노드/메시 `clay_rena`, height 1.2958 unit.
- `build_meta.json` md5 `cbd0a17082c93a16a54ee456f79e3bf1`; 계약 checks 25/25.
- 산출 PNG `stage3/artifacts/clay_rena/rena_clay_1080p.png`: 1920×1080(`DIMS OK`), md5 `346a5e18ad5e1b8c854602f2f641057f`(스모크 2회 렌더 md5 동일), render_ms 228/218(최종 스모크; 회차 변동 — 직전 171/141, 그 전 150/142), texture_bytes 27,773,608, mp4_bytes 62,171.
- Node GLB JSON 확인: images=2(clay_normal, fiber_normal), textures=2(normalTexture 전용; baseColor/metallicRoughness/occlusion/emissive 텍스처 0), materials=12(normalTexture 재질 7), extensionsUsed=[], root extensions 없음, skins/animations 0, nodes=1, meshes=1.
- 스모크 최종 로그: `CLAY RENA SMOKE OK`.
- `cd stage3 && bash regress.sh`: `BASELINE OK (4)`.
- `git diff --check`: `CHECK=0` (clean; 신규 파일만).
- 육안 확인(렌더 PNG 열어 확인): 머리띠 없음. 눈이 커지고 흰자·올리브 림·헤이즐/그린 홍채·따뜻한 갈색 동공·진주 하이라이트가 또렷하며 덜 멍해 보임. 눈썹·미소가 검정이 아닌 따뜻한 중간 클레이 브라운으로 보이고 눈썹은 부드러운 아치이며 눈과 간격이 보임. 목은 짧고 두꺼우며 새 내부 롤·카울에 자연스럽게 안기고 카울 상단이 평평하지 않음. 피부는 매끈한 클레이에 은은한 지문·그레인이 보이고 머리/코트/스카프의 펠트 섬유 융기도 과하지 않고 은은함. 카울 아래 민트 코트 단추 2개가 모두 완전히 보임.
- 엔진(`stage3/src/**`)·Cargo·기존 자산·baseline·`docs/review/**`·스모크 스크립트·`stage3/run/clay_render.sh` 변경 0.

## 6. 변경 파일

- 수정(2차 신규 파일, 이번 조정 포함):
  - `stage3/tools/blender/build_clay_rena.py`
  - `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}` (빌더 생성물)
  - `stage3/scenes/teaser_clay_rena_scene.js`
  - `docs/design/teaser-clay-round2.md` (이 문서)
- 2차에서 신규 생성됐고 이번 조정에서 변경 없음: `stage3/smoke_teaser_clay_rena.sh`, `docs/design/teaser-clay-round1.md` 상단 1줄 안내.
- 산출물(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`.
- 미변경: `stage3/src/**`, `Cargo.*`, 기존 자산·씬·스모크·baseline, `docs/review/**`, 다른 워크트리·메모리 파일, `stage3/run/clay_render.sh`.
