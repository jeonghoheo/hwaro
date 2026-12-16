# hwaro 에이전트 파이프라인·Blender 헤드리스 자산 계획

- 기준일: 2026-12-15
- 상태: **계획 + Phase 1 완료 + 역할 분담 확정 + CC0 무료 에셋 하이브리드 승인 + Blender 자산 PoC 3종 검증 + Stage 10 저작 루프 구현·메인 재검증 완료 + Stage 11 클레이/툰·외곽선·AA 구현·메인 재검증 완료(2026-12-15)** (Stage 12 착수 전)
- 브랜치: `feat/teaser`, 기준 커밋: `10e8966`
- 관련 문서: `docs/design/teaser-plan.md` (§1, §3, §6, §9, §10), `docs/design/character-anatomy-spec.md` (정호·레나 인체·얼굴·머리카락 사실감 스펙)

## 1. 사용자 요구와 해석 (2026-12-15)

사용자 원문 요지: **"에셋들을 만들거나 사용할 경우 블렌더 헤드리스로 해서 사용하고, 파이썬을 제거해서 성능을 크게 향상시키고 싶어. 에이전트용에 맞게 미친 듯이 최적화하고 싶어."**

해석:

1. **에셋 생성·사용 = Blender 5.3.0 헤드리스**: `/opt/homebrew/bin/blender` 설치 확인(실측 `Blender 5.3.0`, build date 2026-11-10). 캐릭터·소품·환경 제작/리그/모프/애니메이션을 Blender headless로 수행하고 `.glb`를 hwaro `hw.kit.gltf`로 로드한다.
2. **외부 python3 프로세스 제거**: hwaro 파이프라인(스모크·검증·수집·후처리·오디오)에서 외부 python3 프로세스를 0으로 만들어 성능을 크게 향상시킨다.
3. **에이전트용 극한 최적화**: 에이전트가 단일 명령으로 렌더→검증→수집→요약을 끝내고, 사람이 읽을 짧은 출력 + 기계 판독 JSON을 남기도록 한다. 불필요한 프로세스 기동·왕복·빌드를 줄인다.

### 1.1 역할 분담 정본 (2026-12-15 사용자 확인)

- **Blender 5.3.0 헤드리스 = 무대 소품 제작소(에셋 전용)** — ① 정밀 모델링(Boolean/Bevel/Subdivision) ② 절차적 생성(Geometry Nodes) ③ UV Unwrap ④ 리그·키프레임 ⑤ glTF export. **렌더링·물리 베이크는 Blender가 하지 않는다**(MacBook Air M1에서 Blender 렌더는 비현실적). 에셋 빌드는 `blender -b --factory-startup --python ...` 내부 bpy만 사용한다.
- **hwaro(Rust wgpu = 네이티브 WebGPU/Metal) = 무대 조명·촬영 감독(렌더러)** — 모든 프레임 렌더·후처리·MP4 인코드는 hwaro. 에이전트 표면은 Psychoscript JS 씬 + MCP + `hwagent`.
- **TypeGPU/TypeGPU Kit은 도입하지 않는다** — 2026-12-13 안D(Rust wgpu + Psychoscript) 결정 유지. 2026-12-15 재조사(`docs/research/typegpu-kit-fit-2026-12-15.md`): `@typegpu/kit` 0.1.3(2026-12-04, MIT)은 TypeGPU 기반 TS GPU 모듈 모음(브라우저/React Native; 공식 headless 런타임 경로 없음, Node+dawn.node는 테스트 도구), TypeGPU 0.12.12·headless PR #3558 open 유지 → Rust wgpu 데몬 대체·추가 의존 근거 없음. 참고만 할 패턴: 버전 일치 스킬/.md 문서 배포, root를 빌리는 모듈 계약, GPU 없는 recordingRoot + dawn.node 테스트 분리.
- **물리 시뮬레이션 정책** — `docs/research/sim-vs-webgpu-2026-12-15.md`: Blender 5.3 Mantaflow(액체/가스)·Cloth는 CPU 전용(매뉴얼·개발 포럼 확인), "TypeGPU/WebGPU로 넘기면 훨씬 빠르다"는 **조건부(부분참)** — WebGPU 천 논문은 WebGL 대비, WGSL f32 atomic 없음, storage buffer 기본 128MiB 한도, 비동기 readback, 구현 비용. **현재 티저 기획에 액체·천 시뮬레이션 필수 샷이 없다** → 시뮬레이터(Blender 베이크·TypeGPU·WebGPU compute)를 도입하지 않는다. 스카프·눈 등은 키프레임/스킨/절차 셰이더/Rust CPU 사전계산→glTF 모프·버텍스 애니메이션으로 처리한다. hwaro에는 현재 compute op/pipeline이 없다(코드 grep 확인) — 추후 액체 샷이 기획에 추가되면 저해상도 Blender CPU 베이크로 프로토타입 후 필요 시 hwaro wgpu compute를 신규 엔진 작업으로 검토한다. M1 8GB에서의 베이크 실측 시간·메모리는 미확인.

