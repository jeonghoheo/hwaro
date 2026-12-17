# MacBook Air M1 16GB 작업 도구 조합 조사 (2026-12-17)

- 기준일: 2026-12-17 (모든 URL·레지스트리·로컬 파일을 이 날짜에 조회)
- 대상: https://github.com/azakhary/humanoit, ComfyUI, Blender, three.js, TypeGPU, TypeGPU Kit, https://github.com/MengTo/Skills/tree/main/agent-skills
- 메인 실측 기기: MacBook Air `MacBookAir10,1`, Apple M1 8코어(4P+4E), **16GB 통합 메모리**(17,179,869,184 B), macOS 27.0.1(26A434), 디스크 여유 422GiB. 설치: Blender 5.3.0, Node 22.23.5, npm 10.9.9, bun 1.3.14, Rust 1.100.0, Python 3.9.6, uv, ffmpeg/ffprobe, Command Line Tools. 브라우저: Brave 158.1.100.62·Safari(Chrome/Edge 없음).
- 로컬 ComfyUI 실측: `~/ComfyUI` 0.48.0, `.venv` CPython 3.12.13, 체크포인트 `sd_xl_base_1.0.safetensors` 1개, 추가 custom node 없음, `output/`에 생성물 없음, `127.0.0.1:8188` 응답 없음(미기동).
  출처: `system_profiler SPHardwareDataType`, `sysctl -n hw.memsize`, `sw_vers`, `df -h /`, 버전 명령, 로컬 디렉터리·파일 읽기(2026-12-17).
- 방법: Code Mode `researcher` 4회(Humanoit, ComfyUI, MengTo, TypeGPU/Kit·three.js·Blender) + `explore` 1회(작업 방식)가 스키마 JSON만 반환(파일 쓰기 0). 조사원은 AI 모드 조사 스킬을 1~2회 쓰고 공식 문서·GitHub API·npm/PyPI/Hugging Face 레지스트리를 대조했으며, 메인이 레지스트리·원문·로컬 파일을 다시 확인했다. AI 모드 답변은 2차 자료로만 취급한다.
- 표기: **확인** = 1차 원문·레지스트리·로컬 대조, **추론** = 확인 사실의 조합, **미확인** = 근거 부족. 관련: [작업 방식 재점검](../review/workflow-review-2026-12-17.md)

## 결론: 이 일에는 이 도구

현재 작업(클레이/비닐 인형 티저 + hwaro 엔진)에서 렌더·자산·이미지·프리뷰는 **hwaro + Blender 5.3.0 + 이미 설치된 ComfyUI + three.js**로 닫는다. **TypeGPU/Kit은 웹 실험실 한정**(hwaro 렌더 경로 밖), **MengTo Skills는 선택 3~5개만** 원본 무수정+적응표로 들인다. **Humanoit은 지금 바로 편입하지 않는다**: 2026-12-15 생성된 2일차 저장소, Epic EULA 자산, hwaro glTF 제약과 정면 충돌, Chrome/Edge 미설치, 헤드리스 export 없음. 사람의 실사 인체 캐릭터 편집이 다시 필요해질 때만 라이선스·샘플 GLB 대조를 통과시켜 스파이크한다.

| 작업 | 1순위 도구 | 연결 방법 | 경계(하지 않는 일) | M1 16GB 쾌적 조건 |
|---|---|---|---|---|
| 3D 자산(캐릭터·소품·리그·GLB) | Blender 5.3.0 헤드리스(최신 5.3.1 배포 중) | bpy 빌드 스크립트 → `.glb` → hwaro `hw.kit.gltf` 로드. 공식/CC0 베이스 메시에서 시작 | 최종 렌더·물리 베이크를 Blender로 하지 않음. glb.rs 제약을 넘는 export(확장·sparse·조인트 128 초과) 금지 | 에셋 빌드만(수초~수십초). 렌더는 hwaro. 5.3.1 업데이트는 승인 후 |
| 최종 프레임·영상·결정론 검증 | hwaro (Rust wgpu/Metal, Psychoscript) | `hwagent run-scene`·MCP·contact sheet, 2회 렌더 md5·`BASELINE OK (4)` | 대체 렌더러 없음. TypeGPU/Kit·three.js를 렌더 경로에 넣지 않음 | 1080p 1컷 render_ms 200ms 안팎 기록(클레이 POC). 모든 파이프라인 종점 |
| 컨셉·참조 이미지·텍스처·마스크·업스케일 | ComfyUI 로컬(`~/ComfyUI` 0.48.0 + SDXL) + **Draw Things 확장 백엔드 채택(2026-12-17, 실측 2.85×)** | ComfyUI HTTP `POST /prompt`·`GET /history/{id}`·`/view`로 요청. 그래프의 Draw Things Sampler가 로컬 gRPC 7859로 Draw Things 엔진에 위임 → PNG를 참조·텍스처·마스크로 사용 | 14B 영상 모델·FLUX.2/Qwen-Image급·클라우드/파트너 API·Bridge/DT+ 쓰지 않음. 최종 프레임은 hwaro | 1024px 이하 1장씩·무료 로컬만. 실측 1024²·20스텝: 기본 MPS 427.64초 vs Draw Things 150.28초. 작업 후 gRPC·ComfyUI 서버 종료 |
| 빠른 웹 프리뷰·인터랙티브 3D 데모 | three.js 0.187.0 (`three/webgpu` WebGPURenderer, WebGL2 폴백) | 같은 GLB를 로컬 서버로 띄워 브라우저에서 OrbitControls·GLTFLoader·TSL로 확인, 화면 캡처로 공유 | 최종 납품 영상 대체 아님. hwaro glb 제약과 별개 로더 | 낮은 폴리·512~1024 텍스처, DPR 2 이하, 실패 시 WebGL 백엔드 |
| TS WebGPU 셰이더·컴퓨트 실험·웹 고급 효과 | TypeGPU 0.12.12 (+ `@typegpu/three` 0.12.2 TSL 브리지), 필요 시 `@typegpu/kit` 0.1.3 | 브라우저 단일 페이지 랩에서 셰이더·파티클·readback 실험 → 아이디어만 hwaro WGSL로 이식 | hwaro 엔진 의존성 아님(2026-12-15 결정 유지). Node/dawn은 공식 런타임 아님 | 데모 1개·버전 핀. Kit 0.x 마이너가 API를 깨면 three TSL 단독으로 회귀 |
| 인간형 캐릭터 인터랙티브 편집 | Humanoit — **보류·실험** | (한다면) Chrome/Edge+Humanoit Companion → export OBJ/GLB → Blender 재가공 → hwaro | 현재 클레이/비닐 인형 티저 주력에 쓰지 않음. hwaro 직접 로드 금지. 에셋 라이선스 확인 없이 저장소·빌드 반입 금지. 온라인 Nano Banana/Tripo 금지 | Chrome/Edge 설치(승인), 464MB+ 다운로드, EULA 검토, 2일차 릴리스 0, RAM 요구 미문서 → 비용 큼 |
| 작업 절차·레퍼런스(스크린샷 보고·검증 루프·점수표·셰이더 레시피) | MengTo Skills 선택 3~5개 (MIT) | 원본 무수정 복사 + ADAPTATION·NOTICE·LICENSE → 자동 호출 | 301개 전체 복사 금지. 유료 API(Tripo/Seedream/HeyGen 등)·자동 push/publish 지시 실행 금지 | 문서 중심이라 가벼움. 스크립트는 사람 승인 후 1회 검증 |

