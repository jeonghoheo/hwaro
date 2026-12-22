# hwaro 티저(오프닝) 기획·설계안 — «Зимние тайны / Winter Secrets / 겨울의 비밀» (대표 가제, 사용자 확정 필요)

> **효력 정지 (2026-12-22)**: 이 문서의 사실적 인체·해부 기준(§1 캐릭터, §3.2, Stage 12 행, §10의 사실감 필수 요구 등)은 2026-12-16 클레이/비닐 인형 방향 결정으로 폐기됐다. 티저(Stage 12)는 클레이 기준으로 재작성할 때까지 착수하지 않으며, 재작성 전까지의 기준선은 main 자산(클레이 흉상 v5f/v5·씬패스 v6.2·clay night v3.4)과 2026-12-22 결정(단순화 우선)이다. 아래 본문은 이력 기록으로만 보존한다.

- 기준일: 2026-12-15
- 상태: **개정 9차 (2026-12-15 Stage 11 클레이/툰 셰이딩·깊이 외곽선·SSAA 구현·메인 재검증 완료(`docs/design/stage11-plan.md`, `docs/review/stage11-2026-12-15.md`), Stage 12 착수 전; 개정 8차의 정호·레나 최종 캐릭터 인체·얼굴·머리카락 사실감 요구(`docs/design/character-anatomy-spec.md`) 유지; 역할 분담 확정: Blender=에셋 제작 전용·hwaro=렌더러, TypeGPU/typegpu-kit 미도입, 물리 시뮬레이션 방침, CC0 무료 에셋 하이브리드 승인, Blender 자산 PoC 3종 검증)**
- 브랜치: `feat/teaser`, 기준 커밋: `10e8966`
- **이 문서는 기획·설계 초안**이다. 이번 범위는 `docs/design/teaser-plan.md`, `docs/design/agent-pipeline-plan.md`, `docs/research/typegpu-kit-fit-2026-12-15.md`, `docs/research/sim-vs-webgpu-2026-12-15.md`, `docs/research/teaser-assets-cc0-2026-12-15.md`, `docs/review/understanding-check-2026-12-15.md`, `stage3/examples/hwagent.rs`, `stage3/Cargo.toml`, `stage3/scenes/teaser_characters_scene.js`, `stage3/scenes/teaser_clay_prop_scene.js`, `stage3/scenes/teaser_character_rig_scene.js`, `stage3/scenes/teaser_free_asset_scene.js`, `stage3/tools/blender/build_teaser_prop.py`, `stage3/tools/blender/build_teaser_character.py`, `stage3/tools/blender/import_teaser_free_asset.py`, `stage3/assets/teaser/clay_matrioshka.glb`, `stage3/assets/teaser/clay_test_character.glb`, `stage3/assets/teaser/free_lantern.glb`, `stage3/assets/teaser/THIRD_PARTY.md`, `stage3/smoke_teaser_characters.sh`, `stage3/smoke_teaser_asset.sh`, `stage3/smoke_teaser_rig.sh`, `stage3/smoke_teaser_free_asset.sh`이며 엔진(`stage3/src/**`)/기존 자산/기존 스모크/사진은 건드리지 않는다. (2026-12-15 Stage 10 저작 루프 delta는 별도로 `stage3/src/{store,sheet,main,glb,engine,mcp}.rs`·`stage3/examples/{hwagent,mcp_stage10}.rs`·`stage3/scenes/stage10_scene.js`·`stage3/smoke_stage10.sh`·`docs/design/stage10-plan.md`에서 진행하며 기존 baseline/스모크 md5 불변을 게이트로 둔다. 2026-12-15 Stage 11 클레이/툰·외곽선·AA delta는 `docs/design/stage11-plan.md` §6와 `docs/review/stage11-2026-12-15.md`에 별도 기록한다.)

## 1. 사용자 확정 사항 (2026-12-15)

- **만들 것**: "그래비티 폴즈 같은 오프닝" — **오리지널 IP**. 그래비티 폴즈의 분위기(미스터리 + 코미디 + 판타지, 신비롭고 경쾌하고 모험적인 오프닝)에서 영감을 받되, 그래비티 폴즈의 캐릭터·로고·명칭·고유 상징(예: 삼각눈 빌 사이퍼, 소나무 모자, Mystery Shack, 손자국 일지, 특유의 오프닝 테마 멜로디 등)은 **절대 쓰거나 모방하지 않는다**.
- **스토리 전제**: 한국 남자 정호가 러시아 여자 레나와 결혼해 러시아(상트페테르부르크)로 오게 되고, 러시아에서 벌어지고 있는 비밀에 빠져든다. 겨울·새해/크리스마스 시즌, 판타지 + 코미디.
- **캐릭터**: 클레이 **재질**(점토/클레이메이션 느낌의 오리지널 3D) + **사실적 인체 구조·비례·얼굴·머리카락**(2026-12-15 사용자 지시: "인체구조적인것 잘 신경쓰고 최대한 사실적으로… 머리카락과 얼굴 세세한것과 신체 비율 구조 등"). 상세 기준은 `docs/design/character-anatomy-spec.md`.
  - 정호(Jeongho, 코드 식별자 `jeongho`): 한국 남성, 약 172cm, 평소 안경 안 씀 — 조사/미스터리 순간에만 둥근 얇은 은테 안경 착용, 짧은 검은 머리, 온화한 미소, 차콜/올리브 파카·갈색 양털 칼라·크림 니트·남색 목도리·장갑·부츠.
  - 레나(Lena, 코드 식별자 `lena`): 러시아 여성, 약 157cm, 길고 물결치는 구리빛 빨간 머리 레이어, 창백한 피부, 초록/헤이즐 눈, 진주 귀걸이, 민트 그린 울 코트, 크림 니트 목도리/장갑/머리띠, 갈색 털부츠. **주근깨는 사용자 피드백(2026-12-15)에 따라 프리뷰에서 3D 돌기 제거, 추후 매우 옅은 페인팅 텍스처로만 선택 표현(미표현, 사용자 확인 필요)** — §3.2 참조.
- **에이전트 최적화·Blender 헤드리스 지시(2026-12-15 신규)**: "에셋들을 만들거나 사용할 경우 블렌더 헤드리스로 해서 사용하고, 파이썬을 제거해서 성능을 크게 향상시키고 싶어. 에이전트용에 맞게 미친 듯이 최적화하고 싶어."
  - **해석**: 자산 생성·사용은 Blender 5.3.0 헤드리스(`/opt/homebrew/bin/blender`, 설치 확인)를 사용한다(렌더링은 hwaro 전담). hwaro 파이프라인에서 **외부 python3 프로세스 0**으로 전환해 성능을 크게 올리고, 에이전트가 단일 명령으로 렌더·검증·수집하도록 극한 최적화한다. Blender 자동화는 Blender 내장 `bpy`(Python)를 쓰므로 **외부 python3 프로세스 0**으로 해석하며, bpy 사용 여부/범위는 사용자 확인 사항으로 명시한다. 상세: `docs/design/agent-pipeline-plan.md`.