## 2. 솔직한 제약 — "완전 zero-Python"은 어디까지인가

- **Blender 헤드리스 스크립팅은 Blender 내장 `bpy`(Python)를 사용한다.** 따라서 Blender 자동화를 포기하지 않는 한 "완전 zero-Python"은 불가능하다.
- **기본안**: `bpy`는 **에셋 빌드 시에만** `blender -b --factory-startup --python <build_script.py>` 내부에서 사용한다. 그 외 모든 것 — hwaro 스모크, 검증, 수집, 컨택트시트, 후처리, 오디오, ffmpeg 마감 — 은 **Rust(hwagent 내부 MD5 포함) + ffmpeg + 셸** 로 처리해 **외부 python3 프로세스 0**을 유지한다(jq 의존도 제거). 이는 사용자 지시를 "외부 python3 프로세스 0"으로 해석한 것이다.
- **대안(사용자 확인 필요)**: 정적 `.blend` 파일을 Blender GUI/수동으로만 만들고 명령줄은 `blender -b file.blend --python-expr ...` 없이 export CLI만 쓰는 방식. 모델링 자동화/재현성이 약해진다. bpy 사용 범위(빌드 스크립트 한정 vs 정적 .blend)와 허용 여부는 **사용자 확인 사항**이다.

## 3. Blender → glTF 자산 파이프라인

1. **제작**: Blender 5.3.0 헤드리스로 클레이/툰 캐릭터·소품·환경을 모델링, 리그(skins), morph targets, node TRS/weights 애니메이션까지 구성한다.
2. **출력 위치**: `.glb`를 `stage3/assets/teaser/` 아래 추적 경로에 출력한다(현재 `clay_matrioshka.glb`, `clay_test_character.glb`, `free_lantern.glb`와 `THIRD_PARTY.md` 존재; `characters/` 디렉터리는 비어 있음).
3. **로드**: 씬 JS에서 `hw.kit.gltf("assets/teaser/... .glb")`로 로드한다.
4. **원본 사진 금지**: `stage3/run/teaser_refs/` 사진은 열람 전용이며 텍스처·에셋으로 사용하지 않고 추적 경로로 복사하지 않는다.
5. **Draco·웹 최적화 압축은 쓰지 않는다**: `glb.rs`가 모든 extensions를 거부하므로 `KHR_draco_mesh_compression`·meshopt·KHR_materials_*는 로드 불가(테스트 `glb.rs:3420`이 `KHR_draco` 거부 확인). 목표는 Three.js/브라우저 "0.1초 로드"가 아니라 hwaro 로드 + 결정론 렌더 + 에이전트 왕복 시간이며, 클레이 저폴리 메시 + baseColorFactor(필요 시 임베드 PNG/JPEG)로 충분하다.
6. **Blender 5.3 exporter 실측 함정(PoC 3종)**: (a) Principled BSDF `Specular IOR Level` 0.35 기본값은 `KHR_materials_specular` 확장을 만들어 hwaro가 거부 → 0.5로 두어 extensions 0 달성. (b) Blender 5.3에서 `primitive_uv_sphere_add`/`torus_add`/`object.join`은 실행마다 face 순서가 달라 GLB md5가 달라짐 → 분석적 메시 생성·수동 병합으로 빌드 2회 md5 동일 확보. (c) exporter는 기본 삼각형 mode 4를 JSON에 생략 → `mode ?? 4`로 검사. (d) shape key morph target을 기본 옵션으로 내보내면 소스가 대부분 0인 델타에 sparse accessor가 생겨 hwaro가 거부(`glb accessor ... uses sparse storage`) → `export_try_sparse_sk=False`, `export_try_omit_sparse_sk=False`로 비-sparse export. (e) armature action과 shape-key action을 `ACTIONS` 모드로 내보내면 `wave`, `wave.001` 2개 애니메이션이 되고 weights 채널이 분리됨 → `export_animation_mode='ACTIVE_ACTIONS'` + `export_nla_strips_merged_animation_name='wave'`로 하나의 `wave`(1.5 s, channels 16, weights_channels 1)로 병합. (f) glTF import 재질을 그대로 두면 IOR 0/검정 specular tint/clearcoat roughness 값 때문에 `KHR_materials_clearcoat/specular/ior`가 남음 → 노드 트리를 Principled 기본값에서 재구성하고 `Specular IOR Level` 0.5, metallic 0, roughness만 설정. (g) Blender 기본 sampler `minFilter=9987`(밉맵)의 1024×1024 JPEG 텍스처는 첫 작업과 두 번째 작업의 frame0이 7픽셀(±1~4/255) 다르게 렌더됨 → sampler를 `9729` LINEAR(밉 없음)로 바꾸자 2회 렌더 3/3 md5 일치. export 옵션: `export_format='GLB'`, `export_yup=True`, `export_draco_mesh_compression_enable=False`, 메시 전용 `export_apply=True`/`export_animations=False`, 리그 `export_skins=True`, `export_morph=True`, `export_morph_animation=True`, `export_animations=True`, `export_apply=False`.
7. **무료 에셋 하이브리드(2026-12-15 사용자 승인)**: 정호·레나·마트료시카·타이틀 로고·음악은 **오리지널**, 상트페테르부르크 겨울 배경·일반 소품·텍스처·폰트·(선택)효과음은 **CC0/오픈 라이선스** 무료 에셋을 Blender 헤드리스로 임포트→정리→재수출해 사용한다. CC0 우선, CC-BY는 영상·문서 크레딧 가능 시만, CC-BY-NC/ND/SA·라이선스 불명확·팬아트/브랜드 IP·출처 불분명 AI 생성물·Gravity Falls 자산 금지. 모든 외부 자산은 `stage3/assets/teaser/THIRD_PARTY.md`에 이름·출처 URL·작성자·라이선스·원본 해시·수정 내역·결과물 해시를 기록한다. 후보·라이선스 1차 조사: `docs/research/teaser-assets-cc0-2026-12-15.md`(Poly Haven 후보 12종+예비 4종, Kenney·Quaternius·ambientCG, OFL 폰트).
8. **정호·레나 최종 캐릭터 사실감 요구(2026-12-15 사용자 지시)**: 정호·레나(오리지널)는 클레이 **재질**을 유지하되 인체 구조·성인 비례(약 7.2~7.5등신, 정호 172cm/레나 157cm 독립 비례)·얼굴 해부(눈·눈꺼풀·눈썹·코·입·귀·측면 실루엣)·머리카락 다층 구조·복장 두께·리그/표정을 **사실적 기준으로 상세 제작**한다. 상세 스펙·검수 체크리스트: `docs/design/character-anatomy-spec.md`. 원본 사진은 계속 열람 전용이며 텍스처·형상 소스로 쓰지 않는다. 실제 최종 캐릭터 메시·리그·표정은 Stage 12에서 제작·검증 예정(현재 미검증).