## 흐름

### 작업물 흐름

```mermaid
flowchart LR
  A["참조·컨셉·텍스처<br/>ComfyUI 로컬 (SDXL)"] -->|"참조 PNG·마스크"| B["3D 자산<br/>Blender 5.3 헤드리스"]
  B -->|"GLB (glb.rs 제약 통과)"| C["최종 렌더·영상·검증<br/>hwaro (Rust wgpu/Metal)"]
  B -->|"같은 GLB"| D["빠른 웹 프리뷰·데모<br/>three.js 0.187"]
  D -.->|"선택: 셰이더·컴퓨트 실험"| E["TypeGPU 0.12.12<br/>+ Kit 0.1.3"]
  F["Humanoit<br/>보류"] -.->|"한다면 OBJ/GLB → 재가공"| B
  G["MengTo Skills P0 3종<br/>절차 레이어"] -.-> A
  G -.-> B
  G -.-> C
  G -.-> D
```

원본: [m1-toolchain-flow-2026-12-17.mmd](m1-toolchain-flow-2026-12-17.mmd)

| 단계 | 하는 일 | 도구 | 다음으로 넘기는 것 / 통과 기준 |
|---|---|---|---|
| 1. 참조·이미지 | 컨셉·참조·텍스처·마스크·업스케일 | ComfyUI 로컬(기존 `~/ComfyUI` 0.48.0+SDXL) | PNG. 1024px 이하·1장씩, 실측 전 속도 약속 없음 |
| 2. 자산 | 모델링·리그·리깅·GLB | Blender 5.3.0 헤드리스 | GLB: extensions 0·단일 BIN·JOINTS_0 4영향·조인트 ≤128·sparse 없음·128MiB 이하 |
| 3. 본선 | 최종 프레임·영상·검증 | hwaro | 2회 렌더 md5·`BASELINE OK (4)`·contact sheet. 최종 출력은 여기서만 |
| 4. 옆길 A | 같은 GLB 빠르게 미리보기·인터랙티브 데모 | three.js 0.187 | 브라우저 동작·스크린샷 1장. 최종 영상 대체 아님 |
| 5. 옆길 B | 셰이더·파티클·readback 실험 | TypeGPU(+Kit 0.1.3) | 웹 실험실만. 아이디어만 hwaro WGSL로 이식 |
| 보류 | 실사 인간형 캐릭터 편집 | Humanoit | 라이선스 검토·샘플 OBJ/GLB→Blender 경유 통과 전 편입 안 함 |
| 가로 레이어 | 진행 스크린샷·검증 루프·점수표 | MengTo Skills P0 3종 | 원본 무수정+ADAPT/NOTICE/LICENSE, 유료 API·push 스킬 제외 |

### 에이전트 작업 흐름

```mermaid
flowchart TD
  U["사용자 요청"] --> M["메인 에이전트"]
  M -->|"조사·탐색"| R["Code Mode researcher / explore"]
  M -->|"구현"| W["worker"]
  R -->|"스키마 JSON"| M
  W -->|"변경 파일 + 실행 로그"| M
  M -->|"델타 검수"| V["reviewer"]
  V -->|"지적 최대 7건"| M
  M --> G{"작업 종류별 관문"}
  G -->|"엔진·코드"| G1["스모크·2회 md5·BASELINE OK"]
  G -->|"시각물"| G2["스크린샷·레퍼런스 대조·사용자 판정"]
  G -->|"조사"| G3["출처 URL·날짜, 미확인 분리"]
```

원본: [m1-agent-flow-2026-12-17.mmd](m1-agent-flow-2026-12-17.mmd)