- **역할 분담 확정(2026-12-15 사용자 확인)**: Blender 5.3.0 헤드리스는 **에셋 제작 전용(무대 소품 제작소)** — 모델링(Boolean/Bevel/Subdivision)·Geometry Nodes·UV Unwrap·리그·키프레임·glTF export만 담당하고 **렌더링/물리 베이크는 하지 않는다**(MacBook Air M1). 렌더링(무대 조명·촬영)은 **hwaro(Rust wgpu = 네이티브 WebGPU/Metal)**가 전담한다. **TypeGPU/TypeGPU Kit은 도입하지 않는다**(2026-12-13 안D 유지; `docs/research/typegpu-kit-fit-2026-12-15.md`). Draco/KHR extensions는 hwaro `glb.rs`가 거부하므로 Blender export에서 쓰지 않는다. 물리 시뮬레이션은 Blender 5.3에서 Mantaflow·Cloth가 CPU 전용이고 "WebGPU/TypeGPU로 넘기면 훨씬 빠르다"는 조건부(부분참)이며 현재 티저에 액체·천 필수 샷이 없어 도입하지 않는다 — 키프레임/스킨/절차 셰이더/Rust CPU 사전계산 morph·vertex animation으로 처리한다(`docs/research/sim-vs-webgpu-2026-12-15.md`). 상세: `docs/design/agent-pipeline-plan.md` §1.1·§3.
- **무료 에셋 하이브리드(2026-12-15 사용자 승인)**: 정호·레나·마트료시카·타이틀 로고·음악은 **오리지널**로 제작하고, 상트페테르부르크 겨울 배경·일반 소품·텍스처·폰트·(선택)효과음은 **CC0/오픈 라이선스 무료 에셋**을 Blender 헤드리스로 임포트→정리→재수출해 사용한다. CC0 우선, CC-BY는 영상·문서 크레딧 가능 시만, CC-BY-NC/ND/SA·라이선스 불명확·팬아트/브랜드 IP·출처 불분명 AI 생성물·Gravity Falls 자산 금지. 모든 외부 자산은 `stage3/assets/teaser/THIRD_PARTY.md`에 출처·라이선스·원본 해시·수정 내역을 기록한다. 후보·라이선스 1차 조사는 `docs/research/teaser-assets-cc0-2026-12-15.md`(Poly Haven 후보 12종+예비 4종, Kenney·Quaternius·ambientCG, OFL 폰트, 추천 5선).
- **오디오**: 대사·내레이션 없음. 음악 + 효과음. 신비롭거나 경쾌하고 모험적인 느낌. 구체 곡은 미정(오리지널 멜로디만; 그래비티 폴즈 테마 모방 금지). Stage 12에서 **Rust WAV PCM 절차적 오디오 + ffmpeg CLI(H.264+AAC)** 마감 계획(외부 python3 프로세스 0).
- **규격 유지**: 20~24초, 24fps, 1920×1080, H.264 + AAC MP4. 2회 렌더 프레임 md5 일치, 기존 baseline/스모크 md5 불변, 원본 사진 저장소 미포함.
- **타이틀**: 기존 가제 «Зимний свет / Winter Light / 겨울의 불빛»은 로맨스 톤이라 새 전제에 맞지 않아 폐기(대표 가제로 사용하지 않음). 아래 오리지널 후보 3개 중 대표 가제는 잠정안이며 **사용자 확정 필요**.

### 1.1 아직 미정 — 사용자 확정 필요

- 최종 타이틀(아래 후보 3개 중 선택 또는 새 제안)
- 세부 비밀 플롯/에피소드(어떤 비밀을, 누가, 왜)
- 클레이 룩 강도(점토 질감/손자국/표면 요철의 정도)
- 의상 미세 조정(색·소품·문양 등)
- 음악 구체안(장르·템포·악기 구성·모티프)
- 무료 에셋 최종 선정(CC0 후보 12종+예비 4종 중 실제 사용할 배경·소품·폰트)
- Blender headless 자동화에서 내장 `bpy` 사용 범위(기본안: 에셋 빌드 시에만 `blender -b --factory-startup --python ...` 내부 bpy, 외부 python3 프로세스 0) 및 대안(정적 `.blend` + CLI만 사용)

## 2. 컨셉 / 세계관

- **포지셔닝**: 그래비티 폴즈풍 오프닝(미스터리 + 코미디 + 판타지)의 분위기만 가져온 **오리지널 IP**. 상트페테르부르크의 겨울, 운하·다리·고전 건물·새해 트리·페어리 라이트·종소리·불꽃을 배경으로 한다.
- **로그라인(제안)**: 러시아 여자 레나와 결혼해 상트페테르부르크로 건너온 한국 남자 정호. 새해를 앞둔 이사 아파트에서 낡은 마트료시카를 발견하고, 미스터리한 순간에만 안경을 쓰자 도시 곳곳의 숨은 비밀이 보이기 시작한다.
- **톤**: 추운 밤과 따뜻한 실내 조명의 대비, 큰 표정과 둥근 클레이 형태의 코믹한 리액션, 신비로운 반짝임과 경쾌한 모험 리듬. 대사/내레이션 없이 음악·효과음·표정·동작으로 전달.
- **오리지널 비밀 훅 후보(모두 제안, 미확정)**:
  - 낡은 마트료시카 안에서 나온 놋쇠 열쇠(이번 프리뷰 t3 소품으로 사용한 마트료시카 포함)
  - 아파트에 숨은 домовой(домовой 같은 집귀신) — 장난스러운 코믹 조력자/방해자
  - 운하 얼음 밑에 떠오르는 룬 문자
  - 자정의 시계탑 종소리와 광장의 불빛
  - 불새/얼음 생명체 같은 겨울 판타지 존재
- **금지(오리지널 IP 원칙)**: 그래비티 폴즈의 캐릭터·로고·명칭·대사·고유 상징(삼각눈 빌 사이퍼, 소나무 모자, Mystery Shack, 손자국 일지, 특유의 오프닝 테마 멜로디, 그 외 고유 디자인/샷/상징)을 쓰거나 모방하지 않는다. 위 비밀 훅도 러시아·겨울·상트페테르부르크 모티프에서 출발한 자체 제안이며, 향후 최종안도 그래비티 폴즈 요소와 겹치지 않아야 한다.

### 2.1 타이틀 후보(오리지널, 사용자 확정 필요)

| 후보 | 러시아어 | 영어 | 한국어 | 비고 |
|---|---|---|---|---|
| A (대표 가제 잠정) | «Зимние тайны» | Winter Secrets | 겨울의 비밀 | 미스터리 전제에 직결, 사용자 확정 필요 |
| B | «Полуночный фонарь» | Midnight Lantern | 자정의 등불 | 등불·시계탑·겨울 밤 무드, 사용자 확정 필요 |
| C | «Снежный ключ» | Snowbound Key | 눈 속의 열쇠 | 마트료시카/놋쇠 열쇠 훅과 연결, 사용자 확정 필요 |

기존 가제 «Зимний свет / Winter Light / 겨울의 불빛»은 로맨스 톤이라 새 방향의 대표 가제에서 제외한다.

## 3. 캐릭터 바이블

실제 커플 사진은 `stage3/run/teaser_refs/`(ignored, 열람 전용)에만 있으며 저장소(추적 경로)에 포함하지 않는다. 이번 문서·툴링 작업에서는 사진을 열람하거나 복사하지 않았고, 아래 캐릭터는 사용자 확정 설명과 기존 기획안을 바탕으로 한 **오리지널 스타일라이즈드 해석**이다. 원본 사진은 텍스처·에셋으로도 사용하지 않는다.

**사용자 피드백(2026-12-15, 반영 완료)**: "솔직히 지금 캐릭터 만든거 보니까 아직도 많이 부족해. 여자캐릭터는 징그럽게 표현해놨고 주근깨때문에 너무 엽기적이야. 실제 인물은 아주 귀엽고 아름다운데." — 실제 인물이 **귀엽고 아름답다**는 점을 스타일라이즈드 해석의 기준으로 삼는다. 이전 프리뷰의 불쾌감 원인(코·뺨에 3D 구슬처럼 튀어나온 주근깨, 얼굴 밖으로 튀어나온 흰자·두꺼운 검은 눈썹 막대·작은 동공, 오렌지 공/소시지 덩어리 머리, 두꺼운 입술 튜브·큰 코, 정면 박사진 구도)을 모두 제거하고 **호감·매력 기준**으로 다시 디자인했다.