### hwaro `src/glb.rs` 제약 (실제 조사 결과, 코드 확인)

- **GLB v2만**: 12바이트 헤더 magic `0x46546c67`, version `2`만 허용(`glb.rs` version 체크). JSON chunk + 선택적 BIN chunk.
- **extensions 금지**: 전역 `extensionsUsed`/`extensionsRequired`/`extensions` 및 노드·재질·텍스처·이미지·스킨·애니메이션 등 각 객체의 `extensions`를 `reject_extensions`로 거부.
- **단일 임베드 BIN**: 버퍼 1개만 허용, `buffer.uri`(외부 uri) 거부.
- **이미지 임베드 PNG/JPEG만**: `image.uri` 거부(임베드 bufferView PNG/JPEG만 지원, 외부 uri 금지).
- **primitive mode TRIANGLES만** (`MODE_TRIANGLES = 4`).
- **텍스처 좌표 `TEXCOORD_0`만**: `texCoord` 0 외 거부, `TEXCOORD_0`는 VEC2 FLOAT 또는 normalized UNSIGNED_BYTE/SHORT.
- **스킨 `JOINTS_0`/`WEIGHTS_0` 최대 4 영향**: VEC4, `JOINTS_1`/`WEIGHTS_1` 거부, 조인트 u8/u16·가중치 f32 또는 normalized u8/u16, 스킨당 조인트 최대 128.
- **렌더 캔버스 상한**: `store.rs:61-62`에서 `width`/`height` ≤ 4096 검사. 텍스처 자체의 픽셀 상한은 코드에서 확인되지 않았고(미확인), 제출 예산(아래 128MiB)만 확인됨.
- **제출 시 전체 예산 ≤ 128MiB**: 디코드 텍스처(밉체인 포함) + 캔버스 합산이 `TEXTURE_CAP_BYTES = 128 * 1024 * 1024` (`store.rs`) 이하여야 submit이 통과한다(`main.rs` submit-time admission check).
- **경로 규칙**: `.glb` 경로는 **stage3 루트 상대 경로**만 허용(`assets/... .glb`), `..` 등 루트 이탈 및 비-`.glb` 확장자 거부(`glb.rs` path confinement).
- 추가 상한(참고): `MAX_VERTS=4_000_000`, `MAX_MORPH_TARGETS=32`, `MAX_DEPTH=32`, sparse accessor·외부 버퍼 거부.
- **Blender export 설정 검증 상태(2026-12-15)**: (1) 메시 전용 클레이 마트료시카로 export→`hw.kit.gltf` 로드→2프레임 렌더·2회 결정론 md5 일치 검증(§7.1). (2) 오리지널 클레이 테스트 캐릭터로 5-bone skin(`JOINTS_0`/`WEIGHTS_0`, max influences 4), morph targets 2개(`smile`/`blink`), 단일 `wave` 애니메이션(1.5 s, armature TRS + `weights` 채널), 임베드 PNG baseColor 텍스처를 export→`hw.kit.gltf` 로드→`pose(t, "wave")` 5프레임 렌더·2회 결정론 md5 일치 검증(§7.2). 같은 arm/spine 포즈에서 blink 가중치만 다른 t=2/t=4 프레임 md5가 달라 `pose()`가 weights 애니메이션을 반영함을 확인. (3) CC0 Poly Haven Lantern_01 glTF import→정리→export→3프레임 렌더·2회 결정론 검증(§7.3). **미검증**: Geometry Nodes 산출물 export, 여러 클립/블렌딩, `JOINTS_1`/`WEIGHTS_1`(hwaro가 거부), 1080p 렌더, M1 8GB 물리 시뮬레이션.

