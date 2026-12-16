# 티저(상트페테르부르크 겨울·새해) CC0·오픈 라이선스 에셋 조사

- 기준일: **2026-12-15**
- 대상: hwaro 겨울·새해/크리스마스 분위기 오리지널 클레이 스타일 20~24초 티저(커플 정호·레나)
- 방침: 캐릭터·마트료시카·타이틀 로고·음악 = 오리지널(Blender/Rust), 배경·일반 소품·텍스처·폰트·(선택)효과음 = CC0/오픈 라이선스
- 조사 절차: `ai-mode-research` 스킬 1회 질의(신선도 게이트 **통과**: 출처 12건, 본문 최신 기준일 2026-12-01, 오늘보다 14일 전, 8.1초, 재질의 없음). AI 요약은 2차 자료로만 쓰고, 아래 사실은 모두 공식 사이트·공식 API·저장소 원문으로 대조함.
- 표기: `[확인]` = 1차 페이지/API를 직접 열람함, `[미확인]` = 대조 실패·미열람.

## 0. 라이선스 원칙 (이 티저 기준)

1. **CC0 우선.** CC0는 출처 표기 의무 없음, 상업 사용·수정·재배포 허용, 원저작자 사칭 금지 [확인] (https://polyhaven.com/license).
2. **CC-BY는 영상 크레딧·문서 크레딧을 확실히 넣을 수 있을 때만** 허용. Freesound의 BY는 원저작자 표기가 조건 [확인] (https://freesound.org/help/faq/).
3. **사용 금지**: CC-BY-NC / CC-BY-ND / CC-BY-SA, 라이선스 불명확, 팬아트·브랜드 IP(Gravity Falls 자산·유사 로고·음악 포함), 출처 불분명한 AI 생성물, 작성자 사칭·재라이선싱.
4. 라이선스 표기가 쇠퇴하거나 사이트 약관(특히 Quaternius QAL, Kenney 로고 분리 사용 금지)이 있는 경우 공식 라이선스 페이지를 1차 근거로 삼는다.

## 1. 사이트별 공식 라이선스 1차 확인

| 사이트 | 공식 라이선스/약관 URL | 확인 내용 | 확인 상태 |
|---|---|---|---|
| Poly Haven | https://polyhaven.com/license | 사이트의 모든 HDRI·텍스처·3D 모델은 Poly Haven과 직접 기증 아티스트의 오리지널이며 전부 CC0. 상업 목적 포함 어떤 용도로든 사용 가능, 출처 표기 불필요(감사 표시는 환영), 재배포·판매·제품 포함 가능 | [확인] |
| Kenney | https://kenney.nl/support | 에셋 페이지의 게임 에셋은 퍼블릭 도메인(CC0). 상업 프로젝트 사용 가능. 출처 표기 불필요. 페이지 상단 'Kenney' 로고를 단독 분리 사용하지 말 것 | [확인] |
| Kenney (개별 에셋 예) | https://kenney.nl/assets/rpg-audio | 에셋 페이지에 `CC0 License 50 assets` 표기 | [확인] |
| Quaternius (공식 라이선스) | https://quaternius.com/license.html | Quaternius Asset License (QAL) v1.0, Last updated 2026-08-28. 개인·교육·상업 게임 및 프로젝트에 무상 사용, 크레딧 불필요. 단, 에셋 자체의 재판매·재배포 금지. "Product"에 film, video, artwork, render 포함 | [확인] |
| Quaternius (FAQ) | https://quaternius.com/faq.html | "each kit uses either CC0 or the QAL License", QAL 차이는 직접 재판매 불가뿐. 각 키트 라이선스는 키트 상세 패널과 다운로드 내 .txt에 표기, 출처 표기 불필요 | [확인] |
| ambientCG | https://docs.ambientcg.com/license/ | 모든 ambientCG 에셋은 Creative Commons CC0 1.0 Universal. 다운로드 파일과 사이트의 머티리얼 프리뷰 렌더에 적용. 상업 사용 가능, 원본 파일을 프로젝트(예: 게임)에 포함 가능. 출처 표기 불필요(권장 문구 제공) | [확인] |
| ambientCG (3D 목록) | https://ambientcg.com/list?type=3D | 2026-12-15 페이지에 `Found 2959 Assets` 표시(로딩 중 문구 포함, 목록 개수는 페이지 표기) | [확인] |

- Quaternius 특정 팩이 CC0인지 QAL인지는 각 팩 상세 페이지를 봐야 한다. 이번 조사에서는 개별 팩 상세를 열지 않아 **[미확인]**. QAL도 상업·영상 사용은 명시적으로 허용하므로 영상 제작에는 쓸 수 있으나, 사내에 에셋 원본을 "에셋으로" 재배포하는 행위는 금지[확인].

## 2. Poly Haven — Lantern_01 현황 및 후보

### 2.1 Lantern_01 (현재 PoC용 로컬 다운로드 완료)

- 자산 페이지: https://polyhaven.com/a/Lantern_01 — HTTP 200, 제목 `Lantern 01 Model • Poly Haven` [확인]
- 공식 API: https://api.polyhaven.com/info/Lantern_01 — name `Lantern 01`, authors `Rajil Jose Macatangay: All`, polycount `33902`, dimensions `[122.09, 97.18, 294.25]`, categories `props, lighting`, tags `lantern, antique, brass, glass` [확인]
- 라이선스: 사이트 전체 라이선스 페이지 기준 CC0 [확인] (https://polyhaven.com/license)
- 제공 포맷(공식 files API https://api.polyhaven.com/files/Lantern_01): `blend`, `gltf`, `usd`, `fbx` 각 1k/2k/4k. 텍스처 별도(png, diffuse/nor_gl/rough/metallic/arm/opacity) [확인]
- 로컬 산출물: `stage3/run/teaser_free_src/Lantern_01/`에 `Lantern_01_1k.gltf`, `Lantern_01.bin`, `textures/`(jpg 3장: arm/diff/nor_gl), `_source_files_api.json` 존재 [확인]
- 로컬 gltf 실측 [확인]: `extensionsUsed: ["KHR_materials_transmission"]`, buffers `Lantern_01.bin` 외부 uri, images 4개 전부 외부 jpg uri, materials 2개(`Lantern_01_brass` OPAQUE/doubleSided, `Lantern_01_glass` BLEND/doubleSided), meshes 2개, attributes `POSITION/NORMAL/TEXCOORD_0`. **hwaro glb.rs는 extensions와 외부 uri를 거부하므로 원본 그대로는 로드 불가** → Blender 헤드리스 임포트→정리→GLB 재수출 필요.

### 2.2 후보 모델 12종 (모두 공식 API·페이지 200 확인)

공통: 페이지 URL은 `https://polyhaven.com/a/<id>` (본문 표 12종 + 예비 신규 4종 = 고유 16종 후보, 대체 검색용 `pine_tree_01` 포함 17개 URL GET 200 [확인]), 작성자·폴리수·치수는 https://api.polyhaven.com/info/<id> 응답 [확인], 포맷은 https://api.polyhaven.com/files/<id> 응답 [확인]. 라이선스는 https://polyhaven.com/license의 CC0 일괄 적용 [확인]. 치수 단위는 Poly Haven 관례상 mm로 표기(단위 표기는 API에 명시 안 됨 — 단위 자체는 [미확인], 수치는 원문 그대로).
포맷 표기: 모든 후보가 `gltf / blend / fbx / usd` 제공, GLB·OBJ는 API에 없음 [확인].

| 자산명 (id) | 용도 | 페이지 URL | 작성자 | 라이선스(확인 상태) | 제공 포맷 | 폴리 / 크기(mm) | hwaro 반입 시 정리 메모 |
|---|---|---|---|---|---|---|---|
| Lantern_01 | 소품/조명(빛) | https://polyhaven.com/a/Lantern_01 | Rajil Jose Macatangay | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 33,902 / 122×97×294 | KHR_materials_transmission 제거, 외부 bin·jpg uri를 GLB 임베드, 유리 재질 alphaMode BLEND 유지 여부 확인, 1k 텍스처 유지 |
| painted_wooden_bench | 소품/벤치 | https://polyhaven.com/a/painted_wooden_bench | Kirill Sannikov | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 630 / 1165×497×889 | 초경량. gltf 외부 uri 임베드만 거치면 반입 난이도 낮음, 눈·페인트 색조 조정 |
| large_iron_gate | 배경/입구 철문 | https://polyhaven.com/a/large_iron_gate | Josh Dean | CC0 [확인] | gltf/blend/fbx/usd 1k~8k | 38,140 / 2950×97×2929 | 문살 폴리 수 많음. 2k 이하 텍스처, glb.rs는 PBR 텍스처 슬롯(baseColor/MR/normal/occlusion/emissive)을 지원하나 확장·외부 uri는 거부하므로 정리 후 재수출. alphaMode·doubleSided 점검 |
| large_castle_door | 배경/건물 문 | https://polyhaven.com/a/large_castle_door | Tina | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 12,640 / 2012×339×2965 | 문 배경용. 외부 uri 임베드, 2k 텍스처로 축소 |
| wooden_lantern_01 | 소품/조명 | https://polyhaven.com/a/wooden_lantern_01 | James Ray Cock | CC0 [확인] | gltf/blend/fbx/usd 1k~8k | 8,321 / 221×235×530 | 유리 패널·촛불 재질의 alpha/emissive 처리 점검. 1k~2k로 축소 권장 |
| vintage_oil_lamp | 소품/조명 | https://polyhaven.com/a/vintage_oil_lamp | Monsta3D | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 7,208 / 220×220×802 | glass_alpha·flame_alpha 텍스처 존재. glb.rs alphaMode BLEND/MASK 지원 범위 확인 후 재수출 |
| brass_candleholders | 소품/조명 | https://polyhaven.com/a/brass_candleholders | Tina | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 41,936 / 1053×365×835 | 폴리 다소 높음. 촛불 빛은 오리지널 포인트 조명으로 보완, 2k 이하 |
| wooden_candlestick | 소품/조명 | https://polyhaven.com/a/wooden_candlestick | Josh Dean | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 3,328 / 98×100×220 | 저폴리. 텍스처 임베드만 거치면 됨 |
| street_lamp_01 | 배경/가로등 | https://polyhaven.com/a/street_lamp_01 | Josh Dean | CC0 [확인] | gltf/blend/fbx/usd 1k~8k | 30,610 / 704×386×3871 | opacity 텍스처의 유리 부분 처리, 2k 이하, 지면과 접지점 확인 |
| modular_street_seating | 소품/거리 벤치 | https://polyhaven.com/a/modular_street_seating | Stuart Attenborrow | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 25,156 / 4340×770×950 | 모듈 조각 분리 가능성 확인, 2k 이하, 나무·금속 재질 분리 |
| wooden_picnic_table | 소품/야외 테이블 | https://polyhaven.com/a/wooden_picnic_table | Ulan Cabanilla | CC0 [확인] | gltf/blend/fbx/usd 1k~4k | 10,210 / 2241×3022×746 | 벤치 일체형. 2k 이하, 외부 uri 임베드 |
| fir_tree_01 | 배경/침엽수 | https://polyhaven.com/a/fir_tree_01 | Rob Tuytel, Rico Cilliers | CC0 [확인] | gltf/blend/fbx/usd 1k~8k | **7,853,731** / 26733×6542×19268 | 지오메트리 노드 기반 초고폴리. 그대로 반입 불가. Blender에서 감면/빌보드/저폴리 재제작 또는 오리지널 저폴리 나무로 대체 |

예비 후보(신규 4종, 모두 200·CC0 [확인]):
- dead_tree_trunk — https://polyhaven.com/a/dead_tree_trunk — Rob Tuytel — 101,802 / 3051×278×290 — 쓰러진 나무, 배경 디테일용
- wine_barrel_01 — https://polyhaven.com/a/wine_barrel_01 — James Ray Cock — 10,820 / 742×756×871 — 나무 통 소품
- barrel_stove — https://polyhaven.com/a/barrel_stove — MP — 11,404 / 599×598×856 — 불 피운 드럼통 난로(겨울 분위기)
- street_lamp_02 — https://polyhaven.com/a/street_lamp_02 — Josh Dean — 20,338 / 386×807×1675 — 벽부형 빅토리아 가로등 (참고: `wooden_picnic_table`은 본문 표에 이미 포함)
- (대체 검색용, 표 미포함) pine_tree_01 — https://polyhaven.com/a/pine_tree_01 — fir_tree_01 감면 대안 검색 중 확인 [확인]

## 3. Kenney · Quaternius · ambientCG 티저 활용 가치

- **Kenney (CC0)** [확인] https://kenney.nl/support , https://kenney.nl/assets/rpg-audio : 저폴리 3D 키트·UI·오디오를 CC0로 제공. 오디오 카테고리에 Casino Audio, Sci-fi Sounds, Interface Sounds, Impact Sounds, Music Jingles, RPG Audio, Digital Audio, UI Audio 등 페이지 확인 [확인] (https://kenney.nl/assets/category:Audio). 티저에서는 발소리·문 여는 소리·작은 UI/징글 효과음 후보로 가성비가 좋고 임베드·로고 분리 사용만 피하면 됨.
- **Quaternius (CC0 또는 QAL)** [확인] https://quaternius.com/license.html , https://quaternius.com/faq.html : 로우폴리 캐릭터·건물·자연 키트가 풍부하지만 키트별로 CC0/QAL이 갈림(개별 팩 라벨 [미확인]). QAL은 크레딧 불필요·상업/영상 허용, 에셋 재판매·재배포만 금지. 배경 건물·소품을 빠르게 채울 때 유용하나 오리지널 클레이 스타일과 톤이 다르므로 리스타일링 필요.
- **ambientCG (CC0)** [확인] https://docs.ambientcg.com/license/ : PBR 텍스처·HDRI·3D 모델 전부 CC0. 눈·벽돌·나무·금속 재질 텍스처를 오리지널 모델에 입혀 겨울 질감을 빠르게 얻기 좋음. HDRI는 hwaro에 로더가 없어 이번 티저에서는 사용 보류(hwaro 쪽 [확인] 아래 6절). 3D 목록 페이지 표기 2,959개 [확인].

## 4. 폰트 (키릴+한글+라틴, SIL OFL 1.1)

- **SIL OFL 공식**: https://openfontlicense.org/ — 현재 버전 OFL 1.1(2007-02-26), OFL-FAQ 최신 1.1-update8(2026-11) [확인]. FAQ https://openfontlicense.org/ofl-faq/ 에서 "logos, posters, ... video titling" 등 디자인 사용 허용·추가 라이선스 불필요 [확인], 1.12 문서 임베드(전체/서브셋) 허용 [확인], 1.13 임베드·그래픽 제작은 결과물을 OFL로 만들지 않음 [확인], 1.10 문서·프로그램에 임베드된 경우 OFL 전문 동봉 없이 가능하나 재배포 시에는 OFL.txt와 저작권 고지 동봉 필요 [확인]. 렌더링된 영상 사용은 가능(영상 자체는 OFL 전염 없음) [확인].
- **Google Fonts 공식 메타데이터** https://fonts.google.com/metadata/fonts 응답 기준 [확인]:
  - `Noto Sans`: subsets `cyrillic, cyrillic-ext, devanagari, greek, greek-ext, latin, latin-ext, vietnamese` — **한글 없음**
  - `Noto Serif`: subsets `cyrillic, cyrillic-ext, greek, greek-ext, latin, latin-ext, math, vietnamese` — **한글 없음**
  - `Noto Sans KR`: subsets `cyrillic, korean, latin, latin-ext, vietnamese` — **키릴+한글+라틴 동시 표기 메타데이터상 지원**
  - `Noto Serif KR`: subsets `cyrillic, korean, latin, latin-ext, vietnamese` — **키릴+한글+라틴 동시 표기 메타데이터상 지원**
  - 실제 글리프 렌더 테스트(샘플 문자열 `정호 레나 Зима` 등)는 미실시 → [미확인]
- **google/fonts 저장소 OFL 파일** [확인]:
  - https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/OFL.txt — HTTP 200, `Copyright 2022 The Noto Project Authors`, SIL OFL 1.1
  - https://raw.githubusercontent.com/google/fonts/main/ofl/notoserif/OFL.txt — HTTP 200, SIL OFL 1.1
  - https://raw.githubusercontent.com/google/fonts/main/ofl/notosanskr/OFL.txt — HTTP 200, `Copyright 2014-2021 Adobe`, Reserved Font Name `Source`, SIL OFL 1.1; 디렉터리에 `NotoSansKR[wght].ttf`(가변 TTF) 존재
  - `ofl/notosanscjk/OFL.txt`는 google/fonts에 없음(404) [확인] — CJK 패밀리는 https://github.com/notofonts/noto-cjk 저장소에서 제공, https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE HTTP 200 SIL OFL 1.1 [확인]. Korean 변수폰트: `NotoSansCJKkr-VF.ttf` / `NotoSerifCJKkr-VF.ttf` 링크가 https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/README.md , https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/README.md 에 있음 [확인].
- **권고 조합(확인된 범위)**: 타이틀 러시아어+한글+라틴을 한 패밀리로 쓰려면 `Noto Serif KR` 또는 `Noto Sans KR`(Google Fonts, OFL 1.1)로 통일. 세리프 제목 + 산세리프 본문을 원하면 `Noto Serif KR` + `Noto Sans KR` 조합. 별도 키릴 전용 제목 폰트가 필요하면 `Noto Serif`(키릴 확인) + 한글 `Noto Sans KR` 조합. 폰트 파일 자체를 저장소에 재배포할 때는 OFL.txt와 저작권 고지를 동봉 [확인]. 영상 임베드/타이틀 렌더는 OFL상 가능 [확인].

## 5. 사운드/효과음(선택)

- **Kenney Audio (CC0)**: 카테고리 목록 https://kenney.nl/assets/category:Audio [확인], 개별 페이지 예 https://kenney.nl/assets/rpg-audio 에 `CC0 License` 표기 [확인]. 로그인 없이 받을 수 있는지는 이번에 다운로드 버튼을 실제 클릭하지 않아 [미확인]. CC0이므로 크레딧 불필요 [확인].
- **Freesound**: https://freesound.org/help/faq/ — 사운드 다운로드는 **등록 계정 로그인 필요**("first make sure you are logged into your registered account") [확인]. 라이선스는 CC0 / CC-BY / CC-BY-NC 혼재, BY는 원작자 표기 조건, CC0는 저자 사칭 외 자유 [확인]. 티저에서는 CC0 필터만 사용하거나 사용 시 BY 크레딧을 문서·영상 설명에 기재해야 함. 개별 사운드의 라이선스는 파일 페이지마다 확인 필요(이번엔 미열람) [미확인].
- **음악은 오리지널 Rust 합성 유지**(외부 음원 사용하지 않음) — 이번 조사 범위 밖.

## 6. hwaro 반입 관점 주의 (코드 확인)

- `stage3/src/glb.rs` [확인]:
  - `extensionsUsed` / `extensionsRequired` / 각 객체의 `extensions` 존재 시 명시적 거부 → glTF `KHR_materials_transmission`, Draco 등 확장 일체 불가.
  - 외부 버퍼 uri, 이미지 uri 거부. 이미지는 GLB 내장 `bufferView`의 PNG/JPEG만 허용(라인 11, 702~712). WebP는 mimeType 허용 목록(PNG/JPEG) 밖 → 거부.
  - 텍스처 좌표는 `texCoord 0`(TEXCOORD_0) 1세트만. sparse accessor 거부, bufferView 없는 accessor 거부.
  - 스킨: JOINTS_0/WEIGHTS_0 4 influence만, JOINTS_1/WEIGHTS_1 거부, 스킨 관절 최대 128. 모프 타깃·노드 TRS 애니메이션·weights 애니메이션 지원.
  - glTF 카메라는 받고 무시. doubleSided·alphaMode(MASK/BLEND)·alphaCutoff는 지원(주석 라인 11).
  - 결론: Poly Haven의 `gltf`는 외부 `.bin` + `textures/*.jpg` + `extensionsUsed`를 동반할 수 있으므로(로컬 Lantern_01 실측) **Blender 헤드리스 임포트 → 재질 정리(확장 제거·불필요 텍스처 슬롯·alpha/emissive 점검) → 텍스처 임베드 GLB 재수출**이 필수. 원본 그대로 넣지 말 것.
- HDRI: `stage3` 소스·문서에서 `hdri` 문자열 0건 [확인] — 현재 hwaro에 HDRI 로더 없음. 엔비런먼트 라이팅은 Psychoscript/자체 조명으로 처리해야 하며 ambientCG HDRI는 이번 티저에 넣지 않는다.
- 텍스처는 1k~2k로 줄이고 baseColor 위주로 재구성하는 편이 로딩·렌더 비용에 유리(권고).

## 7. 추천 5선 (6~7비트 스토리보드 매핑)

1. **Lantern_01** — 비트 1(눈 내리는 거리, 램프 점등)·비트 4(비밀의 문턱). 이미 로컬에 1k gltf가 있어 가장 빠른 확보. `KHR_materials_transmission` 제거 + 외부 uri 임베드만 거치면 됨. [확인]
2. **large_iron_gate + painted_wooden_bench** — 비트 2(정호·레나가 철문 앞 벤치에서 만남)·비트 5(문이 열리며 비밀 암시). 630폴리 벤치로 가볍고 38k 철문은 배경 실루엣 담당. [확인]
3. **wooden_lantern_01 또는 vintage_oil_lamp** — 비트 3(손에 든 랜턴/등잔의 따뜻한 클로즈업)·비트 6(마트료시카와 촛불의 대비). 폴리 8k·7k로 가볍고 겨울·새해 분위기 직결. [확인]
4. **street_lamp_01 + modular_street_seating** — 비트 1·2 배경(상트페테르부르크풍 겨울 거리). 가로등 30k, 벤치 25k. 텍스처 2k 이하로 축소. [확인]
5. **fir_tree_01 대체 = 오리지널 저폴리 나무 또는 dead_tree_trunk** — 비트 1 배경 숲. fir_tree_01은 785만 폴리로 부적합[확인], dead_tree_trunk(101k)나 자체 저폴리 침엽수로 대체. [확인]

## 8. 미확인 목록

- Quaternius 개별 팩의 CC0/QAL 라벨 (각 팩 페이지 미열람) [미확인]
- Poly Haven 치수 단위가 mm라는 표기 (API에 단위 미명시) [미확인]
- Noto Sans KR / Noto Serif KR의 실제 키릴 글리프 렌더 테스트 [미확인]
- Freesound 개별 사운드의 라이선스·작성자 (파일 페이지 미열람) [미확인]
- Kenney 오디오의 비로그인 다운로드 가능 여부 [미확인]
- ambientCG 특정 모델/텍스처 개별 페이지의 존재 여부(예시로 시도한 `ChristmasTree001`은 404) [미확인]
- AI 모드 답변의 "Poly Haven 에셋 2,400개", "Kenney 30,000개 이상", "Noto Sans v2.015 3,094자" 등 수치는 1차 대조 실패로 채택하지 않음 [미확인]

## 9. 출처 목록 (확인 날짜 2026-12-15)

- https://polyhaven.com/license
- https://polyhaven.com/a/Lantern_01
- https://api.polyhaven.com/info/Lantern_01
- https://api.polyhaven.com/files/Lantern_01
- https://polyhaven.com/a/painted_wooden_bench
- https://polyhaven.com/a/large_iron_gate
- https://polyhaven.com/a/large_castle_door
- https://polyhaven.com/a/wooden_lantern_01
- https://polyhaven.com/a/vintage_oil_lamp
- https://polyhaven.com/a/brass_candleholders
- https://polyhaven.com/a/wooden_candlestick
- https://polyhaven.com/a/street_lamp_01
- https://polyhaven.com/a/street_lamp_02
- https://polyhaven.com/a/modular_street_seating
- https://polyhaven.com/a/wooden_picnic_table
- https://polyhaven.com/a/fir_tree_01
- https://polyhaven.com/a/pine_tree_01
- https://polyhaven.com/a/dead_tree_trunk
- https://polyhaven.com/a/wine_barrel_01
- https://polyhaven.com/a/barrel_stove
- https://kenney.nl/support
- https://kenney.nl/assets/rpg-audio
- https://kenney.nl/assets/category:Audio
- https://quaternius.com/license.html
- https://quaternius.com/faq.html
- https://docs.ambientcg.com/license/
- https://ambientcg.com/list?type=3D
- https://fonts.google.com/metadata/fonts
- https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/OFL.txt
- https://raw.githubusercontent.com/google/fonts/main/ofl/notoserif/OFL.txt
- https://raw.githubusercontent.com/google/fonts/main/ofl/notosanskr/OFL.txt
- https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE
- https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/README.md
- https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/README.md
- https://openfontlicense.org/
- https://openfontlicense.org/ofl-faq/
- https://freesound.org/help/faq/
- 로컬 코드: `stage3/src/glb.rs`, `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf`