### 호감·매력 기준(두 캐릭터 공통, 2026-12-15 리디자인 원칙)

- **부드러운 얼굴형**: 계란/하트형(윗얼굴 둥글고 턱 끝만 살짝 좁아짐), 과장된 광대·각진 턱 금지. 레나는 따뜻한 도자기 톤 피부.
- **과장되지 않은 큰 눈**: 흰자를 얼굴에 깊이 묻고 납작하게(돌출 금지). 위쪽에 가는 짙은 브라운/다크 아크의 눈꺼풀·속눈썹 라인, 크고 또렷한 홍채(짙은 테두리 + 밝은 아래 포인트 + 큰 흰 하이라이트 1~2개), 아이리스가 아래 눈꺼풀에 닿는 귀여운 비율(아래 흰자 최소). 정면 대칭 왕눈 금지, 카메라·시선은 살짝 3/4.
- **가는 아치 눈썹**: 두껍고 곧은 막대 금지. 가늘고 부드러운 아치, 눈 위에 여유 있게, 과하게 치켜올린 놀란 각도 금지.
- **코**: 과거 프록시 프리뷰의 '작은 버튼 코'(돌출 최소)는 레거시 한정이다. 최종 캐릭터는 §3.4·`character-anatomy-spec.md`의 해부적 코(콧대·콧방울·콧구멍 비례, 구슬/버튼 스티커 금지)를 따른다.
- **얇은 미소**: 두꺼운 입술 튜브 금지. 가는 로즈/코랄 곡선, 입꼬리 살짝 올림(온화한 미소).
- **매끄러운 레이어드 헤어**: 공/소시지 덩어리 금지. 정수리 볼륨 + 옆으로 쓸어넘긴 사이드 뱅 + 가는 잔머리 + 길고 가늘어지는 록(베지어 곡선 튜브, 끝 둥글게) + 하이라이트 스트랜드. 머리띠·안경은 헤어 표면에 자연스럽게 착용(헤일로처럼 뜨지 않게).
- **3/4 클로즈업 구도**: 정면 박사진 금지. 카메라 눈높이보다 약간 위에서 부드럽게.
- **매트 클레이 질감**: 스페큘러 최소(진주·단추·은테만 약간), 따뜻하고 밝은 조명, 부드러운 대비.
- **호감 체크리스트(반복 검수용)**: 돌출 주근깨 0 · 자연스러운 눈·눈꺼풀 · 매끄러운 머리 · 부드러운 실루엣 · 3/4 구도 · 팔레트 조화 · 얼굴이 어둡지 않고 밝음.

### 3.1 정호 (Jeongho, 코드 식별자 `jeongho`)

- **키**: 약 172cm. 레나(157cm)와 비교해 약 **1.095:1**(172/157 ≈ 1.0955, 레나는 정호의 약 **0.913배**). 씬에서는 레나 파츠 전체를 지면(y=0) 기준 157/172 ≈ 0.91279로 균일 스케일해 반영하며, 두 사람 부츠 밑창이 모두 y≈0에 닿는다.
- **외형**: 짧은 검은 머리, 부드러운 둥근 얼굴, 온화한 미소, 따뜻한 피부톤, 짙은 갈색 눈. 리디자인 기준에 따라 부드러운 계란형 얼굴·얇은 아치 눈썹·자연스러운 해부적 코(콧대·콧방울·콧구멍 비례; 과거 프리뷰의 '작은 버튼 코'는 레거시 프록시 한정이며 최종 기준이 아니다 — §3.4)·얇은 미소·옆으로 쓸어넘긴 레이어드 검은 머리로 구성한다.
- **안경 규칙**: **평소 안경 미착용**. 조사/미스터리 순간에만 둥근 얇은 은테 안경을 착용한다. 씬에서는 안경 메시(링·브리지·템플)를 별도 드로우 리스트(`manGlasses`)로 분리해 일상 샷(t0·t1·t4)에서는 그리지 않고 미스터리 샷(t3 `mystery_glasses`)에서만 그린다.
- **겨울 복장**: 차콜/올리브 파카, 갈색 양털 칼라, 크림 니트, 남색 목도리, 짙은 바지, 장갑, 갈색 부츠.
- **팔레트(씬 기준 RGB, 클레이 근사)**: 피부 `[0.96,0.80,0.68]`, 머리 `[0.09,0.085,0.11]`, 파카 `[0.23,0.26,0.22]`, 양털 칼라 `[0.50,0.34,0.19]`, 크림 니트 `[0.95,0.89,0.76]`, 목도리 `[0.18,0.21,0.31]`, 은테 안경 `[0.84,0.87,0.92]`, 부츠 `[0.38,0.24,0.15]`.
- **성격/움직임 제안**: 차분하고 다정함. 추우면 목도리를 올리고, 핫초코/귤을 건네고, 사진 앞에서 살짝 어색하게 웃는 동작. 걷기는 안정적 보폭에 어깨가 살짝 움츠러듦. 미스터리 순간에는 안경을 쓰고 눈이 커지며 호기심/집중으로 전환.

### 3.2 레나 (Lena, 코드 식별자 `lena`)

- **키**: 약 157cm (정호의 약 0.913배, 정호가 약 1.095배 큼). 씬에서 `LENA_K = 157/172` 유지, 부츠 밑창 y≈0.
- **얼굴**: 부드러운 계란/하트형(deformed ellipsoid, 턱 30% 좁힘·볼 볼륨), 따뜻한 도자기 톤 피부 `[0.99,0.915,0.865]`.
- **주근깨(중요)**: **프리뷰에서는 3D 돌기 제거(불쾌감 원인)** — `w_freckle` 메시·배치 루프·3D 돌출 점을 코드에서 완전히 삭제했다(돌출 주근깨 0). 최종적으로는 필요 시 **매우 옅은 페인팅 텍스처로만 선택 표현, 프리뷰 미표현(사용자 확인 필요)**. 지오메트리 돌기로는 절대 표현하지 않는다.
- **눈**: 얼굴에 깊이 묻힌 납작한 타원 흰자(rz 0.016, 돌출 약 0.01), 흰자 위로 가는 짙은 브라운 속눈썹 아크, 큰 헤이즐/그린 홍채(짙은 테두리 `[0.16,0.28,0.18]` + 초록 본체 `[0.39,0.63,0.39]` + 아래 밝은 그린 포인트 `[0.64,0.86,0.54]`), 큰 흰 하이라이트 + 작은 보조 하이라이트. 홍채가 아래 눈꺼풀에 닿아 아래 흰자 노출 최소.
- **눈썹·코·입**: 가는 구리빛 브라운 아치 눈썹(스핀들 곡선 튜브, 끝 가늘어짐), 최종 캐릭터는 콧대·콧방울·콧구멍 비례를 갖춘 자연스러운 해부적 코(과거 프리뷰의 '작은 버튼 코'는 레거시 프록시 한정 — §3.4, `character-anatomy-spec.md`), 얇고 작은 로즈 미소(가느다란 곡선, 입꼬리 살짝 올림). 볼 블러시는 프리뷰에서 미표현(돌출 금지).
- **머리카락**: 길고 물결치는 구리빛 레드 `[0.72,0.30,0.12]` 매끄러운 캡 + 레이어드 록(사이드 뱅, 얼굴 옆 잔머리, 어깨·가슴 앞으로 흐르는 가늘어지는 긴 록, 뒤통수·등 뒤 매스). 하이라이트 스트랜드 `[0.84,0.42,0.17]`. 크림 니트 머리띠는 머리 위에 낮게 착용(헤일로처럼 뜨지 않게 elliptical band).
- **겨울 복장**: 민트 그린 A라인 울 코트(허리선·밑단 플레어 실루엣), 크림 니트 목도리(랩·매듭)·머리띠·장갑/커프스, 진주 단추 4개, 작은 진주 귀걸이(머리카락에 가리지 않게 앞쪽), 짙은 레깅스, 갈색 털부츠(크림 털).
- **팔레트(씬 기준 RGB, 클레이 근사)**: 피부 `[0.99,0.915,0.865]`, 머리 `[0.72,0.30,0.12]`(하이라이트 `[0.84,0.42,0.17]`, 어두운 층 `[0.57,0.22,0.085]`), 홍채 `[0.39,0.63,0.39]`, 민트 코트 `[0.55,0.83,0.70]`, 크림 니트 `[0.96,0.91,0.80]`, 진주 `[0.99,0.98,0.95]`, 부츠 `[0.40,0.25,0.15]`.
- **성격/움직임 제안**: 밝고 리액션이 큼. 웃을 때 눈이 크게 휘고, 머리카락이 물결치듯 늦게 따라옴. 눈송이를 받거나 손을 흔들고, 정호에게 장난스럽게 머리띠를 씌우는 동작. 미스터리 순간에는 호기심 어린 미소.