## 4. 에이전트 최적화 원칙

- **단일 명령 end-to-end**: `stage3/examples/hwagent.rs`의 `hwagent run-scene`으로 create_session→submit→status 폴링→result→프레임/result.json 복사→검증→summary.json 작성을 1회 실행으로 끝낸다.
- **JSON 요약/에러**: `artifacts/<out>/summary.json`에 scene·치수·프레임·seed·runs·`frames_md5`·`distinct_md5`·`determinism_ok`·`checks[{name,ok,detail}]`·`result{render_ms,encode_ms,mp4_bytes,fps,status}`·`timings{total_ms,run_ms}`를 남기고, 사람용 짧은 체크/측정 줄(`-- measurements`, `md5 t0=...`)을 콘솔에 출력한다.
- **결정론 md5**: Rust 내부 표준 MD5 구현(외부 crate·외부 명령 불필요)로 2회 렌더 프레임 바이트 비교 + md5 출력. `md5 -q`와 일치 확인.
- **데몬 재사용**: 스모크는 자기 네임스페이스(`run/teaser_chars_root`, `run/teaser_chars.sock`)로 데몬을 1회 기동하고 `hwagent`가 소켓으로 재사용한다(작업별 데몬 재기동 없음, 종료 시 shutdown).
- **불필요한 빌드/왕복 최소화**: 기존 python3 글루(프로세스 5회 기동 + 순수 Python PNG 언필터 루프) 제거. `cargo build --release --bins --examples`는 incremental이며 스모크가 그대로 1회 수행.
- **컨택트시트로 시각 검수(Stage 10 구현 완료)**: `Params.contact_sheet {tiles, tile_width, cols}` 옵트인 시 데몬이 Rust `png` crate로 `contact_sheet.png`(선택 인덱스·최근접 이웃·행우선 그리드·텍스트 라벨 없음)를 생성하고 `result.json`/MCP `hwaro_result`/`hwagent summary.json`에 경로·치수·메타를 노출한다. 비활성 잡은 파일·필드 없음. 상세 의미론·실측은 `docs/design/stage10-plan.md`.
- **로그 분리**: 빌드/데몬/검증 대용량 로그는 `run/teaser_chars_*.log` 파일로 남기고 콘솔은 요약만 출력한다.
- **Stage 10 엔진 갭 해소(2026-12-15)**: MCP `width`/`height`/`contact_sheet` 입력과 `hwaro_result` 확장 필드·failed 잡 `isError=true`, 카메라 `up` 옵션(유한·비영·비평행 검증), glTF `pose(t,anim,opts)`/`wrapTime` loop·구간과 `poseBlend`(1..=8 클립, 가중 nlerp), contact sheet, `hwagent --sheet-*` 구현·검증 완료.

## 5. Python 제거 마이그레이션 단계

- **Phase 1 (이번 작업 완료)**:
  - `stage3/examples/hwagent.rs` 신규 Rust CLI + `stage3/Cargo.toml` example 등록.
  - `stage3/smoke_teaser_characters.sh` 재작성: 외부 python3 호출 0(`grep -c python3 smoke_teaser_characters.sh` → `0`), 빌드→정적 검사→데몬 기동→hwagent→measurements→`TEASER CHARACTERS OK`.
  - 결과물: `artifacts/teaser_chars/frame_0000..0004.png`, `result.json`, `summary.json`; `run/teaser_chars_checks.log`.