실측·스파이크 결과는 §7 0·0b와 `docs/review/`에 기록했다: 기본 MPS 1024×1024·20스텝 1장 427.64초, Draw Things 확장 150.28초(2.85×).

## 1. Humanoit (azakhary/humanoit) — 실험/보류

| 항목 | 확인 내용(기준일 2026-12-17) |
|---|---|
| 정의·기능 | 브라우저 기반 오픈소스 3D 캐릭터 에디터. 바디·얼굴 스컬프팅(51 ARKit 표정), 스트랜드 헤어 그루밍, 2D 의상 패턴·봉제·천 시뮬, 애니메이션 Library(Idle 등), 로컬 리그 빌드·export. 제작자 Avetis Zakharyan, 공식 `humanoit.dev`. |
| 성숙도 | 저장소 생성 **2026-12-15T16:09Z**(2일차), 최신 push 2026-12-16T22:46Z(최신 커밋 `8930d80a`), stars 945, forks 138, 열린 8건(PR 7 + 이슈 #7 Android Termux뿐), **릴리스 0건**. MCP/브라우저 호스팅은 "working architecture preview", 게시 전 관리자 라이선스 검토가 남았다고 문서에 명시. |
| 실행 환경 | 에디터는 **데스크톱 Chrome 또는 Edge** 전용(보안 컨텍스트·Service Worker·Web Locks 필요, Chrome 'Apps on device' 권한). 최소 브라우저 버전 미문서. 로컬 실행 Node 22.12+, `npm ci && npm run dev` → `localhost:5848/editor`. **Humanoit Companion 필수**. |
| Companion·용량 | 에디터가 준 일회성 터미널 명령으로 설치(ZIP SHA-256 검증, Node 22.12+ 확인, `~/Humanoit/Companion/<release>`, 리스너 127.0.0.1:5868만). 최초 편집기 파일 약 440MB(README)/464MB(packages.md) + 설치 파일·누락 도구. Companion CLI ZIP 1,728,021 B. 포트레이트 헤어 옵션 약 1.2GB. |
| OS·M1 | 자동 도구 설정 대상은 **macOS 14+ Apple silicon·Intel**, Windows 10+ x64, Linux x64. macOS 런처는 LSMinimum 13.5·ad-hoc 서명(공개 배포 전 Developer ID 서명·notarization 미완료, 개발자 프리뷰). **RAM/VRAM 최소 요구 없음, M1 지명 없음, M1 16GB 실측 없음(미확인)**. Apple silicon은 천 NeDO 학습 업데이트를 Metal(MLX)+CPU contacts로, 패턴 의상은 Metal 프로브 실패 시 CPU 솔버로 폴백. 천 베이크는 uv+CLT가 필요한 개발자 프리뷰. |
| Export | `.humanoit`, Rigged model(GLB, 현재 포즈=bind, 4영향, 2048 아틀라스 PNG 임베드, QA가 **342 조인트** 단언), Animation rig GLB(**1,185 조인트**, 51 표정 morph, Joints only/Shapes 선택, Shapes는 **sparse accessor** 생성, All weights는 다중 JOINTS_n/WEIGHTS_n), Surface model OBJ(지오메트리만), Measurements CSV, Viewport PNG, Material maps ZIP. 게임 헤어 GLB(cards 시 `KHR_materials_anisotropy`). |
| 자동화 | Companion 번들 MCP stdio 서버의 **5도구**(`humanoit_pair`, `inspect`, `open_panel`, `set_hair_color`, `set_garment_color`)만. 기본 inspect-only, 'Allow editor control'로 편집. 일반 스크립트·셀렉터·스크린샷·파일 도구·provider 접근 없음. 프로그래매틱 그루밍·의상 제작은 future work. **공개 CLI/헤드리스 export/HTTP API 없음**(Companion loopback은 패키지 설치 전용). QA가 Playwright 헤드리스 Chromium(`channel:'chrome'`)으로 Export 버튼을 누르는 선례만 있음. |
| 라이선스 | 코드 MIT(에디터·Companion·Soft Porcelain 맵 3장). **모델·데이터·아트워크·미디어는 MIT 제외.** 캐릭터 모델·리그·텍스처는 **Unreal Engine EULA 5.9**(Epic CDN 161개 입력, 웹 에디터도 사용자 라이선스 Epic pack 전제), Momentum Rig Apache 2.0, SAFE-Hair 사진→헤어는 **내부 비상업 연구 전용**(체크포인트 CC BY-NC 4.0, USC-HairSalon 비재배포), NeDO 천은 GPL-3.0-or-later(+Apache-2.0), Stocking detail은 권리 검토 중·재배포 금지, After Hours textile은 배포 미승인. |

**hwaro 관점(추론)**: export는 glTF 2.0 바이너리·임베드 PNG라 형식은 맞지만 342/1,185 조인트가 hwaro 상한 128을 넘고, Shapes는 sparse accessor를 쓰고(거부), All weights는 다중 JOINTS_n(거부), 게임 헤어는 anisotropy extension(확장 전면 거부)을 쓴다. 임베드 2048 아틀라스의 실제 바이트 수는 문서에 없어 128MiB 예산과 비교도 미확인이다. **직접 로드 경로는 없고**, 한다면 "Joints only로 Shapes 끄기 + OBJ 또는 Blender 경유 재리깅"으로 우회해야 한다. 현재 티저 방향(단순 클레이/비닐 인형, `DECISIONS.md` 2026-12-16)에는 MetaHuman급 리얼 인체 편집이 과잉이므로 **지금 편입할 이유가 없다**.

## 2. ComfyUI — 로컬 이미지 파이프라인 (실측: 기본 MPS 427.64초 → Draw Things 확장 150.28초, 채택 2026-12-17)

| 항목 | 확인 내용(기준일 2026-12-17) |
|---|---|
| 로컬 상태 | `~/ComfyUI` **0.48.0**, `.venv` Python 3.12.13(torch 2.15.0·MPS), 체크포인트 `sd_xl_base_1.0.safetensors` 6,938,078,334 B 유지, 확장 `custom_nodes/draw-things-comfyui` v1.15.3(커밋 `0333a152`) 설치 및 uv로 `grpcio`·`flatbuffers`·`protobuf`·`fpzip` 추가, 서버 미기동(테스트 후 종료). 실측 1장: 기본 MPS 427.64초, Draw Things 확장 150.28초 — [기본](../review/comfyui-sdxl-smoke-2026-12-17.md) · [확장](../review/drawthings-comfyui-spike-2026-12-17.md). |
| 공식 지원 | macOS Apple Silicon(M1/M2/M3/M4, Metal acceleration) 지원. MLX가 아니라 **PyTorch MPS** 백엔드(`torch.backends.mps.is_available()`). 설치 경로: Comfy Desktop(공식, macOS 13+, M1+, build당 4.85GB 디스크), Manual(git+venv, Python 3.12~3.14 권장, Chrome 143+ 권장), Portable은 Windows 전용. 공식 Docker 이미지 없음. 공식 문서 브라우저 권장은 Chrome이라 Brave/Safari UI 호환은 미확인(API 자동화는 브라우저 불필요). |
| 모델 크기·16GB 적합성 | SDXL base 1.0 체크포인트 6,617MiB(fp16 UNet 단독 4,897MiB, VAE 160MiB) → 설치본 그대로 1순위. FLUX.1-dev GGUF는 Q4_K_S UNet 6,491MiB + T5-XXL Q3_K_S 2,002MiB 등이지만 **서드파티 city96/ComfyUI-GGUF 노드 필요**, 그 README는 macOS Sequoia에서 2.6 nightly가 'M1 buffer is not large enough'를 내 2.4.1을 요구(마지막 push 2026-01-12). Z-Image-Turbo int8_convrot 5,914MiB + Qwen3-4B fp8 5,371MiB + VAE 320MiB. 공식 트러블슈팅은 GGUF 제거·네이티브 convrot int8/w6a8이 2배 이상 빠르다고 안내. Qwen-Image-Edit-2509 약 55GB·FLUX.2-dev 61,461MiB는 16GB에 적재 불가. |
| 메모리·영상 한계 | 공식 Startup Flags: `--reserve-vram GB`, `--cache-none`, `--vram-headroom GB`; VRAM 모드 플래그는 상호 배타, `--lowvram`은 dynamic VRAM 활성 시 무효. 공식 MCP 문서는 Mac에서 오픈웨이트 모델은 클라우드 연결을 권하고 MiniMax H3·LTX-2.3 등은 Apple GPU에서 쓸 만한 속도가 안 나온다고 명시. 이슈 #13566(open, 작성자 주장=2차)은 MPS의 torch.compile 부재, IC-LoRA CUDA 전용, 14B 모델이 GPU 86°C+를 만든다고 적는다. **M1 16GB 실제 생성 시간·상주 메모리 1차 수치는 미확인.** |
| 에이전트 자동화 | 내장 HTTP `POST /prompt`, `GET /history/{id}`, `GET /view`, `/upload/image`, `/upload/mask`, `POST /free`, `/system_stats`, `/interrupt`, `/object_info`, `/queue` + WebSocket `/ws`(progress·executing·executed 등). `comfy-cli` 1.32.0(PyPI 2026-12-15, GPL-3.0-only, `--json`, 번들 스킬). 공식 로컬 MCP `comfy-mcp` 0.13.0(PyPI 2026-12-15; GitHub Comfy-Org/comfy-mcp 생성 2026-07-01, push 2026-12-15, 408 stars; AGPL-3.0-or-later/상용 듀얼; Python 3.10+, comfy-cli>=1.14, `comfy install` 워크스페이스, 실행 중 ComfyUI 필요; `server_info`·`run_workflow`·`wait_for_job`·`fetch_outputs`·`launch_comfyui`·`stop_comfyui`·`validate_workflow` 등). `comfy-skills` MIT(2026-12-16 push). 비공식 artokun/comfyui-mcp(MIT, 약 1015 stars)는 메타데이터만 확인(미검증). 로컬 설치는 manual git clone이라 comfy-mcp를 쓰려면 별도 cli 워크스페이스가 필요 → **첫 스모크는 내장 HTTP API가 가장 단순**. |
| 라이선스 | ComfyUI 본체 GPL-3.0, Comfy Desktop AGPL-3.0-or-later/상용 듀얼, comfy-mcp AGPL/상용 듀얼, comfy-cli GPL-3.0, ComfyUI-GGUF Apache-2.0, comfy-skills MIT. 모델별 상이: SDXL OpenRAIL++, FLUX.1-dev·FLUX.2-dev 비상업, FLUX.1-schnell·Qwen-Image(-Edit)·Z-Image-Turbo·Wan2.2 Apache-2.0, LTX-2.3 community license. |

**용도(추론)**: 참조 이미지·컨셉아트, 텍스처 변형, 마스크/배경 제거, ESRGAN 타일 업스케일처럼 "hwaro에 넣을 입력 이미지"에 쓴다. 영상 생성은 로컬 대형 모델을 기대하지 않고, 최종 영상은 지금처럼 hwaro가 만든다. 첫 스모크는 기존 SDXL로 1장 생성해 `/system_stats`·소요 시간·메모리·출력 경로를 기록하기 전까지 "쾌적"을 약속하지 않는다.

## 3. Blender 5.3 — 자산 제작 전용

- 공식 5.3.0은 2026-11-10 릴리스, **5.3.1은 2026-12-08에 67개 버그픽스로 배포**(스크립트 씬 구성 크래시 #166367, 5.3.0 특정 brush 파일 크래시 #167151 등). 설치본은 5.3.0이라 5.3.1 업데이트가 가능하나 **설치 변경은 승인 후**. 출처: developer.blender.org 5.3 release notes·corrective_releases, download.blender.org/release/Blender5.3/ (2026-12-17 조회).
- Blender 5.0+는 Apple Silicon Mac만 지원(arm64 dmg만 배포). Cycles Metal은 Apple Silicon + macOS 13.0+에서 GPU 가속 레이트레이싱·디노이즈를 지원하지만 매뉴얼은 복잡한 씬의 메모리 한계를 명시. `-b, --background`·`--cycles-device METAL`은 공식 CLI에 있다. 출처: docs.blender.org manual Installing on macOS·Cycles GPU Rendering·Command Line Arguments (2026-12-17 조회).
- macOS Apple Silicon 헤드리스 시작 SIGSEGV 이슈 #165753·#166275는 개발자(Alaska)가 "AI 에이전트 앱 샌드박스가 Metal 감지를 막아 생기며 5.3 이상에서 고쳐지지만 샌드박스에선 GPU 기능이 동작하지 않는다"고 판정했다(둘 다 archived 종료). 이 프로젝트는 OpenCode 셸에서 Blender 5.3.0 헤드리스 빌드가 이미 성공(클레이 GLB 2회 빌드 md5 동일)했으므로 현 실행 경로는 문제없지만, 새 환경에서 첫 `blender -b` 명령이 Metal 감지 중 크래시하면 샌드박스를 의심하고 재시도·버그 오진단을 멈춘다. 출처: projects.blender.org issues 165753·166275 comments (2026-12-17 조회).
- M1 16GB에서 EEVEE/Cycles 렌더 시간·메모리 공식 벤치마크는 **미확인**(공식 요구사항 페이지 Cloudflare 403, Blender Open Data API 404). 최종 렌더는 계속 hwaro, Blender는 glTF 자산 제작만. 5.3의 glTF/KTX2·Gaussian Splat 임포트 개선은 참고하되, hwaro 로더가 extensions를 거부하므로 hwaro용 GLB는 기존 exporter 설정(§ `docs/design/agent-pipeline-plan.md`)을 유지한다.

## 4. three.js · TypeGPU · TypeGPU Kit — 웹 프리뷰와 실험실

| 항목 | 확인 내용(기준일 2026-12-17) |
|---|---|
| 패키지 버전 | 2026-12-15 이후 npm 릴리스 변경 없음: `three` **0.187.0**(2026-10-30), `typegpu` **0.12.12**(2026-11-26), `@typegpu/kit` **0.1.3**(2026-12-04, typegpu ^0.12.11 요구), `@typegpu/gl` 0.12.11(2026-11-26), `@typegpu/three` 0.12.2(2026-10-16). r188는 미출시이고 187→188 마이그레이션 항목(Float16BufferAttribute, iblIrradiance 제거, LightProbe deprecated 등)이 위키에 선게시. TypeGPU main에는 12-15~16 미배포 커밋(Buffer regions #3272, atomic<vec2u> #3542, query set #3585, breaking struct 이름 추론 제거 #3578)이 쌓여 있다. |
| three.js | `three/webgpu` WebGPURenderer는 WebGLRenderer의 공식 대안으로 WebGPU 미지원 시 WebGL 2 백엔드 자동 폴백, 초기화가 비동기라 `setAnimationLoop()` 또는 `await renderer.init()` 권장. `three/tsl`로 노드 셰이더·포스트(MRT) 작성. `GLTFLoader`는 r187 addons에 존재. 186→187 변경(TSL 타입 승격, PMREM cube render target 전환 등)이 있으니 **0.187.0 정확히 핀**한다. |
| 브라우저 | gpuweb 구현 현황: Chromium(Chrome/Edge) macOS는 113+ 기본, Safari는 macOS/iOS/visionOS 26에서 지원·기본 활성, Firefox Mac Apple Silicon은 145(macOS 26+)/147. MDN은 WebGPU를 아직 "Limited availability—not Baseline"으로 표기하고 HTTPS 보안 컨텍스트 필요. **Brave 158의 WebGPU 기본 활성 여부는 1차 문서 미확인**이며 Brave 1.93+ GPU 핑거프린팅 보호가 vendor/renderer 문자열을 가명 처리·Shields 예외 가능. WebGL2 폴백이 있어 three.js 데모는 안전하다. |
| TypeGPU/Kit 역할 | Kit 0.1.3의 웹 프리뷰·프로토타입 모듈: `gltf` CPU 파싱(mesh·material·skeleton·animation, Draco 옵션), `cameras` orbit/flat/custom/layered, `lighting` sun·sky·fog·shadow·pointShadow(`initAsync`), `text` 빌드 타임 MSDF 아틀라스, `readback` 제출 후 CPU 읽기(1프레임 1회). 한계: core WebGPU 필수(vertex stage storage buffer, compat mode 제약), bind group 4개 중 3개, localhost 밖 HTTPS, Safari는 파이프라인 개별 컴파일·`initAsync` 선컴파일 필요·vec3 uniform struct 래핑, 일부 모듈은 "unstable: minor에서 임의 변경" 표기. **0.1.3은 0.x이며 12-13 킬 커밋(#81 typed readback,#83 TAA,#84 device limits)은 0.1.3 이후 미배포.** |
| 파이프라인 경계 | 2026-12-15 로컬 결정(`docs/research/typegpu-kit-fit-2026-12-15.md`, `docs/design/agent-pipeline-plan.md`)대로 **hwaro는 TypeGPU/TypeGPU Kit을 렌더러로 도입하지 않는다**. three.js/TypeGPU Kit은 자산·프리뷰·실험 레이어에만 둔다: Blender GLB → three.js 로컬 프리뷰·인터랙티브 데모 → 최종 프레임은 hwaro. shader 아이디어(물·볼류메트릭 등)는 브라우저 랩에서 검증한 뒤 WGSL로 옮긴다. |
| 스크린샷 자동화 | Playwright/headless Chromium에서 WebGPURenderer 캡처가 되는지 공식 플래그·안정성 1차 출처 **미확인**. 검증 전에는 헤드리스 WebGPU를 가정하지 않고 실제 Brave/Safari/hosted 브라우저 캡처 또는 WebGLRenderer 폴백으로 먼저 성공을 본다. M1에서 렌더가 1분을 넘거나 스왑으로 불안정하면 Blender 렌더 프리뷰도 중단하고 hwaro로 일원화한다. |

## 5. MengTo Skills (MengTo/Skills/agent-skills) — 선택 3~5개만

- 저장소: MIT(Copyright 2026 Meng To), 2026-02-03 생성, 2026-12-16 push, stars 10,715·forks 1,196, main HEAD `30252786b11773f8249648198b13e3a5cdf2c408`(2026-12-16T12:32:33Z). SKILL.md **301개**, 12개 카테고리(web-design 117, 3d 51, game-development 46, codex 20, illustration 15, video-editing 12, procedural-film 9, ui 9, media 7, game-combat 7, workflow 5, mac-development 3; README의 Illustration 표기는 14로 1개 차이—원인 미확인). 174개 폴더에 `agents/openai.yaml`, 160개에 `demo/index.html`, 291개 스크립트 파일. 폴더 구성은 `SKILL.md`(name·description frontmatter)+선택 `REFERENCES.md`·`assets/`·`scripts/`·`demo/`. 출처: GitHub API·raw tree·README·CLAUDE.md (2026-12-17 조회).
- 설치: 공식 문서화된 자동 설치는 없다. README는 Codex=SKILL.md 로드, Claude Code=복사 또는 직접 열기, Cursor=폴더를 컨텍스트로 지정. Room 07 예시는 `npx skills add MengTo/Skills --skill ...`(npm `skills` 1.11.0, vercel-labs/skills)이지만 실행 결과는 미확인. **우리는 복사 벤더링이 규칙에 맞다**.
- 라이선스 주의: 루트 MIT 외 demo 자산에 three.js MIT 고지 22개, 폰트 고지 2개, 스킬별 LICENSE 11개가 별도. 스킬별 LICENSE 파일이 없는 290개 스킬 폴더(그중 `demo/index.html` 160개)의 내부 제3자(CC0/생성물/이미지) 고지는 전수 감사 미확인.
- 도입 후보(메인 종합):

| 후보 | 내용·근거 | 요구 도구·위험 | 판정 |
|---|---|---|---|
| `agent-skills/workflow/workflow-progress-screenshots` | 시작·핵심·결과를 같은 프레이밍으로 실제 파일 전송, 보내기 전 모든 이미지 열어 확인, 1줄 캡션, headless/뷰포트 라벨 정직하게, compare.py로 나란히 비교. 설명 대신 스크린샷이 증거. | `scripts/capture.mjs`(Node 22+, CDP, Chrome 경로 탐색만—현재 Chrome 없음 → `CHROME`을 Brave로 지정 가능한지 1회 실측 필요, 실패 시 browse/실제 브라우저 캡처), `compare.py` Pillow 필요, 'SendUserFile' 호스트 도구 없음 → 보고서 PNG 경로·첨부로 적응. | **P0 도입 후보(어댑터 필수)** |
| `agent-skills/codex/iterate-until-verified` | 원본 과제 계약 고정 → 모호한 품질어를 관찰 가능한 게이트(acceptance matrix)로 → 구현자/판정자 분리 → 증거 기반 종료. 스크립트·유료 API 0, 파일 3개뿐. | 위임 봉투·reviewer·'검증됨/미검증/실패'와 같은 철학. 로컬 규칙(첫 줄 판정, 커밋 금지)만 references로 덧붙임. | **P0 도입 후보(수정 불필요)** |
| `agent-skills/workflow/workflow-score-to-target` | 10점 루브릭 앵커를 먼저 문서화, 실제 렌더 기준선 채점(필요 시 독립 블라인드 심사자 2명), 최저 항목부터 개선·재캡처·재채점, 7.5를 8로 올리지 않음, 플래토는 미달 보고. 템플릿 critic-prompt·scorecard. | 스크립트·유료 API 0. 심사자를 reviewer 서브에이전트에 매핑. | **P0 도입 후보(방법론)** |
| `agent-skills/procedural-film/light-photorealistic-threejs-sets` / `3d/3d-ultra-realistic-water` / `3d/light-a-threejs-workspace` | 코드 의존 0 또는 로컬 three.min.js 데모(물 데모 r169). 물 Gerstner 스펙트럼·검증 체크리스트, 볼류메트릭 샤프트·시간대 프리셋, 리얼리즘 체크리스트를 **WGSL 이식 참고**로 읽는다. 실행용 런타임 아님. | 데모 버전 r169 고정·런타임 이식 필요, 유료 API 없음. | **P1 참고 도입(택1~2)** |
| `3d/relight-layers-in-blender` / `mac-development/3d-realism-with-dream-loop` | 전자는 bpy·numpy 조명 리그 스크립트(Blender 5.3 호환 미검증), 후자는 Dream Loop 별도 설치·Poly Haven 대용량·선택적 유료 Tripo 전제. 점수표·블라인드 심사·프레임 예산 방법론만 차용. | 우리는 Blender 렌더를 하지 않고 최종 렌더는 hwaro. 외부 설치·다운로드 부담. | **P2 보류(방법론만)** |

- **보류·제외(확인)**: image-to-3d-character(Seedream·Tripo), image-to-rigged-character(Tripo/Meshy), project-depth-mapped-layers(Nano Banana), build-ashwyrm-character(Tripo), media/video-editing 계열(HeyGen Avatar 6·ElevenLabs·Seedance·RunPod 등)은 유료 가입·외부 크레딧·대용량 다운로드 전제라 로컬·무료 원칙과 충돌. `workflow/workflow-ship-change`는 "Pushing and publishing are standing authorizations... don't ask"라고 선언해 `AGREEMENT.md`(커밋·푸시 사용자 직접, 외부 게시 승인)와 정면 충돌 → 미도입. publish-project-to-github·tiktok-post 등 게시 스킬도 제외.
- **도입 절차(외부 스킬 규칙, 실행 안 함)**: ① main HEAD SHA `30252786…`로 고정 ② `vendor/mengto-skills/`에 원본 파일 무수정 복사(또는 선택 스킬만) ③ `LICENSE-MengTo-Skills.txt`(루트 MIT) + `NOTICE.md`(URL·SHA·확인일·목록) + `ADAPTATION.md`(스킬별 로컬 차이: CHROME/Brave 경로·이미지 전달은 보고 경로·reviewer 매핑·금지 명령·실행 전 사람 승인) ④ 자체 스킬과 경로/이름 접두사로 구분, 자동 호출은 description 트리거로 허용 ⑤ demo 자산은 별도 고지가 있는 것만 복사하거나 자산 제외 ⑥ 스킬의 `scripts/`·외부 명령은 사람이 먼저 읽고 승인 후 1회 실행. 표본 7개 후보에서는 sudo·curl|bash·결제 강요를 찾지 못했으나 301개 전수 보안 스캔은 미확인.

## 6. M1 16GB에서 쾌적하게 쓰는 규칙 (추론)

1. **무거운 작업은 한 번에 하나만.** ComfyUI 생성(수 GB 메모리)·Blender 시뮬·브라우저 WebGPU·hwaro 렌더를 동시에 돌리지 않는다. 에이전트 병렬 호출(Code Mode)은 가벼운 텍스트 작업이므로 별개지만, GPU 작업을 호출하는 에이전트는 1개만 둔다.
2. **ComfyUI는 켰다 끈다.** 생성할 때만 서버를 띄우고 `POST /free` 또는 프로세스 종료로 메모리를 돌려준다. 시작은 SDXL 체크포인트 1개, 1024px 이하, 이미지 1~4장 배치. `--reserve-vram 2~4`·`--cache-none`로 OS·다른 앱 몫을 남긴다. GGUF·커스텀 노드는 첫 성공 뒤에 검토한다.
3. **영상·대형 모델은 로컬에서 기대하지 않는다.** 공식 문서가 Apple GPU에서 14B 영상 모델 비권장. 영상은 hwaro 프레임+기존 ffmpeg/오디오 경로로 만든다.
4. **Blender는 자산 빌드만, 렌더는 hwaro.** 최신 5.3.1 업데이트는 승인 후. 5.3.1로 올린 뒤 기존 클레이 GLB 2회 빌드 md5가 같은지 확인한다.
5. **브라우저 WebGPU는 미확인을 전제로.** Brave 158·Safari 27에서 WebGPU가 실제로 켜지는지 1회 확인하고, 안 되면 three.js WebGL2 백엔드를 쓴다. DPR 2 이하·텍스처 512~1024·낮은 폴리부터.
6. **디스크.** 여유 422GiB라 당장 병목은 아니지만 모델·Companion 패키지·데모 자산은 GB 단위로 쌓인다. 사용하지 않는 체크포인트·실험 스킬 데모는 별도 디렉터리로 격리하고 `references/THIRD_PARTY`에 출처를 기록한다.
7. **비용·권한 경계 유지.** 클라우드 ComfyUI·파트너 API, Humanoit Nano Banana/Tripo, MengTo 유료 스킬(Tripo·Seedream·HeyGen 등)은 쓰지 않는다. 새 앱 설치(Chrome 등)·외부 다운로드·유료 크레딧은 1줄 승인 후 실행한다.

## 7. 도입 순서(제안, 이번 세션에서 실행하지 않음)

| 단계 | 할 일 | 합격 기준 | 중단 기준 |
|---|---|---|---|
| 0 (완료 2026-12-17) | 기존 `~/ComfyUI` 서버 → SDXL로 1장 생성(HTTP `/prompt`·`/history`·`/view`), `/system_stats`와 시간·스왑 기록 | **실측: 1024×1024·20스텝 1장 427.64초(약 7분 8초), PNG 1장(1,057,732 B, md5 `aff89b8c2…`), 스왑 6.06→12.59GB → 기능은 통과, 성능은 미흡.** 상세 [스모크 실측](../review/comfyui-sdxl-smoke-2026-12-17.md) | 추가 플래그·재시도 없이 완료. 다음은 승인 후 Draw Things 확장 스파이크 또는 로컬 SDXL 저빈도 한정 |
| 0b (완료 2026-12-17) | Draw Things 확장 스파이크: 로컬 gRPCServerCLI v26.1128.0 + 확장 v1.15.3(0333a152) + 기존 체크포인트를 Draw Things 형식으로 변환, 동일 프롬프트 1024×1024·20스텝 1장 | **실측: 150.28초(약 2분 30초, 기본 MPS 427.64초 대비 2.85×), PNG 1장(1,235,835 B, md5 `18f2f568…`), 실행 중 스왑 증가 없음(8,076.62M 고정) → 통과.** 상세 [확장 스파이크](../review/drawthings-comfyui-spike-2026-12-17.md) | warm·가속 모델·발열 미측정. 서버 종료 완료. **채택(2026-12-17)**: `~/DrawThings/{bin,models,logs}`로 이동 후 재검증 145.16초(벽시계 147,091 ms, PNG md5 `857decfb60ab…`) — [리뷰](../review/drawthings-comfyui-spike-2026-12-17.md). 로컬 무료만, OpenCode 이미지 모델 미사용 |
| 1 | MengTo 3종(progress-screenshots, iterate-until-verified, score-to-target) 벤더링 + NOTICE/LICENSE/ADAPT | 4파일·3스킬 경로 존재, capture/compare 1회 실측 또는 대체 경로 문서화 | capture가 Brave에서 안 되면 browse/실제 캡처 대체로 확정 |
| 2 | three.js 0.187 단일 HTML로 기존 GLB(예: 클레이 GLB) 로컬 프리뷰 + 스크린샷 1장 | 브라우저에서 로드·OrbitControls 동작 + PNG 1장 | 1일 넘게 WebGPU/캡처 초기화에 막히면 WebGLRenderer 폴백·중단 |
| 3 (선택) | TypeGPU Kit 0.1.3 단일 페이지 실험(gltf+조명 또는 파티클) | 페이지 동작·번들 크기·M1 프레임 시간 기록 | 마이너가 API를 깨거나 hwaro 기능과 중복이면 three TSL 단독으로 회귀 |
| 4 (보류) | Humanoit 스파이크: EULA·라이선스 검토, Chrome 설치 승인, 기본 캐릭터 편집·메모리 실측, 샘플 OBJ/GLB를 Blender 경유로 hwaro 로드 | 라이선스 메모 + 메모리/시간 실측 + Blender 경유 GLB가 hwaro 제약 통과 | 라이선스 불명확·GLB 제약 충돌이면 편입 안 함 |

## 8. 미확인 목록

- Humanoit: M1 16GB 실제 성능·RAM 사용량(공식 요구 없음), Rigged/Animation GLB의 실제 `extensionsUsed`·임베드 PNG 총 바이트(128MiB 예산 비교), Joints only GLB에 sparse가 실제로 없는지(코드상 추론), Companion 첫 설치 총 용량·SAFE-Hair M1 시간. 공개 배포 전 라이선스 검토 결과.
- ComfyUI: 실측(2026-12-17) 기본 MPS 1024×1024·20스텝 1장 427.64초(완료 직후 스왑 12.59GB), Draw Things 확장 150.28초(샘플 중 스왑 8,076.62M 고정). warm 재실행·양자화 모델·SDXL Turbo/Lightning·다른 샘플러·발열은 미측정. macOS 27.0.1 Desktop v1.3.0 호환성, Brave/Safari UI 호환, Z-Image-Turbo int8+fp8(약 11.6GB) 적재·속도, 마스킹·배경제거 모델 라이선스. Cloud/파트너 API의 지역 가용성(쓰지 않기로 함).
- three.js/TypeGPU/Kit: Brave 158의 Chromium 버전 매핑·WebGPU 기본 활성 여부, Playwright 헤드리스 WebGPU 캡처 안정성·플래그, Kit 일부 모듈 0.x API 변동, TypeGPU main 미배포 변경의 릴리스 시점, three r188 출시일, GLTFLoader+WebGPURenderer 조합의 알려진 제한.
- Blender: 5.3 정확한 macOS 최소 요구사항·EEVEE 최소 GPU 요구(공식 페이지 403), M1 16GB EEVEE/Cycles 공식 벤치마크(Blender Open Data 404), 5.3.1에서 샌드박스 크래시 수정 테스트 코멘트 유무.
- MengTo Skills: 301개 전체 SKILL.md 보안 스캔(표본 7개만 확인), Brave를 `CHROME`으로 지정한 capture.mjs 동작, Python 3.9.6에 Pillow 설치 여부, `npx skills add` 실행 결과, 스킬별 LICENSE 없는 290개 스킬 폴더(데모 160개)의 내부 제3자 고지.
- AI 모드 조사: ComfyUI 조사원은 1차 질의 게이트 탈락 후 기준일 주입 재질의 1회(총 2회)라 '신선도 확정 불가'로 표기했고, 채택한 수치는 모두 1차 문서·레지스트리 대조분이다. TypeGPU/Kit 조사원은 1차 질의 게이트 통과(기준일 2026-12-08·출처 7건) 후 수치를 1차 원문으로 대조했으며 AI 답변의 '@typegpu/kit 0.1.0' 주장은 npm(0.1.3)과 모순되어 기각했다.