### 3.3 클레이 룩 가이드

- **재질과 해부의 분리(2026-12-15 개정)**: 클레이 룩은 점토의 부드러운 **표면·매트한 반사·따뜻한 팔레트·수제 요철**로 표현하고, **인체 비례·골격·관절·얼굴 해부·머리카락 층과 흐름은 사실적으로 상세 모델링**한다. 이전 프리뷰의 로우폴리 프록시 실루엣·과장된 큰 눈·튜브형 머리카락은 최종 외형 기준이 아니다(§3.4, `character-anatomy-spec.md`).
- 매트한 표면(스페큘러 최소화 — 점토 파츠는 기본 0, 은테 안경·진주·트리 장식만 약한 하이라이트), 약간의 수제 점토 느낌(표면 요철/손자국/불규칙함), 따뜻하고 부드러운 팔레트. 표정은 해부 구조를 유지한 shape key·눈꺼풀/눈썹/입 움직임으로 살린다.
- **범위 명시**: 현재 프리뷰 씬의 레거시 kit(램버트/블린-퐁 머티리얼 + 조명 + postFX) 표현은 클레이 룩의 **근사**일 뿐이다. 최종 클레이/툰 셰이딩(소프트 스텝, 외곽선, AA/슈퍼샘플링, 점토 질감)은 **Stage 11에서 옵트인으로 구현·검증 완료**(`docs/design/stage11-plan.md` §6, `docs/review/stage11-2026-12-15.md`; `hw.kit.clay`, `postFX` `aa`/`outline`, 미사용 시 기존 경로 비트 동일). 최종 장면 적용·캐릭터 품질은 Stage 12다.

### 3.4 사실적 인체·얼굴·머리카락 요구 (2026-12-15 사용자 지시, 최종 캐릭터 필수)

- **신체 비례·구조**: 성인 사실적 **약 7.2~7.5등신**(정호 172cm ~7.4, 레나 157cm ~7.3, 각자 성별에 맞는 독립 비례), 쇄골·어깨·흉곽·허리·골반·무릎·복사뼈 랜드마크, 팔·다리 길이와 관절 위치, 손가락 5지(장갑 안에서도), 발·부츠 형태, 목·척추·무게중심을 사실적으로 구성한다. 치비·단순 도형 조립·과장된 축소 비율 금지.
- **얼굴**: 눈높이·3분할·눈/눈썹/코/입/귀 비례와 측면 실루엣을 해부적으로 맞춘다. 별도 안구(각막·홍채·동공), 위/아래 눈꺼풀 두께·속눈썹 라인·내안각, 콧대·콧방울·콧구멍, 큐피드 보우·입꼬리·인중, 귀 구조를 모델링한다. 과장된 거대 눈·돌출 흰자·막대 눈썹·두꺼운 입술 튜브 금지. 피부 미세 색 변화는 임베드 페인팅 텍스처로 선택 표현하며 3D 돌출 주근깨는 금지.
- **머리카락**: 헤어라인·성장 방향을 갖춘 다층 구조, 뿌리→끝 가늘어지는 곡선 록, 잔머리·하이라이트 스트랜드. 정호는 짧은 검은 머리의 자연스러운 헤어라인·옆으로 쓸어넘긴 결, 레나는 얼굴 옆 프레이밍 레이어·S자 물결·가슴/등 앞뒤 매스·구리빛 층별 색 변화. 공/헬멧/소시지 튜브 금지, 머리띠·목도리·칼라 접촉 반영.
- **복장**: 몸 위에 두께를 가진 옷으로 제작(어깨 솔기·소매·칼라·주머니·니트 짜임·털·단추·부츠 형태). 해부 실루엣이 복장 안에서도 읽히게 한다.
- **리그·표정**: 해부 위치 기반 관절 계층·부드러운 스킨 웨이트, 깜빡임/미소/눈썹/입 shape key, 머리카락 그룹. 관절 변형 시 붕괴·관통 없음.
- **상세 기준·검증 체크리스트**: `docs/design/character-anatomy-spec.md` §2~§5. 최종 합격 기준에 인체·얼굴·머리카락 사실감 검수를 포함한다(§7).

## 4. 스토리보드 (20~24초, 24초 기준, 6~7비트 오프닝)

아래 표는 예시이며 최종 컷·타이밍·카메라·애니메이션은 Stage 12에서 확정한다. 모든 샷은 오리지널이며 그래비티 폴즈의 샷/로고/상징을 베끼지 않는다.

| 시간 | 샷 | 내용 | 카메라 | 조명 | 비고 |
|---|---|---|---|---|---|
| 0.0–3.5s | S1 미스터리 오프닝 | 눈 내리는 상트페테르부르크 운하·다리·고전 건물. 창문 불빛과 눈발, 어딘가 수상한 겨울 밤 | 로우 앵글 와이드, 천천히 전진/하강 | 짙은 남색 밤 + 창문/가로등 노랑 | 도시·시즌 소개, 눈 파티클 |
| 3.5–7.0s | S2 이사 온 아파트 | 박스 더미와 새해 트리가 있는 따뜻한 아파트. 레나와 안경 없는 정호가 짐을 풀거나 트리를 꾸밈 | 실내 미디엄 2샷, 느린 푸시인 | 앰버 실내광 + 창밖 차가운 블루 | 키 차이·겨울 복장·일상 케미 |
| 7.0–10.5s | S3 마트료시카 발견 | 박스 속 낡은 마트료시카/열쇠 발견. 정호가 안경을 쓰자 마법 같은 비밀이 보이기 시작, 놀라는 정호와 웃는 레나(코믹) | 소품 클로즈업 → 2샷 | 따뜻한 실내광에 청록/보라 반짝임 시작 | 안경 규칙 첫 제시, 코믹 리액션 |
| 10.5–14.5s | S4 눈길 산책과 비밀 비네트 | 눈길을 걷는 두 사람 주변으로 얼음 밑 룬 문자, 불새/얼음 생명체, 집귀신(домовой) 같은 비밀 비네트가 스쳐 지나감 | 사이드 트래킹 미디엄 2샷 | 눈 반사 + 가로등/페어리 라이트 + 마법 청록/보라 | 오리지널 비밀 훅 시각화(제안) |
| 14.5–18.0s | S5 자정의 시계탑/광장 | 자정의 시계탑과 광장. 종소리와 함께 불꽃·등불이 터지고 운하에 빛이 번짐. 둘이 손을 잡고 올려다봄 | 로우 앵글, 불꽃 위로 틸트 | 차가운 밤 + 불꽃 주황/금색 + 페어리 라이트 | 새해/크리스마스 감정 고점 |
| 18.0–21.0s | S6 따뜻한 아파트/건배 | 트리 앞 거실, 뜨거운 음료/샴페인 잔 건배와 웃음. 마트료시카가 은은히 빛나고 둘의 케미가 마무리 | 미디엄 → 살짝 클로즈업, 핸드헬드 느낌 | 따뜻한 앰버 실내 + 트리 전구 보케 | 정호 무안경 일상 복귀, 감정 절정 |
| 21.0–24.0s | S7 타이틀 카드 | 눈·등불·마트료시카 모티프 위 오리지널 타이틀 텍스트, 페이드아웃 | 고정/느린 줌아웃 | 어두운 블루 + 따뜻한 글로우 | 타이틀 최종안 사용자 확정 필요 |