- **Phase 2 (예정)**: 기존 `smoke*.sh`/`regress.sh`의 JSON/PNG/md5/시간 글루를 `hwagent`/`jq`/Rust로 치환. 제약: 아티팩트 바이트·md5 불변, `BASELINE OK (4)`·기존 스모크·Khronos 10/10 재검증.
- **Phase 3 (예정)**: `stage3/tools/make_gltf_fixtures.py`(호출 3곳)·`gltf_coverage_probe.py`를 Rust로 이식(픽스처 md5 바이트 동일·10/10 유지) 후 `.py` 제거. 위험 시 일시 유지 여부는 사용자 확인.

## 6. Rust + ffmpeg 마감 (외부 python3 없음)

- **컨택트시트/타이틀**: Rust `png` crate로 프레임 합성·타이틀 이미지 생성. 타이틀 폰트 렌더 방식은 Stage 12에서 확정(현재 미구현).
- **오디오**: Rust로 WAV PCM 절차적 오디오 합성(오리지널 멜로디 + 효과음; 그래비티 폴즈 테마 모방 금지). 현재 미구현·미검증.
- **영상 마감**: ffmpeg CLI로 H.264+AAC MP4 mux. 현재 티저 본편 마감은 미구현·미검증(프리뷰는 엔진 내장 `anim.mp4` 인코드 사용).

## 7. 실측 벤치마크 (2026-12-15, 로컬 1회성, 일반화 아님)

환경: 같은 로컬 머신, 각 회차 `cd stage3 && /usr/bin/time -p bash smoke_teaser_characters.sh`, cargo incremental, 각 실행마다 데몬 콜드 스타트, 시각 워밍업 조건 혼재.

| 조건 | 회차 1 (real) | 회차 2 (real) | 회차 3 (real) | 외부 python3 호출 |
|---|---|---|---|---|
| 수정 전 (python3 기반 스모크) | 19.86 s | 19.28 s | 19.12 s | 5 (스크립트 내 토큰 5) |
| 수정 후 (hwagent python-free 스모크) | 3.52 s | 5.08 s | 3.42 s | 0 |

- 렌더 자체(`result.json`의 `render_ms`/`encode_ms`)는 엔진을 변경하지 않았으므로 동일 범위다: 수정 전 547/247, 532/195 ms; 수정 후 측정회차 529/244, 546/210, 543/432, 546/209, 583/290, 369/170, 540/187, 366/171 ms (실행마다 변동; `mp4_bytes=170064`, 프레임 md5 5개는 수정 전후 동일). 수정 후 추가 메인 최종 재검증 1회 real 5.16 s(exit 0, `TEASER CHARACTERS OK`).
- 단축분은 python3 프로세스 기동·JSON 글루·순수 Python PNG 디코드 제거에서 나온다. 측정은 로컬 1회성 수치이며 다른 기기·조건으로 일반화하지 않는다.

## 7.1 첫 Blender 헤드리스 자산 PoC 실측 (2026-12-15, 로컬 1회성)

- 파일: `stage3/tools/blender/build_teaser_prop.py`, `stage3/assets/teaser/clay_matrioshka.glb`, `stage3/scenes/teaser_clay_prop_scene.js`, `stage3/smoke_teaser_asset.sh`.
- 빌드: `/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_teaser_prop.py -- assets/teaser/clay_matrioshka.glb` → GLB 451,284 B, 18,144 tris, GLB JSON nodes=1·hw.kit.gltf model.nodes=4(prims 4 확장 → draws=5)·materials 4, extensionsUsed/Required 0, buffers 1(uri 없음), images 0, POSITION/NORMAL/TEXCOORD_0/indices, generator `Khronos glTF Blender I/O v5.3.43`; 빌드 2회 md5 동일 `325549f2a6281c01dffb3c909fc5d8b7`; 빌드 wall 1.05 s(worker 1회 실측).
- 렌더: `cd stage3 && bash smoke_teaser_asset.sh` → exit 0, 마지막 줄 `TEASER ASSET OK`(스모크가 summary의 `determinism_ok=true`·`distinct_md5=true`도 grep로 직접 확인); 2프레임 1280×720 (`clay_hero`, `clay_angle`); frames md5 `9d440810aef35d916b1fb299cb101191`·`4acca854474dc711884ec2b7ea48e95f`; 2회 렌더 2/2 md5 일치·distinct, `determinism_ok=true`; `result.json` render_ms=80·encode_ms=86·mp4_bytes=15446·frames=2·fps=24/1·status=done(메인 최종 재검증 실행 기준; 직전 메인 재검증 관측 87/86 ms·wall 4.82 s, worker 실행 관측 82/78 ms·wall 3.68 s — 실행마다 변동); 최종 스모크 wall 5.24 s(메인); `grep -c python3 smoke_teaser_asset.sh`=0, `grep -c jq`=0. 메인이 PNG 2장을 열어 확인: 겨울 밤 배경·눈 바닥 위 클레이 마트료시카(크림 얼굴·검은 눈·스카프·꽃 장식), 3/4 각도 샷은 구도·회전이 달라 서로 다른 프레임.
- 검증됨: 메시(Bevel+Subdivision apply·smooth·Smart UV Project·Principled baseColorFactor) → GLB → `hw.kit.gltf` 로드 → 렌더 → 2회 결정론. 미검증: 리그/skin·morph·노드 애니메이션·Geometry Nodes·임베드 텍스처·캐릭터 에셋. 로그: `stage3/run/teaser_asset_main_smoke.log`.