비고: 20~22초로 압축 가능. S1~S7은 한 테마의 변주로 연결하며 그래비티 폴즈 특유의 구도/로고/캐릭터/상징을 사용하지 않는다.

## 5. 오디오 방향

- **대사·내레이션 없음(사용자 확정)**. 음악 + 효과음만 사용한다.
- **오리지널 테마 음악(미정, 사용자 확정 필요)**: 신비로운 인트로(차가운 패드/벨, 낮은 텐션) → 경쾌하고 모험적인 멜로디 전개(리듬·현악/아코디언·타악기 등은 미정) → 타이틀 스팅(짧은 상승/해결). 그래비티 폴즈 오프닝 테마의 멜로디·편곡·분위기 복제는 금지이며, 오리지널 멜로디만 사용한다.
- **효과음 제안**: 눈바람, 발자국, 종이 박스/테이프 소리, 마법 반짝임/글리치, 종소리, 불꽃, 코믹 슬라이드/팝, 잔 부딪히는 소리.
- **구현 계획(외부 python3 없음)**: Stage 12에서 **Rust로 WAV PCM 절차적 오디오**(오리지널 멜로디/효과음 합성)를 생성하고, **ffmpeg CLI**로 H.264+AAC MP4 마감 예정. 외부 python3 프로세스는 사용하지 않는다. 현재는 오디오/영상 합성 **미구현·미검증**.

## 6. 기술 계획 (기간은 추정치, 실측 아님)

상세 에이전트·Blender 자산 파이프라인은 `docs/design/agent-pipeline-plan.md` 참조.

| 단계 | 범위 | 산출물/검증 | 예상 기간(추정) |
|---|---|---|---|
| Stage 10 — 저작 루프 + 에이전트 툴체인 | `hwagent` Rust 에이전트 CLI(단일 명령 렌더+검증+수집+summary), python-free 스모크, 컨택트시트(png crate) 생성, MCP `width`/`height`/결과·에러 조회, 카메라 `up` 지정, glTF 루프/poseBlend 보강, 씬 작성 피드백 루프. **Blender 5.3.0 헤드리스 자산 빌드 단계**(bpy는 에셋 빌드 내부에서만, 외부 python3 0) | 기존 baseline/스모크 md5 불변 + MCP E2E 스모크 + `smoke_teaser_characters.sh` python-free 통과 | 1~2일 |
| Stage 11 — "툰/클레이 룩" (**완료 2026-12-15**) | 옵트인 스텝/소프트 셰이딩(`hw.kit.clay` 32B uniform, legacy 6 entry+PBR 2 entry), 매트 클레이 머티리얼(점토 grain·wrap·rim), 깊이 기반 외곽선, AA/SSAA 1..=4(`postFX` `aa`/`outline`). 기존 경로는 미사용 시 비트 동일 | `STAGE11 SMOKE OK`(22프레임 2회 22/22 md5·t0=t1=t15·음성 18/18·1080p aa2+outline w2+shadow+bloom 2회 1920×1080 md5 일치·render_ms 195/194 avg 194·texture_bytes 24930304), `cargo test --release` 42/42, `BASELINE OK (4)`, 기존 스모크 13종 OK, `MCP SMOKE` mp4 md5 불변, `TEAR CONTRACT OK (7)`. Khronos 10/10 재프로브는 캐시 부재로 미검증(`docs/design/stage11-plan.md` §6) | 1~2주(추정) |
| Stage 12 — 티저/오프닝 제작 (**클레이 기준 재작성 대기**) | 기존 사실적 인체 기준 정의는 2026-12-22 효력 정지(문서 상단 참조). 재작성 시 범위: 클레이/비닐 정호·레나 캐릭터·소품·환경 `.glb`(리그·표정·애니메이션), 1080p 렌더, 타이틀/컨택트시트 합성, 절차적 오디오, ffmpeg 마감 — 최종 범위는 재작성 계획에서 확정 | 재작성 계획의 합격 기준(사용자 시각 판정 포함)에 따라 재확정. 기존 20~24초·사실감 기준은 폐기 | 별도 계획 수립 후 산정 |

원칙: Stage 10·11은 엔진 변경이므로 기존 no-effect 보장(baseline/GLTF7/8/Khronos 10/10 불변)을 유지해야 한다. Stage 12의 텍스트/오디오 합성은 현재 엔진에 내장 기능이 없으므로 **외부 python3 프로세스 없는** Rust(png/WAV)·ffmpeg CLI·Blender 헤드리스(bpy는 에셋 빌드 내부 한정) 파이프라인으로 처리하는 계획이다. Blender는 에셋 제작만 하며 렌더링·물리 베이크는 하지 않는다(물리 시뮬레이션 필수 샷 없음; 대안은 §1 역할 분담). 메시 전용 Blender 자산 PoC(§9.1), 캐릭터 리그·morph·임베드 PNG PoC(§9.2), CC0 Poly Haven Lantern_01 임포트→정리→렌더 PoC(§9.3)가 완료됐다. 1080p 단일 프레임 최악 조합은 Stage 11에서 검증됐고(`docs/design/stage11-plan.md` §6), 최종 캐릭터 리그·표정/입모양·머리카락 물리, Geometry Nodes, 20~24초 분량 1080p 렌더 시간, 오디오/타이틀/마감은 여전히 미구현·미검증이다(§10). 기간은 모두 **추정치**이며 측정 근거가 없다.

## 7. 최종 합격 기준

- 길이 20~24초, 24fps, 1920×1080, H.264 + AAC MP4.
- 2회 렌더 프레임 md5 일치(결정론).
- 기존 `stage3/regress.sh` baseline 및 기존 스모크 md5 불변.
- 원본 커플 사진이 저장소(추적 경로)에 포함되지 않음.
- 그래비티 폴즈 IP(캐릭터·로고·명칭·고유 상징·오프닝 테마 멜로디) 미사용·미모방, 오리지널 캐릭터·타이틀·음악 사용.
- 대사·내레이션 없음(음악 + 효과음).
- 정호 평소 무안경 / 조사·미스터리 순간에만 둥근 얇은 은테 안경.
- 키 차이(정호 172cm : 레나 157cm ≈ 1.095:1)가 투샷에서 분명히 보임.
- 정호·레나 최종 캐릭터가 `docs/design/character-anatomy-spec.md`의 인체 비례·얼굴 해부·머리카락 층·복장 두께·리그 변형·호감도 체크리스트를 1080p 프리뷰(정면/측면/3/4/후면/클로즈업)에서 통과함.
- hwaro 파이프라인(스모크·검증·수집·후처리)에 외부 python3 프로세스 0.

## 8. 원본 사진 비공개 원칙

- 참고 사진 `stage3/run/teaser_refs/ref_01.jpg`~`ref_07.jpg`는 `run/`이 ignored이므로 저장소에 추적되지 않는다. **절대 커밋/추적 경로로 복사하지 않는다.**
- 캐릭터는 확정된 특징(머리색·안경 규칙·코트·분위기·복장 색)을 바탕으로 한 오리지널 스타일라이즈드 해석이며, 사진 자체를 텍스처/에셋으로 사용하지 않는다. 이번 문서·툴링 작업에서는 사진을 열람하거나 복사하지 않았다.
- 그래비티 폴즈의 캐릭터·로고·명칭·디자인·고유 상징은 사용하지 않는다.

## 9. 이번 캐릭터 프리뷰 실측 (2026-12-15 python-free 스모크 최종 실행 결과만 기재)

- 수정 파일: `docs/design/teaser-plan.md`, `docs/design/agent-pipeline-plan.md`, `stage3/examples/hwagent.rs`, `stage3/Cargo.toml`, `stage3/scenes/teaser_characters_scene.js`, `stage3/smoke_teaser_characters.sh`.
- 씬: `hw.kit`만 사용(원시 `hw.tri`/`hw.reset` 0, `Math.random`/`Date.now`/`new Date` 0, 결정론 LCG 눈송이 유지). 5프레임(1280×720)으로 확장, SHOTS 순서와 이름: `wide_two_shot`, `jeongho_closeup`, `lena_closeup`, `mystery_glasses`, `warm_two_shot`.
  - t0 `wide_two_shot`: 일상 와이드 2샷. 정호 무안경·레나, 키 차이·겨울 복장·눈밭/트리/스카이라인 배경.
  - t1 `jeongho_closeup`: 정호 클로즈업, 무안경(일상), 온화한 미소. 부드러운 계란형 얼굴·얇은 아치 눈썹·작은 버튼 코(프리뷰 한정; 최종은 §3.4 해부적 코)·매끄러운 짧은 검은 머리.
  - t2 `lena_closeup`: 레나 클로즈업(키 0.913배 반영). 3D 돌출 주근깨 0, 얼굴에 깊이 묻힌 큰 헤이즐/그린 눈·긴 속눈썹 라인·큰 하이라이트, 가는 구리빛 아치 눈썹, 작은 버튼 코(프리뷰 한정; 최종은 §3.4 해부적 코), 얇은 로즈 미소, 매끄러운 레이어드 구리빛 빨간 머리·낮게 착용한 크림 머리띠.
  - t3 `mystery_glasses`: 미스터리 2샷. 정호가 둥근 얇은 은테 안경 착용, 둘 사이에 은은하게 빛나는 낡은 마트료시카 소품 + 청록/보라 반짝임, 쿨한 조명·블룸 그레이드로 일상 샷과 구분.
  - t4 `warm_two_shot`: 따뜻한 2샷. 둘 다 무안경, 키 차이 반영.
- 실행: `cd stage3 && bash smoke_teaser_characters.sh` → 마지막 줄 `TEASER CHARACTERS OK` (exit 0). `hwagent run-scene`이 데몬 소켓으로 2회 렌더·검증·복사·summary를 단일 Rust 프로세스로 수행하고, 스크립트 내 외부 python3 토큰/호출은 0(`grep -c python3 smoke_teaser_characters.sh` → `0`).
- 출력 결과 경로: `stage3/artifacts/teaser_chars/frame_0000.png`~`frame_0004.png` (5장 모두 1280×720), `result.json`, `summary.json`.
- 2회 렌더 프레임 md5: **5/5 일치**(`determinism_ok=true`). 5장 모두 서로 다른 md5(`distinct_md5=true`). hwagent 내부 MD5는 `md5 -q` 출력과 일치 확인.
- 렌더 실측(`artifacts/teaser_chars/result.json`, 메인 최종 재검증 실행 기준): `frames=5`, `fps=24/1`, `render_ms=366`, `encode_ms=171`, `mp4_bytes=170064`, `status=done`. 렌더/인코드 시간은 실행마다 변동한다(같은 python-free 실행 회차 관측: 529/244, 546/210, 543/432, 546/209, 583/290, 369/170, 540/187, 366/171 ms — `mp4_bytes`는 170064로 동일). 수정 전 python3 기반 실행은 547/247, 532/195 ms였다.
- 프레임별 md5(이번 최종 실행, 수정 전과 동일):
  - t0 `e6a601f72caa0e0c8358d6db0b55975e`
  - t1 `016c598d27d171e85f5fc3ab8313a865`
  - t2 `722de8e703797296453bfde55b276142`
  - t3 `7eaef96aec37d317ee5cf8f595147f71`
  - t4 `a0d7861963dd9fe4b1e554b1223b96bf`
- js_log의 `TEASER CHAR` 줄 2개(실제 새 로그):
  - `TEASER CHAR jeongho: about 172cm Korean man, soft rounded face with tidy jaw, short black layered side-swept hair, gentle embedded eyes with soft lid line and thin arched brows, small button nose, warm thin smile, no glasses day-to-day with thin round silver wire glasses only in mystery moments, charcoal/olive parka with brown shearling collar, cream knit, navy scarf, gloves, brown boots, matte clay`
  - `TEASER CHAR lena: about 157cm (0.913x jeongho height) Russian woman, soft egg/heart face with warm porcelain skin and no 3D freckles in preview, large embedded hazel-green eyes with soft upper lash line and big highlights, thin copper arched brows, small button nose, small soft rose smile, long smooth layered copper-red wavy hair with highlight strands, cream knit headband, pearl earrings and buttons, mint A-line wool coat, cream scarf/gloves, dark leggings, brown fur boots, matte clay`
- js_log의 `TEASER FRAME` 줄 5개(실제 값):
  - `TEASER FRAME t=0 shot=wide_two_shot draws=276 center=13,32,49 corner=21,20,39`
  - `TEASER FRAME t=1 shot=jeongho_closeup draws=276 center=219,168,128 corner=4,8,24`
  - `TEASER FRAME t=2 shot=lena_closeup draws=276 center=224,208,186 corner=4,9,25`
  - `TEASER FRAME t=3 shot=mystery_glasses draws=296 center=28,142,189 corner=26,26,44`
  - `TEASER FRAME t=4 shot=warm_two_shot draws=276 center=31,22,54 corner=3,8,25`
- 픽셀 sanity(12px 샘플링, 비배경 lum>12, 명도 범위>60 — 전부 ok): t0 6403/6420 lum 7..255, t1 6315/6420 lum 7..255, t2 6358/6420 lum 8..255, t3 6401/6420 lum 9..255, t4 6370/6420 lum 7..255.
- 스모크 wall time(`/usr/bin/time -p bash smoke_teaser_characters.sh`, 같은 로컬 머신·cargo incremental·각 실행 데몬 콜드 스타트, 로컬 1회성 측정이며 일반화 아님):
  - 수정 전(python3 기반) 3회: real **19.86 / 19.28 / 19.12 s** (python3 토큰 5곳 호출)
  - 수정 후(hwagent python-free) 3회: real **3.52 / 5.08 / 3.42 s** (python3 호출 0)
  - 렌더 자체(`render_ms`/`encode_ms`)는 엔진 무변경으로 동일 범위이며, 단축분은 검증/수집 글루(python3 프로세스 기동·순수 Python PNG 디코드) 제거에서 나온다.