## 7.2 캐릭터 리그·morph·임베드 PNG PoC 실측 (2026-12-15, worker 로컬 1회성)

- 파일: `stage3/tools/blender/build_teaser_character.py`, `stage3/assets/teaser/clay_test_character.glb`, `stage3/scenes/teaser_character_rig_scene.js`, `stage3/smoke_teaser_rig.sh`.
- 빌드: `blender -b --factory-startup --python tools/blender/build_teaser_character.py -- assets/teaser/clay_test_character.glb` → GLB **122,676 B**, 1,892 tris, 954 verts, prims 1, GLB nodes 7, materials 1, skins 1·joints 5, animations 1(`wave`, duration 1.5 s, channels 16, weights_channels 1), morph targets 2, images 1(임베드 `image/png`, bufferView), extensionsUsed/Required 0, buffers 1(uri 없음), attributes POSITION/NORMAL/TEXCOORD_0/JOINTS_0/WEIGHTS_0+indices, materials metallicFactor 0·roughnessFactor 0.9, generator `Khronos glTF Blender I/O v5.3.43`. 빌드 2회 md5 동일 `17c11ec89a1d527874d5a55fb40238f0`.
- 렌더: `cd stage3 && bash smoke_teaser_rig.sh` → exit 0, 마지막 줄 `TEASER RIG OK`; 5프레임 1280×720, shots `rig_rest`, `rig_lift_a`, `rig_up`, `rig_down`, `rig_up_morph_b`(t=0/0.1667/0.375/0.75/1.125 s). 2회 렌더 5/5 md5 일치·5/5 distinct(`determinism_ok=true`, `distinct_md5=true`). frames md5 `d80c4a3320e0c9cc279a6cd1ba1f98ff`, `f2d033cea9323f77ece8d7b4a27919dc`, `9f62e6a53cfd5962487fc5ff619f7865`, `69d74f9a913079f648783e385996745f`, `daf6cc0f3f02b0e6fac2f657f6ea67ce`. worker 실행 `result.json`: render_ms=131, encode_ms=153, mp4_bytes=25,433, fps=24/1, status=done(실행마다 변동). 스모크 wall 3.72 s(`/usr/bin/time -p`, worker 1회, 일반화 아님).
- js_log에서 확인: `GLTF_SKIN ... skins=1 joints=5 skinned_prims=1 max_influences=4`, `GLTF_MORPH ... morph_prims=1 targets=2 weight_channels=1`, `GLTF ... images=1 textures=1 animations=1 duration=1.5`, `TEXTURE ... mip_levels=8 format=Rgba8UnormSrgb`. `t=2 rig_up`와 `t=4 rig_up_morph_b`는 arm_l/arm_r/spine 키가 동일하고 blink 가중치만 1.0 vs 0.0으로 다르며 렌더 md5가 서로 다름 → weights 애니메이션이 `pose()`에서 반영됨.
- 메인 최종 재검증(2026-12-15, 수정 없음): `cd stage3 && bash smoke_teaser_rig.sh` → exit 0, real 5.41 s, `TEASER RIG OK`; 2회 렌더 5/5 md5 일치·5/5 distinct(위 프레임 md5와 동일), `result.json` render_ms=132·encode_ms=68·mp4_bytes=25,433·fps=24/1·status=done(실행마다 변동). 메인이 PNG 중 `frame_0000`(t=0)·`frame_0002`(t=2)·`frame_0004`(t=4)를 열어 시각 확인: 스트라이프 니트 텍스처(틸/크림/적갈색)와 웃는 얼굴이 보이고, 팔 포즈가 t0↔t2에서 달라지며, t2는 눈이 감긴 blink 형태·t4는 눈을 뜬 형태로 morph 차이가 보인다.
- 미검증: 다중 애니메이션 클립/블렌딩(`loop`/`poseBlend`), 1080p, 최종 캐릭터 모델 품질.

## 7.3 CC0 소품 임포트→정리→렌더 PoC 실측 (2026-12-15, worker 로컬 1회성)