- 시각 검증: 이번 문서·툴링 작업에서는 산출 PNG 5장을 눈으로 재검수하지 않았다(미검증). 프레임 md5·치수·픽셀 sanity·js_log 검증만 수행했다.
- `git diff --check` clean. 엔진/기존 자산/기존 스모크/사진/기억 파일 수정 0.

### 9.1 첫 Blender 헤드리스 자산 PoC 실측 (2026-12-15)

- 파일: `stage3/tools/blender/build_teaser_prop.py`(bpy 빌드), `stage3/assets/teaser/clay_matrioshka.glb`, `stage3/scenes/teaser_clay_prop_scene.js`, `stage3/smoke_teaser_asset.sh`.
- 빌드: `blender -b --factory-startup --python tools/blender/build_teaser_prop.py -- assets/teaser/clay_matrioshka.glb` → GLB 451,284 B, 18,144 tris, GLB JSON nodes=1·hw.kit.gltf model.nodes=4(prims 4 확장 → draws=5)·materials 4, extensionsUsed/Required 0, buffers 1(uri 없음), images 0, POSITION/NORMAL/TEXCOORD_0/indices, generator `Khronos glTF Blender I/O v5.3.43`; 빌드 2회 md5 동일 `325549f2a6281c01dffb3c909fc5d8b7`; 빌드 wall 1.05 s(worker 1회 실측).
- 렌더: `cd stage3 && bash smoke_teaser_asset.sh` → exit 0, 마지막 줄 `TEASER ASSET OK`(스모크가 summary의 `determinism_ok=true`·`distinct_md5=true`도 grep로 직접 확인); 2프레임 1280×720 (`clay_hero`, `clay_angle`); frames md5 `9d440810aef35d916b1fb299cb101191`·`4acca854474dc711884ec2b7ea48e95f`; 2회 렌더 2/2 md5 일치·distinct, `determinism_ok=true`; `result.json` render_ms=80·encode_ms=86·mp4_bytes=15446·frames=2·fps=24/1·status=done(메인 최종 재검증 실행 기준; 직전 메인 재검증 관측 87/86 ms·wall 4.82 s, worker 실행 관측 82/78 ms·wall 3.68 s — 실행마다 변동); 최종 스모크 wall 5.24 s(메인); `grep -c python3 smoke_teaser_asset.sh`=0, `grep -c jq`=0. 메인이 PNG 2장을 열어 확인: 겨울 밤 배경·눈 바닥 위 클레이 마트료시카(크림 얼굴·검은 눈·스카프·꽃 장식), 3/4 각도 샷은 구도·회전이 달라 서로 다른 프레임.
- 검증됨: 메시(Bevel+Subdivision apply·smooth·Smart UV Project·Principled baseColorFactor) → GLB → `hw.kit.gltf` 로드 → 렌더 → 2회 결정론. 미검증: 리그/skin·morph·노드 애니메이션·Geometry Nodes·임베드 텍스처·캐릭터 에셋. 로그: `stage3/run/teaser_asset_main_smoke.log`.

### 9.2 캐릭터 리그·morph·임베드 PNG PoC 실측 (2026-12-15, worker 로컬 1회성)

- 파일: `stage3/tools/blender/build_teaser_character.py`, `stage3/assets/teaser/clay_test_character.glb`, `stage3/scenes/teaser_character_rig_scene.js`, `stage3/smoke_teaser_rig.sh`.
- 범위: 정호·레나 완성 모델이 아니라 파이프라인 검증용 오리지널 클레이 테스트 캐릭터(분석적 몸통+머리+양팔, 5-bone armature, skin, shape key 2개 `smile`/`blink`, 단일 `wave` 애니메이션 1.5 s, 128×128 절차적 임베드 PNG baseColor 텍스처).
- 빌드 실측: GLB 122,676 B, 1,892 tris, 954 verts, prims 1, GLB nodes 7, materials 1, skins 1·joints 5, animations 1(`wave`, channels 16, weights_channels 1), morph targets 2, images 1(임베드 `image/png`), extensionsUsed/Required 0, buffers 1(uri 없음), `JOINTS_0`/`WEIGHTS_0`/POSITION/NORMAL/TEXCOORD_0+indices. 빌드 2회 md5 동일 `17c11ec89a1d527874d5a55fb40238f0`.
- 렌더 실측: `cd stage3 && bash smoke_teaser_rig.sh` → exit 0, 마지막 줄 `TEASER RIG OK`. 5프레임 1280×720(`rig_rest`, `rig_lift_a`, `rig_up`, `rig_down`, `rig_up_morph_b`), 2회 렌더 5/5 md5 일치·5/5 distinct, `determinism_ok=true`·`distinct_md5=true`. frames md5는 `agent-pipeline-plan.md` §7.2에 기록. worker 실행 `result.json`: render_ms=131, encode_ms=153, mp4_bytes=25,433, fps=24/1, status=done(실행마다 변동); 스모크 wall 3.72 s(worker 1회, 일반화 아님).
- morph 확인: arm/spine 키가 같고 blink 가중치만 다른 t=2(`rig_up`)와 t=4(`rig_up_morph_b`)의 프레임 md5가 달라 `pose(t, "wave")`가 weights 채널을 반영함을 확인. js_log에 `GLTF_SKIN skins=1 joints=5 skinned_prims=1 max_influences=4`, `GLTF_MORPH morph_prims=1 targets=2 weight_channels=1` 기록.
- 메인 최종 재검증(2026-12-15): `bash smoke_teaser_rig.sh` exit 0, real 5.41 s, `TEASER RIG OK`, 5/5 md5 일치·distinct(위와 동일), `result.json` render_ms=132·encode_ms=68·mp4_bytes=25,433·status=done(실행마다 변동). 메인이 PNG t0/t2/t4를 열어 시각 확인: 스트라이프 니트 텍스처·웃는 얼굴, 팔 포즈 변화, t2(눈 감음 blink)와 t4(눈 뜸)의 morph 차이.
- 미검증: 다중 클립/블렌딩, 최종 캐릭터 품질.

### 9.3 CC0 무료 소품 임포트 PoC 실측 (2026-12-15, worker 로컬 1회성)

- 파일: `stage3/tools/blender/import_teaser_free_asset.py`, `stage3/assets/teaser/free_lantern.glb`, `stage3/assets/teaser/THIRD_PARTY.md`, `stage3/scenes/teaser_free_asset_scene.js`, `stage3/smoke_teaser_free_asset.sh`.
- 입력: `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` (Poly Haven Lantern_01 1k; 원본 5파일 md5는 API 메타와 일치 확인. 작성자 Rajil Jose Macatangay·라이선스 CC0 https://polyhaven.com/license 원문은 researcher가 2026-12-15 1차 확인 — `docs/research/teaser-assets-cc0-2026-12-15.md` §1·§2.1, `stage3/assets/teaser/THIRD_PARTY.md`).
- 빌드 실측: import→정리(KHR_materials_transmission/유리 alpha 제거, brass baseColor JPEG 1장만 유지, glass는 불투명 앰버 baseColorFactor, metallic 0, roughness 0.86/0.82, Specular IOR Level 0.5, sampler minFilter 9987→9729) → GLB 1,009,052 B, 33,902 tris, 20,693 verts, prims 2, nodes 2, materials 2, images 1(임베드 `image/jpeg`), extensionsUsed/Required 0, buffers 1(uri 없음), POSITION/NORMAL/TEXCOORD_0+indices. 빌드 2회 md5 동일 `01cad277a5d5d24dc28a7121807d7b5c`.
- 렌더 실측: `cd stage3 && bash smoke_teaser_free_asset.sh` → exit 0, 마지막 줄 `TEASER FREE ASSET OK`. 3프레임 1280×720(`free_lantern_hero`, `free_lantern_angle`, `free_lantern_close`), 2회 렌더 3/3 md5 일치·3/3 distinct, `determinism_ok=true`·`distinct_md5=true`. worker 실행 `result.json`: render_ms=150, encode_ms=86, mp4_bytes=41,299, fps=24/1, status=done(실행마다 변동).
- 함정 실측: 기본 sampler minFilter 9987(밉맵)에서는 첫/두 번째 작업 frame0이 7픽셀(±1~4/255) 다르게 나왔고, 9729 LINEAR로 바꾼 뒤 3/3 md5 일치(엔진 측 원인은 미진단). 입력 소스 부재 시 명확한 실패 메시지로 exit 1.
- 메인 최종 재검증(2026-12-15): `bash smoke_teaser_free_asset.sh` exit 0, real 3.67 s, `TEASER FREE ASSET OK`, 3/3 md5 일치·distinct(위와 동일), `result.json` render_ms=151·encode_ms=75·mp4_bytes=41,299·status=done(실행마다 변동). 메인이 PNG 3장을 열어 시각 확인: 겨울 밤·눈 위 놋쇠 랜턴과 앰버 유리, 3샷 구도 차이.
- 한계: 33,902 tris로 다소 무거움(경량 후보는 researcher 추천 표 참조; 감면/LOD는 Stage 12에서 필요 시).

## 10. 미구현 / 미검증

- 툰/클레이 셰이딩·외곽선·AA/슈퍼샘플링·점토 표면 질감: **Stage 11에서 옵트인 구현·검증 완료**(2026-12-15, `docs/design/stage11-plan.md`, `docs/review/stage11-2026-12-15.md`). `hw.kit.clay`(32B clay uniform group0 binding1, toon bands 2..=8/softness 0..=0.5, clay grain 0..=1/grainScale 0.5..=64/wrap·rim 0..=1, legacy 6 entry + PBR `fs3p`/`fs3p_shadow`), `hw.kit.postFX` `aa` 1..=4 SSAA(내부 ≤8192px), `outline` 깊이 기반 3D(width 1..=8, threshold 0.01..=1), 3-submit finish·128MiB transient 예산·waiver/로그. 미사용 프레임은 기존 경로·로그·baseline md5 비트 동일. 실측: `cargo test --release` 42/42, `STAGE11 SMOKE OK` 22프레임 2회 22/22 md5·t0=t1=t15 `f4815582…`·toon/wrap/rim/grain/outline/AA box diff ≤0.5/255/PBR clay 4패치 224·clay+shadow `51,54,57`/`136,145,153`·음성 18/18·1080p `aa=2`+outline(w2)+shadow+bloom 2회 1920×1080 md5 `1830b4d1…`·render_ms 195/194 avg 194·texture_bytes 24930304. **미검증/한계**: Khronos 10종 재프로브(캐시 부재), PBR clay 단일 fixture(`gltf_pbr9_roughness.glb`)만 — 비흰 normal/occlusion/emissive 맵 조합·텍스처 PBR clay 미검증, 외곽선은 2D `hw.tri` 미포함·첫 draw 카메라 near/far, `aa` 3/4의 1080p급 대형 해상도·shadow+finish 타 해상도 미검증, finish 예산 초과 등 조기 반환 오류(잡 실패 경로)에서 해당 프레임 transient bytes 미차감 가능(데몬 재시작으로 초기화). `smoke.sh`/`smoke_gltf.sh`/`smoke_texlight.sh`는 `run/` 삭제 때문에 이번 회차 미실행.
- 캐릭터 리그·표정/입모양·머리카락 물리·애니메이션, t3의 놀람/집중 표정 전환: 최종 캐릭터 적용은 미구현(현재 정적 포즈 5컷 프리뷰와 파이프라인 검증용 테스트 캐릭터 리그 PoC만 있음, §9.2). **정호·레나 최종 캐릭터의 사실적 인체 비례·얼굴 해부·머리카락 디테일은 사용자 지시(2026-12-15)로 확정된 필수 요구이며 `docs/design/character-anatomy-spec.md`에 기준을 정리했으나, 실제 최종 메시·리그·표정은 아직 미제작·미검증이다.** 다중 클립·블렌딩(`loop`/`poseBlend`), 최종 캐릭터 품질은 미검증.
- glTF 캐릭터 에셋/루프 애니메이션: 파이프라인 PoC는 검증됨 — Blender 헤드리스 `.glb` 3종(메시 소품 §9.1, 5-bone skin·morph 2개·`wave` weights 애니메이션·임베드 PNG 테스트 캐릭터 §9.2, CC0 Lantern_01 임포트→정리 §9.3)이 `hw.kit.gltf` 로드·2회 결정론 렌더까지 통과(메인 재검증·PNG 시각 확인 포함). CC0 후보·라이선스 1차 조사는 완료(`docs/research/teaser-assets-cc0-2026-12-15.md`; Poly Haven 후보 12종+예비 4종 등), 실제 최종 사용 자산 선정·추가 반입은 Stage 12. **미검증/미구현**: Geometry Nodes 산출물 export, 다중 애니메이션 클립/블렌딩, 1080p 렌더, 최종 정호·레나 캐릭터 에셋, M1 8GB 환경의 물리 시뮬레이션(계획상 미도입), 무료 에셋 실제 최종 선정·대량 반입, 폰트 실제 글리프 렌더(키릴+한글).
- 텍스트/타이틀 및 오디오 합성의 엔진 내장: 미구현. Stage 12에서 **Rust(png crate) 타이틀/컨택트시트 + Rust WAV PCM 절차적 오디오 + ffmpeg CLI(H.264+AAC)** 로 마감 예정이며 외부 python3 프로세스는 쓰지 않는다. 타이틀 폰트 렌더 방식은 Stage 12에서 확정 필요. 오디오는 아직 한 프레임도 생성·검증되지 않았다.
- Blender 내장 bpy 사용 범위(에셋 빌드 한정)는 사용자 확인 사항이며, 대안(정적 `.blend` + CLI만)도 `docs/design/agent-pipeline-plan.md`에 명시했다.
- Stage 10 엔진 갭(MCP `width`/`height` 입력, 카메라 `up`, glTF loop/poseBlend, contact sheet)은 **2026-12-15 해소·메인 재검증 완료**(`docs/design/stage10-plan.md` §실행 검증: cargo test 38 passed, `smoke_stage10.sh` → `STAGE10 SMOKE OK`, regress `BASELINE OK (4)`, smoke_mcp md5 불변, tear 7). Khronos 10종 재프로브는 캐시 부재로 이번 회차 미검증.
- 1920×1080 렌더 시간: Stage 11에서 단일 프레임 최악 조합 실측 완료(1920×1080 `aa=2`+outline w2+shadow+bloom+clay/toon 1f `render_ms=195/194 avg 194`, `texture_bytes=24930304`; 1080p aa2 outline HDR 1f `render_ms=48`; 실행마다 변동). 20~24초(480~576프레임) 분량 렌더 시간은 여전히 미측정.
- Stage 10 저작 루프·Stage 11 클레이/툰 셰이딩: 완료(2026-12-15). Stage 12 본 작업: 미착수. 본 문서의 기간 추정치는 실측 근거 없는 추정이다.
- 최종 타이틀, 세부 비밀 플롯/에피소드, 클레이 룩 강도, 의상 미세 조정, 음악 구체안: **사용자 확정 필요**.