- 파일: `stage3/tools/blender/import_teaser_free_asset.py`, `stage3/assets/teaser/free_lantern.glb`, `stage3/assets/teaser/THIRD_PARTY.md`, `stage3/scenes/teaser_free_asset_scene.js`, `stage3/smoke_teaser_free_asset.sh`.
- 입력: `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` (Poly Haven Lantern_01, 작성자 Rajil Jose Macatangay, CC0 — https://polyhaven.com/license 원문·https://api.polyhaven.com/info/Lantern_01 를 researcher가 2026-12-15 1차 확인, `docs/research/teaser-assets-cc0-2026-12-15.md` §1·§2.1; 로컬 원본 5파일 md5는 API 메타와 일치 확인 — `THIRD_PARTY.md`).
- 빌드: import→카메라/라이트 제거·transform apply→재질 정리(transmission/normal/ARM 제거, brass는 baseColor JPEG 1장만, glass는 불투명 앰버 baseColorFactor, metallic 0, roughness 0.86/0.82, Specular IOR Level 0.5, sampler minFilter 9987→9729) → GLB **1,009,052 B**, 33,902 tris, 20,693 verts, prims 2, nodes 2, materials 2, images 1(임베드 `image/jpeg` bufferView), extensionsUsed/Required 0, buffers 1(uri 없음), POSITION/NORMAL/TEXCOORD_0+indices, 스킨/애니메이션 0. 빌드 2회 md5 동일 `01cad277a5d5d24dc28a7121807d7b5c`.
- 렌더: `cd stage3 && bash smoke_teaser_free_asset.sh` → exit 0, 마지막 줄 `TEASER FREE ASSET OK`; 3프레임 1280×720(겨울 밤 배경·눈 바닥/마운드 모두 kit), shots `free_lantern_hero`, `free_lantern_angle`, `free_lantern_close`. 2회 렌더 3/3 md5 일치·3/3 distinct(`determinism_ok=true`, `distinct_md5=true`). frames md5 `61562010c46a63b9ce36bb11962d8394`, `56d7867b9bbf30ccc3b7a62c90d7ce6b`, `dfb102a8247a8201e7101b5259ce8ef2`. worker 실행 `result.json`: render_ms=150, encode_ms=86, mp4_bytes=41,299, fps=24/1, status=done(실행마다 변동; `TEXTURE ... mip_levels=1`).
- 입력 소스가 없으면 스크립트가 명확한 실패 메시지로 exit 1. 스모크 스크립트 내 외부 interpreter/JSON-processor 토큰 0.
- 메인 최종 재검증(2026-12-15, 수정 없음): `cd stage3 && bash smoke_teaser_free_asset.sh` → exit 0, real 3.67 s, `TEASER FREE ASSET OK`; 2회 렌더 3/3 md5 일치·3/3 distinct(위 프레임 md5와 동일), `result.json` render_ms=151·encode_ms=75·mp4_bytes=41,299·fps=24/1·status=done(실행마다 변동). 메인이 PNG 3장(`frame_0000..0002`)을 열어 시각 확인: 겨울 밤 배경·눈 바닥/마운드 위 놋쇠 랜턴과 앰버색 유리, 3샷 구도·각도가 서로 다름.
- 한계: 정리 후에도 33,902 tris로 다소 무겁다(경량 후보 `painted_wooden_bench` 630폴리 등은 researcher 추천 표 참조). 감면/LOD는 Stage 12에서 필요 시 적용.

## 7.4 Stage 10 저작 루프 실측 (2026-12-15, 메인 재검증)

- 파일: `stage3/src/{store,sheet,main,glb,engine,mcp}.rs`, `stage3/examples/{hwagent,mcp_stage10}.rs`, `stage3/scenes/stage10_scene.js`, `stage3/scenes/stage10_negative_scene.js`, `stage3/smoke_stage10.sh`(신규, 외부 python3/jq 토큰 0), `docs/design/stage10-plan.md`.
- 구현: S10-A 컨택트시트(옵트인, `sheet.rs`, 검증·result.json·Job), S10-B glTF `pose(t,anim,opts)`/`wrapTime`(clamp/repeat/pingpong·구간) + `poseBlend`(1..=8 클립, translation/scale/morph 선형 가중 평균·rotation 최단경로 가중 nlerp·정규화, CPU deform 1회, 단일 클립은 기존 `pose` 비트 동일), S10-C 카메라 `up`(view/basis 일관, 평행·영벡터·비유한 에러), S10-D MCP `width`/`height`/`contact_sheet`·`hwaro_result` 확장(frames_dir/frame_pattern/png_count/contact_sheet exists/js_log_tail 등)·failed 잡 `isError=true` terminal 오류, `hwagent --sheet-tiles/--sheet-tile-width/--sheet-cols/--expect-same/--min-nonbg-pct`.
- 메인 재검증 실행(2026-12-15): `cd stage3 && cargo test --release` → `38 passed; 0 failed`; `bash smoke_stage10.sh` → `STAGE10 SMOKE OK`(real 5.13 s, 8프레임 320×240 2회 md5 일치, `contact_sheet.png` 128×96·536 B·md5 `b0998f860ed838ef7f7739b4f14e657a` 2회 일치, 타일 픽셀 최근접 공식 오차 0, skin/morph/camera-up 픽셀 통과, 음성 8종 명시 에러 후 데몬 생존, hwagent `HAGENT OK`, MCP `MCP10 OK pass=14 fail=0`); `bash regress.sh` → `BASELINE OK (4)`(4씬 PNG md5 불변); `bash smoke_mcp.sh` → `MCP SMOKE OK pass=10 fail=0 ... mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1`(불변); `bash tear/run.sh --node` → `TEAR CONTRACT OK (7)`; `git diff --check` clean.
- 기존 스모크 전부 통과(worker 로그 `run/stage10_smoke*.log`, 메인 재확인: KIT/POSTFX/TEXLIGHT/MULTITEX/SCENEFINISH/GLTF/GLTFEXT/GLTFHARD/GLTF7/GLTF8/PBR9/TEASER CHARACTERS/ASSET/RIG/FREE ASSET OK). 기존 자산 md5 불변: `clay_matrioshka.glb` `325549f2…`, `clay_test_character.glb` `17c11ec8…`, `free_lantern.glb` `01cad277…`. `Cargo.lock` 변경 0, `Cargo.toml`은 예제 등록만. Khronos 10종 재프로브는 `run/gltf_probe/samples` 캐시 부재로 이번 회차 미검증(Stage 8 기록은 과거 값).
- 참고: 기존 `smoke.sh`가 `run/`을 정리하면서 ignored `run/teaser_free_src/Lantern_01/` 원본과 `run/stage10_before.log`가 삭제됐고, worker가 Poly Haven files API md5 일치로 원본 5파일을 복원한 뒤 `smoke_teaser_free_asset.sh`를 재실행했다(결과물 GLB md5 불변).

## 8. 로드맵 / 추정 (일부 완료, 나머지 추정)

1. **Stage 10 (완료, 2026-12-15)** — 저작 루프 + 에이전트 툴체인: `hwagent` 확장, python-free 스모크, 컨택트시트, MCP width/height·카메라 up·glTF loop/poseBlend, JSON/에러 개선. 검증·한계는 §7.4·`docs/design/stage10-plan.md`. Blender 헤드리스 자산 빌드 단계 통합은 PoC 3종·Stage 12 빌드 스크립트로 이행.
2. **Stage 11 (완료, 2026-12-15)** — 클레이/툰 셰이딩·깊이 외곽선·SSAA(`docs/design/stage11-plan.md`, `docs/review/stage11-2026-12-15.md`): `hw.kit.clay`(32B uniform·toon/clay WGSL·legacy 6+PBR 2 entry), `postFX` `aa` 1..=4·`outline`, 3-submit finish·128MiB 예산·waiver. `STAGE11 SMOKE OK`(22프레임 2회 22/22 md5·음성 18/18·1080p aa2+outline+shadow+bloom 2회 1920×1080 md5 일치·render_ms 195/194·texture_bytes 24930304), `cargo test --release` 42/42, `BASELINE OK (4)`, 기존 스모크 13종·`smoke_mcp` md5·`TEAR CONTRACT OK (7)` 불변. Khronos 10종 재프로브는 캐시 부재로 미검증.
3. **Stage 12** — Blender 헤드리스 자산 제작·검증(캐릭터/소품/환경 `.glb`), 1080p/오디오(Rust WAV)/타이틀(Rust png)/ffmpeg 마감(추정 1~2주).
4. **다음 단계**: Stage 10 완료(§7.4) → Stage 11 완료(2026-12-15, 위 2항) → **Stage 12** 오리지널 정호·레나 캐릭터(`docs/design/character-anatomy-spec.md`의 사실적 인체·얼굴·머리카락 기준)·CC0 배경/소품·1080p 20~24초·Rust WAV/타이틀·ffmpeg 마감. 남은 미검증: Geometry Nodes 산출물 export, 최종 캐릭터 리그 적용(Stage 10 다중 클립 블렌딩은 검증), 20~24초 분량 1080p 렌더 시간(1080p 단일 프레임 최악 조합은 Stage 11에서 실측), M1 8GB 물리 시뮬레이션(계획상 미도입), Khronos 10종 재프로브(캐시 부재), Stage 11 PBR clay 단일 fixture·2D 외곽선 미포함·finish 조기 반환 예산 한계(`docs/design/stage11-plan.md` §6).

기간은 모두 측정 근거 없는 추정치다.