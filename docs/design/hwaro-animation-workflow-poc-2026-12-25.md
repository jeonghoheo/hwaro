# 화로 애니메이션 워크플로 PoC 계획 — 확정 (2026-12-25)

- **상태: PoC 계획 확정(2026-12-25), 실행 아님.** 이 문서는 계획·결정 기록이며 PoC 착수, 코드 작성, 씬 제작, 렌더, 이미지 생성, 기존 파일 수정은 하지 않았다.
- **repo**: `/Users/heojeongho/Desktop/My/hwaro`
- **문서 성격**: ① ChatGPT 협의 2건(1차·후속) + ② reviewer 검수 결론(대화 기록, 파일 없음) + ③ 화로 정본 대조 파일(로컬 상태·실측)을 구분해 종합했다. 각 절의 “출처” 표기를 따른다. ChatGPT 수치·기준은 **실측 전 제안/목표**이며, 로컬 실측과 혼동하지 않는다.
- **필수 상태 문구**: **PoC 계획 확정(2026-12-25), 실행 아님**.

## 1. 상태·목적

### 1.1 상태

- **PoC 계획 확정(2026-12-25), 실행 아님** — 다음 단계(P0) 착수는 별도 사용자 지시/승인 후.
- 현재 로컬 위치(화로 정본 대조, 2026-12-25):
  - S0 마스터 계측·가정 승인 → S1 `rena_master_v1.glb` 제작(계약 25/25, measure 21/21, md5 `2d71d0329533e4b3bc38d375ee0c0841`) → S2 G1 프리뷰 r1 생성.
  - G1은 정량 게이트 21/21을 통과했으나 시각 체크리스트에서 락 흐름·홍채 표현·눈썹 형태·주근깨(미구현 확정)·목/크루넥·이음새 등이 미달/부분 미달로 기록됐고, **사용자 시각 승인 대기(G1)·보류** 상태다. 따라서 **P0(마스터↔GLB 외형 일치)는 아직 통과하지 못했다.**
  - P0가 통과되기 전에는 P1 이후(기존 화로 72프레임 기준선, Blood 제어, three.js 비교)를 진행하지 않는다(reviewer 교정 순서).

### 1.2 목적

화로(Hwaro)로 **어떤 애니메이션이든 제작 가능한 기반**을 만들기 위한 최소 검증(PoC)을 정의한다. 제약은 다음과 같다.

- **기기**: MacBook Air M1 16GB에서 쾌적하게 동작.
- **형태**: 헤드리스(브라우저/CDP 필수 경로 없음) 자동화.
- **구현 언어**: 신규 자체 코드는 **Blood만**.
- **비용**: **추가 지출 없음**(로컬·기존 도구만; 유료 API·클라우드·구독 의존 금지).
- **최종 결과물 정의**: **카메라가 돌고 캐릭터가 움직이는 애니메이션**. 즉 정지 이미지 슬라이드가 아니라 카메라 이동과 캐릭터 모션이 있는 영상(프레임 시퀀스 → MP4)이며, 시간적 일관성·결정론(해시)·헤드리스 재현 파이프라인을 포함한다.
- 이번 PoC는 그 최소 실증으로 **1280×720, 24fps, 3초, 72프레임(F000~F071), 승인된 GLB 1개, 동일 Psychoscript 씬**을 사용한다.

## 2. 역할 분담

| 주체 | 담당 | 담당하지 않음 / 경계 |
| --- | --- | --- |
| **화로 3D** (기존 Rust/wgpu 데몬 + Psychoscript + tear) | 카메라 이동·줌·궤도, 캐릭터 모션(기존 지원이 확인된 범위: Transform·리깅·Morph 등), 시간적 일관성, 결정론적 프레임 렌더, 타임라인/연출(기존 기능) | 얼굴·의상의 신규 조형 자체를 해결하지 않음. **Kling급 픽셀 품질은 화로 단독으로 미입증**. 신규 렌더러·신규 wgpu 바인딩 구현은 이번 PoC 제외 |
| **ComfyUI 로컬** (SDXL Base 1.0, Draw Things 확장) | **재사용 정지 자산 제작**: 배경·키아트·표면/재질 참고·텍스처 후보. **매 프레임 렌더러 아님** — 영상 프레임 생성 0장 | 프레임별 이미지 생성 금지(시간적 불일치). 렌더 중 종료. 로컬 실측: txt2img 145~245초/장, img2img 42~84초/장(단일 시드·소수 시험). 로컬 tx2img 단독은 마스터 수준 미달, 포즈 변형 0/3, img2img strength 0.30 이상에서 주근깨·스터드·홍채 소실 → **≤0.15 약한 보정만** (local-workflow 문서) |
| **Blender** | **헤드리스 에셋 제작 전용**(모델링·리깅·GLB 내보내기 등, `-b --factory-startup`), 렌더 전 종료 | 영상 프레임 렌더러 아님. 렌더 중 실행 금지. **약 4.2초는 자산 1회 제작 비용**(사용자 브리프 값; 협의 원문 2건에서는 확인되지 않음 — §7)이며 프레임 비용이 아니다. 기존 Python Builder는 레거시로 유지 |
| **Blood** | 신규 자체 코드의 전부: Minimal Scene IR 생성, 입력·에셋 해시 검증, 기존 화로/tear 인터페이스 호출, 결과 확인, 프레임 해시 비교, 성능 기록, 컨택트시트/QA 제어. GPU 직접 접근 불필요. **Blood MCP 사용 가능**(정본 §8: MCP 제어면 어댑터·동등성 기록) | tear 상태 머신·Snapshot Engine·Cancellation Engine·Psychoscript 런타임·GPU 바인딩 재구현 금지. 기존 계약에 없는 엔드포인트/상태 전이/스냅샷 형식을 임의 정의하지 않음 |
| **FFmpeg** | 기존 영상 출력(프레임 → MP4)과 필요한 합성/Pan·Zoom(대체 경로) | 신규 영상 인코더 구현 없음 |
| **Kling급 품질** | 목표 참조 | **화로 단독 미입증**. Reviewer: 기준 이미지 + 로컬 배경/키아트 + 화로 애니메이션 혼합이 우선. 후속 협의도 혼합 방식의 Kling급 품질은 미입증으로 명시 |

- 운영 원칙: ComfyUI·Blender·Chromium 렌더러를 동시에 무겁게 실행하지 않는다(ComfyUI 생성 → 종료 → 에셋 준비 → 화로 렌더 → FFmpeg/QA 순).
- **P0(마스터↔GLB 외형 일치)가 먼저다.** 렌더러 교체(three.js 포함)로는 GLB 형상 불일치가 해결되지 않는다(1차 협의).

## 3. 대체안 A~D (로컬 영상 생성이 한도를 넘을 때의 대체 순서)

전제: 로컬 영상 생성 모델은 **기본 비활성화**(선택적 실험 전용)이며, 메모리·시간 한도를 넘거나 모델이 없을 때 아래 경로로 대체한다. 모든 경로는 Kling/외부 영상 API 없이 구현 가능하다.

| 대안 | 제작 방식 | 맥북 부담 | 캐릭터 움직임 | 카메라 자유도 | 유지되는 품질 | 잃는 품질 | 최소 워크플로 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **A. 2D** | 정지 이미지 + Pan/Zoom | 매우 낮음 | 없음 | 낮음 | 얼굴·주근깨·머리카락·원본 질감 (매우 높음) | 실제 깊이, 표정 변화, 입체적 회전 | 기준 이미지 → Blood Timeline → FFmpeg zoompan/overlay → MP4+QA |
| **B. 2.5D** | 이미지 레이어 + 부분 애니메이션(Parallax) | 낮음 | 제한적 | 낮음~중간 | 이미지 품질, 제한적 깊이감, 캐릭터 외형 | 정확한 측면, 가려진 부분, 자유로운 카메라 회전. 배경 제거 시 빈 영역 위험 | 배경/투명 캐릭터/전경 레이어(+눈꺼풀 레이어) → 레이어별 Transform → FFmpeg/화로 합성 |
| **C. Hybrid** | **3D 캐릭터 + 정지 이미지 배경** | 낮음~중간 | 가능 | 중간 | 고정 캐릭터, 실제 표정·동작, 고품질 배경 | 배경과의 정교한 상호작용, 큰 카메라 이동. 2.5D 배경은 큰 회전·뒤쪽 촬영에 부적합 | 기준 이미지 → ComfyUI 배경 → 고정 GLB → Psychoscript Animation → 화로 캐릭터 렌더 → 합성(Beauty/Alpha 우선, Shadow/Depth는 가능 시) → FFmpeg MP4 → MD5/Contact Sheet |
| **D. Full 3D** | 캐릭터·환경·소품 모두 3D | 중간~높음 | 가능 | 높음 | 공간 일관성, 카메라 자유도, 실제 움직임 | AI 이미지 수준 디테일·복잡한 시각 표현은 잃을 수 있음. 고품질 에셋 제작 시간이 주비용 | 기존 GLB+리깅, 저폴리곤 환경·소품, Psychoscript 카메라/행동, 기존 Rust 화로 또는 검증된 three.js 백엔드, FFmpeg MP4 |

- **기본안: C(Hybrid)**. A·B는 경량 대체 경로, D는 고급 연출 경로(후속 협의 원문 §1).
- **자동 대체 순서(자원 한도 초과 시)**: Level 0 전체 영상 생성 AI(선택적 실험만) → **Level 1 전체 3D/3D 혼합** → **Level 2 2.5D** → **Level 3 정지 이미지 + Pan/Zoom**.
- 대체 정책: **Strict**(필수 모션을 구현하지 못하면 작업 실패) / **Flexible**(사전 승인된 대체 연출 허용). 필수 모션이 있는 장면을 임의로 정지 이미지로 바꾸지 않는다.
- 결정론 모드에서는 선택된 대체 경로도 Manifest에 기록·고정한다(다음 실행에서 메모리 상태에 따라 경로가 바뀌면 MD5가 달라질 수 있음).
- 컷별 조합 예: 정면 클로즈업=A(zoom), 작은 좌우 이동=B(parallax), 실제 고개 돌리기=C(3D 캐릭터+정지 배경), 카메라+캐릭터 동시 이동=C(3D 캐릭터+2.5D 배경), 360° 회전=D, 걷기·손 흔들기=C/D(리깅), 복잡한 물리=D 또는 컷 재설계.
- 초기 자원 제한 제안(후속 협의): 로컬 영상 생성 기본 비활성, ComfyUI Batch 1, txt2img 타임아웃 300초, img2img 120초, 컷당 신규 이미지 최대 4장, 기본 1280×720·24fps·3~5초, 렌더 워커 1, 프레임 버퍼 2, 캐시된 3초 컷 60초 이내 목표.

## 4. 아키텍처 제약 (확정)

1. **기존 Rust 화로 데몬 유지(변경 없음)** — 렌더 엔진 교체 프로젝트가 아니다.
2. **Psychoscript 기존 문법·실행 의미 유지** — 씬 의미의 원본(Source of Truth). Blood에서 카메라·애니메이션을 다시 계산하지 않는다.
3. **tear 8계약 유지** — 신규 도입이 아니다. Reviewer가 인용한 기존 `@anomaly/tear 0.3.0` 8계약을 그대로 유지하고, Blood 제어 경로의 취소·재시작·스냅샷 동등성 확인에만 사용한다. 신규 계약 추가·tear 재구현 없음. 실제 계약 원문/인터페이스를 관찰할 수 없으면 **BLOCKED**(모의 구현으로 합격 처리 금지).
4. **신규 자체 코드는 Blood만** — PoC 공통 조건에서 신규 Rust/Python/JS는 작성하지 않는다. 기존 Python Builder는 레거시 유지, Blender는 선택적 오프라인 에셋 도구, ComfyUI는 정지 이미지·에셋 제작 전용.
5. **제외·보류 축(필수 경로에서 제외)**:
   - **wgpu 바인딩 116종 전체 구현: 보류** (정본 §10.3: wgpu 31.0.1/psychoscript 0.10 호출 경로 미확보, wgpu 심볼 116종 누락·Metal C ABI 8×8 readback까지만 확인).
   - **Psychoscript 런타임의 Blood 내 재구현: 미확인·보류** — Blood는 기존 화로 인터페이스를 호출한다.
   - **CDP/WebSocket·브라우저 필수 경로: 제외** (정본 §10.3: Blood v0.0.22 std에 WebSocket/HTTP 클라이언트 없음, CDP 스파이크는 API 확인 단계에서 중단).
6. **three.js는 선택적 비교 실험(P3)으로만** — 렌더러 교체 확정이 아니며 필수 완료 조건이 아니다. 기존 three.js 실행 환경이 있거나 Blood가 규칙 위반 없이 제어할 수 있을 때만 비교한다. 새 JS 어댑터나 CDP 구현이 필요하면 이번 PoC에서 제외. 백엔드 간 MD5는 비교 기준이 아니며 Reviewer 시각 비교로 판단한다. three.js가 실패해도 P0~P2가 통과하면 핵심 PoC는 성공이다.
7. **렌더러 교체로 GLB 형상 불일치는 해결되지 않는다** — three.js로 전환해도 인형의 얼굴·눈·머리카락·표정·클레이 질감이 자동 개선되지 않는다(1차 협의). P0 실패를 three.js 전환으로 해결하지 않는다.
8. **실제 인터페이스 미확인 원칙**: 현재 데몬 인터페이스·tear 8계약 원문은 2차 협의 시점에 확인되지 않았다. 신규 엔드포인트·상태 전이·취소 방식·스냅샷 형식을 임의 정의하지 않고 기존 계약에 맞춘다. Blood가 필요한 프로세스 제어·IPC·파일 입출력·해시를 지원하지 않으면 기존 Rust 수정이나 신규 Python/JS 작성으로 우회하지 않는다(합격 불인정).
9. **결정론·해시**: 기존 MD5 계약 유지·Blood 경로 동등성 검증. 동일 입력·동일 환경·고정 경로. Scene IR 해시에 실행 시간·작업 ID·임시 경로·성능값을 포함하지 않는다. 렌더 중 Blender/ComfyUI 재호출 금지.
10. **추가 유료 서비스 없음** — 유료 API·클라우드·구독은 필수 의존성 금지. 로컬 도구만 사용.

## 5. 최소 Scene IR v0.1 (Blood 내부 표현)

- 정의: 기존 Psychoscript 씬을 Blood에서 **식별하고 동일 조건으로 실행·검증하기 위한 최소 중간 표현**. 범용 3D 씬 언어가 아니며 기존 Rust 화로에 새 입력 계약을 강제하지 않는다. Blood 내부에서만 사용하고 실제 화로에는 기존 계약이 요구하는 입력을 그대로 전달한다.
- 출처 구간: 후속 협의 원문 `docs/research/chatgpt-hwaro-animation-method-followup-2026-12-25.md` **5156–5737행** (포함 필드 5162–5471, 예시 5471–5506, 제외 필드 5506–5705, 책임 분리 5705–5737).

### 5.1 포함할 필드 (원문 그대로)

| 분류 | 필드 | 자료형 | 용도 |
| --- | --- | --- | --- |
| Schema | `schema_version` | Integer | IR 버전 |
| Scene | `scene_id` | String | 씬 식별자 |
| Scene | `source_ref` | String | 기존 Psychoscript 파일 참조 |
| Scene | `source_sha256` | String | 원본 씬 무결성 |
| Asset | `asset_id` | String | 고정 GLB 식별자 |
| Asset | `asset_ref` | String | 로컬 GLB 경로 |
| Asset | `asset_sha256` | String | 에셋 무결성 |
| Timeline | `fps_num` | Integer | FPS 분자 |
| Timeline | `fps_den` | Integer | FPS 분모 |
| Timeline | `start_frame` | Integer | 시작 프레임 |
| Timeline | `frame_count` | Integer | 전체 프레임 수 |
| Camera | `camera_ref` | String | 기존 씬의 카메라 참조 |
| Animation | `animation_ref` | String | 기존 씬의 애니메이션 참조 |
| Render | `width` | Integer | 렌더 너비 |
| Render | `height` | Integer | 렌더 높이 |
| Render | `profile_ref` | String | 기존 렌더 설정 참조 |
| Determinism | `seed` | Integer / Null | 기존 지원 시에만 사용 |

- `camera_ref`, `animation_ref`, `profile_ref`는 기존 인터페이스에서 독립 참조가 가능할 때만 포함하고, 아니면 Psychoscript 원본 설정을 그대로 사용한다. `seed`도 기존 화로가 지원할 때만 사용한다.
- 원문 예시 JSON(제안 스키마이며 현재 화로 입력 형식이 아님): `schema_version: 1`, `scene_id`, `source.{ref,sha256}`, `assets[{id,ref,sha256}]`, `timeline{fps_num,fps_den,start_frame,frame_count}`, `render{width,height}`, `determinism{seed:null}`.

### 5.2 이번 PoC에서 제외할 필드 (원문 그대로)

| 제외 대상 | 제외 이유 |
| --- | --- |
| Vertex / Index Buffer | 기존 GLB와 Rust 렌더러 책임 |
| GPU Device / Adapter 설정 | 기존 화로 책임 |
| WGSL Shader | 기존 렌더러 책임 |
| Material Graph | 기존 재질 체계 사용 |
| Bone Hierarchy | GLB 자산 내부 정보 |
| Morph Target 정의 | GLB 및 기존 런타임 책임 |
| Camera Keyframe 재정의 | Psychoscript와 중복 방지 |
| Animation Curve 재정의 | 기존 애니메이션 의미 보존 |
| Physics / IK | 이번 PoC 범위 초과 |
| Particle System | 이번 PoC 범위 초과 |
| Post-processing Graph | 기존 렌더 결과 유지 |
| CDP Session | CDP 미사용 |
| Browser Configuration | 필수 경로에서 제외 |
| ComfyUI Prompt | 에셋 제작 단계로 분리 |
| Fallback Strategy | 동일 씬 결정론 보존 |
| Cancellation State | 기존 tear 계약 책임 |
| Snapshot State | 기존 tear 계약 책임 |
| Retry Policy | 기존 tear 동작 유지 |
| Job ID / Timestamp | 씬 의미와 실행 메타데이터 분리 |
| Output Directory | 실행 요청에 별도 보관 |
| Performance Metrics | 실행 결과 보고서로 분리 |

특히 취소·재시작·스냅샷은 Scene IR에 넣지 않는다(이미 tear가 관리하는 상태를 Blood가 중복 소유하지 않는다).

### 5.3 데이터 책임 분리

| 계층 | 책임 |
| --- | --- |
| Psychoscript | 씬 의미의 원본(캐릭터·카메라·조명·애니메이션) |
| Minimal Scene IR | 재현 가능한 씬 식별 정보(원본 참조, 에셋 해시, 시간 범위, 해상도) |
| Execution Manifest | Blood 실행 정보(실행 ID, 출력 경로, 환경, 백엔드 버전) |
| tear | 기존 실행 제어 계약(기존 8계약·상태 전이·스냅샷 의미 유지) |
| Result Manifest | 실행 증거·검증 결과(프레임 해시, 성능, GPU, 메모리, QA) |

## 6. PoC 단계와 합격 기준

Reviewer 교정 순서: **P0 마스터↔GLB 외형 일치 → P1 기존 화로 동일 씬 720p 72프레임 → P2 Blood 제어 + tear 최소 검증 → P3(선택) three.js 동일 씬 비교.** P0–P2가 모두 통과해야 P3를 진행한다.

### 6.1 공통 실험 조건 (후속 협의 §4, 5737–5913행)

| 항목 | 고정 조건 |
| --- | --- |
| 하드웨어 | MacBook Air M1 16GB |
| 해상도·FPS·길이 | 1280×720 · 24fps · 3초 · F000~F071 (72프레임) |
| 캐릭터·씬 | 승인된 GLB 1개 · 동일 Psychoscript 원본 · 기존 카메라 애니메이션 · 기존 조명/재질 고정 |
| 백엔드·동시성 | 기존 Rust/wgpu · 동시 렌더 작업 1개 |
| 반복 | 독립 실행 3회 · 연속 반복 10회 |
| 격리 | 렌더 중 ComfyUI·Blender 종료 · CDP 미사용 · 신규 Rust/Python/JS 작성 없음 |
| 애니메이션 기능 | 눈 깜빡임·스켈레톤 등은 기존 화로 지원이 확인된 경우에만 추가 |

### 6.2 단계 총괄표 (측정 항목·중단 조건 포함)

| 단계 | 내용 | 합격 기준(요약) | 측정 항목 | 중단 조건 |
| --- | --- | --- | --- | --- |
| **P0** (필수) | 마스터 ↔ GLB 외형 일치 승인 | Reviewer 4/5 이상, 관찰 가능한 필수 특징 전부 일치, 눈·눈썹 형태/개수 오류 0, 머리카락 색·가르마·형태 승인, 주근깨 주요 분포·위치 유지, 진주 스터드 유지, Matte Clay 4/5 이상, 측면/45° 붕괴·메시 오류 0, 에셋 SHA-256 기록 | **프레임 해시 아님(에셋 단계)**: 마스터/GLB 해시, 검수 렌더의 GPU 실사용 확인, 콜드·웜 렌더 시간 기록만, 메모리·스왑·발열 기록 및 안전 한도 | 서로 다른 캐릭터 인식, 핵심 얼굴 특징 미재현, 메시/텍스처 오류, Reviewer 미승인. **three.js 전환으로 해결 시도 금지** |
| **P1** (필수) | 기존 Rust 화로 Golden Baseline (720p 72프레임) | 72/72 프레임, 독립 3회 프레임 해시 72/72 일치, Apple M1 GPU 실사용(소프트웨어 렌더 불허), Cold 5s 이하(최대 15s), 웜 p95 150ms 이하(최대 300ms), 평균 Render FPS 10 이상(최소 5), 72프레임 7.2s 이하(최대 14.4s), 총 제작 30s 이하(최대 60s), 메모리 12GiB 이하(최대 14GiB), 스왑 증가 0(최대 512MiB), Memory Pressure Green, Thermal Nominal(Fair까지), Device Lost/OOM/Crash/MP4 오류 0 | **프레임 해시, GPU 실사용, 콜드 시작, 웜 p95, 총시간, 메모리·스왑·발열** + 프레임 수·Render FPS·디코딩 | 해시 불일치, 프레임 누락, GPU 실사용 미확인/소프트웨어 렌더, 최대 허용선 초과, OOM/Device Lost, 지속 메모리 압력, 발열 Serious/Critical. P1 실패 시 P2 진행 금지 |
| **P2** (필수) | Blood 제어 경로 + 기존 tear 8계약 최소 검증 | Golden과 프레임 MD5 100% 일치(동일 환경), 기존 8계약 변경·회귀 0, GPU 동일 백엔드, Cold 15s 이하, 웜 p95 300ms 이하, 총 60s 이하, Blood 추가 실행 비용 중앙값 10% 또는 1초 중 큰 값 이내, 시스템 메모리 14GiB 이하, Blood 추가 메모리 256MiB 이하 목표, 스왑 512MiB 이하, 발열 Nominal/Fair, 신규 코드 Blood 100%. tear: 취소·재시작·스냅샷 동등(각 3회), **실패 재현 가능·상태 누락 0·동일 환경 프레임 해시 일치** | **프레임 해시, GPU 실사용, 콜드 시작, 웜 p95, 총시간, 메모리·스왑·발열** + Blood 오버헤드·Cancel Latency·재시작/Snapshot 시간·상태 누락 수 | Golden 해시 불일치 즉시 중단, 기존 8계약 변경/회귀, 신규 비-Blood 코드 필요, 필요한 인터페이스 미확인 → BLOCKED, 상태 전이·복구 불일치, 누락/중복 프레임, OOM/Device Lost/발열 Serious |
| **P3** (선택) | three.js 동일 씬 비교 | P0·P1·P2 통과 후에만. 동일 GLB·의미상 동일 카메라·가능한 동일 조명/재질·720p·72프레임·M1 실사용 GPU, 자체 반복 해시 100%, Cold 15s 이하, 웜 p95 300ms 이하, 총 60s 이하, 메모리 14GiB 이하, 스왑 512MiB 이하, 발열 Nominal/Fair, 시각 품질 Reviewer 비교(백엔드 간 MD5는 비교 기준 아님) | 프레임 해시(자체 반복), GPU 실사용, 콜드 시작, 웜 p95, 총시간, 메모리·스왑·발열 + 시각 비교(Reviewer) | 실패 시 선택 경로만 폐기(핵심 PoC 성공에는 영향 없음). 새 JS 어댑터/CDP 필요 시 제외 |

### 6.3 P0 세부 기준 (마스터↔GLB 외형)

| 검증 항목 | 합격 기준 | 실패 시 |
| --- | --- | --- |
| 얼굴 외형 | Reviewer 4/5 이상 | 에셋 수정 |
| 캐릭터 특징 | 관찰 가능한 필수 특징 전부 일치 | 에셋 수정 |
| 눈·눈썹 | 형태 및 개수 오류 0건 | 중단 |
| 머리카락 | 색상·가르마·형태 승인 | 에셋 수정 |
| 주근깨 | 주요 분포와 위치 유지 | 텍스처 수정 |
| 귀걸이 | 진주 스터드 형태 유지 | 에셋 수정 |
| 재질 | Matte Clay 평가 4/5 이상 | 재질 수정 |
| 측면 및 45도 | 형태 붕괴·메시 오류 0건 | 에셋 수정 |
| 에셋 무결성 | SHA-256 기록 | 중단 |
| GPU 실사용 | 검수 렌더에서 확인 | 진단 |
| 콜드·웜 렌더 시간 | 기록만 (P1에서 정식 판정) | — |
| 메모리·스왑·발열 | 기록·안전 한도 준수 | 자원 초과 시 중단 |

- 단일 정면 마스터만 있으면 측면·후면 정확 일치는 증명 불가 — 해당 각도는 별도 Reviewer 디자인 승인 필요.
- **현재 상태 메모(로컬)**: 2026-12-25 G1(`front_1080p.png`, `front_master_1280x1600.png`, `compare.png`)은 정량 21/21에도 시각 결함(락 흐름·홍채·눈썹·주근깨 미구현·목/크루넥·이음새 등)으로 **P0 미통과·사용자 시각 승인 대기**다. 다음 실행은 P0 보완·재승인부터다.

### 6.4 P1 세부 기준 (기존 Rust 화로 Golden Baseline)

| 측정 항목 | 목표 | 최대 허용선 |
| --- | --- | --- |
| 프레임 수 | 72장 | 정확히 72장 |
| 프레임 해시 일치 | 72/72 | 100% 필수 |
| 독립 실행 | 3회 | 3회 모두 성공 |
| GPU 실사용 | Apple M1 GPU | 소프트웨어 렌더 불허 |
| 콜드 시작 | 5초 이하 | 15초 이하 |
| 웜 프레임 p95 | 150ms 이하 | 300ms 이하 |
| 평균 Render FPS | 10 이상 | 5 이상 |
| 72프레임 처리 | 7.2초 이하 | 14.4초 이하 |
| 전체 제작 시간 | 30초 이하 | 60초 이하 |
| 시스템 Memory Used | 12GiB 이하 | 14GiB 이하 |
| Swap 증가량 | 0MiB | 512MiB 이하 |
| Memory Pressure | Green | 지속적 Yellow 불허 |
| Thermal State | Nominal | Fair까지 허용 |
| GPU Device Lost | 0건 | 0건 |
| OOM / Crash | 0건 | 0건 |
| MP4 디코딩 | 정상 | 오류 0건 |

- Golden Baseline 저장물: `golden/clay_doll_poc_001/{master.sha256, asset.sha256, scene.sha256, environment.json, run_a..c, frames.md5, contact_sheet.png, performance.json, acceptance.json}`. MP4 MD5는 기존 계약이 요구하면 유지, 아니면 프레임 해시·디코딩 우선 + 추가 증거.
- P1 중단: 프레임 해시 불일치(결정론 조사), 프레임 누락, GPU 실사용 미확인(진단), 소프트웨어 렌더러(운영 불합격), 최대 허용선 초과(성능 분석), OOM/Device Lost(즉시 중단), 지속 메모리 압력(종료·분석), 발열 Serious/Critical(중단·원인 확인).

### 6.5 P2 세부 기준 (Blood 제어 + tear 최소 검증)

**P2-A. Blood 구현 범위(신규 Blood 코드만)**

- 구현: Minimal Scene IR 생성, 입력·에셋 해시 검증, 기존 화로 인터페이스 호출, 기존 tear 제어 인터페이스 호출, 작업 실행·결과 확인, 프레임 해시 비교, 성능 측정·기록, 컨택트시트 생성 제어, 기존 계약 테스트 호출.
- 구현하지 않음: tear 내부 상태 머신, Snapshot Engine, Cancellation Engine, Psychoscript Runtime 재작성, GPU Binding.
- Blood 성능·동등성: 동일 Scene 입력, GLB SHA-256 동일, 72/72 프레임, 프레임 MD5 Golden과 100%, 기존 8계약 변경·회귀 없음, GPU 동일 백엔드, Cold ≤15s, 웜 p95 ≤300ms, 총 ≤60s, Blood 추가 비용 ≤ 중앙값 10% 또는 1초 중 큰 값, 시스템 메모리 ≤14GiB, Blood 추가 메모리 ≤256MiB 목표, Swap ≤512MiB, 발열 Nominal/Fair, 신규 코드 Blood 100%. 실패 시 각각 IR 변환 검사·에셋 참조 검사·즉시 중단·제어 오버헤드 분석 등.

**P2-B. tear 기존 8계약 최소 동등성 (신규 도입 아님 · 기존 `@anomaly/tear 0.3.0` 8계약 유지)**

| 실험 | 기존 경로 | Blood 경로 | 합격 기준(각 3회 반복) |
| --- | --- | --- | --- |
| **T1. 취소** | 기존 취소 호출 | 동일 계약 호출 | 취소 결과·상태 전이 동등. (가능 시 약 24프레임 시점 요청) 취소 확인 후 금지된 추가 작업 없음, 완료 프레임 해시 손상 없음, 부분 결과물 처리 동일, 자원 정리·재실행 조건 충족. 프레임 경계 즉시 취소를 가정하지 않고 기존 계약 의미 유지 |
| **T2. 재시작** | 기존 재시작 호출 | 동일 계약 호출 | 재시작 의미·시작 지점·기존 출력물 처리 동일. 허용되지 않은 중복 0건, 누락 0장, 정상 완료 시 최종 72장, 최종 해시 Golden과 72/72 일치, 재시작 오류 0건. Restart와 Snapshot Resume을 임의로 동일 취급하지 않음 |
| **T3. 스냅샷** | 기존 Snapshot 사용 | 동일 계약 호출 | 기존 형식·의미 있는 상태 값·상태 전이 위치·에셋/씬 참조·복구 의미 동일, (지원 시) 복구 후 프레임 Golden과 동일, 스냅샷 손상 0건. 실행 ID·타임스탬프 등 비결정론 메타데이터는 기존 계약이 허용할 때만 비교 제외, 바이트 동일 요구 시 그대로 비교 |

- **tear 공통 합격(사용자·reviewer 요구)**: **실패 재현 가능**(실패가 나면 동일 조건에서 재현 가능한 형태로 기록), **상태 누락 0**, **동일 환경 프레임 해시 일치**. 기존 8계약 유지·기존 회귀 테스트(가능하면 전체) 실행, 신규 계약·신규 tear 구현 없음. 취소 이벤트·스냅샷을 기존 인터페이스에서 관찰할 수 없으면 모의 구현으로 합격 처리하지 않고 **BLOCKED**로 남긴다.

### 6.6 P3 세부 기준 (선택적 three.js 비교)

- P0·P1·P2 모두 통과 전에는 진행 금지. 신규 코드 Blood 전용 원칙 동일.
- 기존 three.js 환경이 있거나 Blood가 규칙 위반 없이 제어 가능한 경우에만. 새 JS 어댑터·CDP 구현이 필요하면 이번 PoC에서 제외.
- 비교 조건: 동일 GLB, 의미상 동일 카메라, 가능한 동일 조명/재질, 720p, 72프레임, M1 실사용 GPU, 자체 반복 해시 100%, Cold ≤15s, 웜 p95 ≤300ms, 총 ≤60s, 시스템 메모리 ≤14GiB, Swap ≤512MiB, 발열 Nominal/Fair. Native ↔ three.js MD5 동일은 요구하지 않으며 시각 품질은 Reviewer 비교.
- three.js가 느려도 그래픽 기능/시각 품질의 명확한 개선이 있으면 향후 확장 후보로 남길 수 있다. three.js 실패는 핵심 PoC 실패 아님.

### 6.7 공통 측정 정의·방법

| 지표 | 정의 |
| --- | --- |
| Cold Start | 새 프로세스 실행 ~ 렌더 준비 완료 (OS 파일 캐시 강제 제거 안 함) |
| First Frame Time | 작업 요청 ~ 첫 유효 프레임 저장 |
| Warm Frame Time | 초기화 이후 프레임 처리·저장 완료 |
| Warm p95 | 웜 프레임 처리 시간의 95백분위수 — 72프레임 정렬 시 nearest-rank 69번째 값 |
| Frame Pipeline Time | 72프레임 전체 처리 시간 |
| Encoding Time / QA Time | FFmpeg 인코딩 시작~종료 / 해시·컨택트시트·디코딩 검증 |
| Total Time | 작업 시작 ~ 최종 결과·보고서 완료 |
| Cancel Latency | 취소 요청 ~ 계약상 취소 완료 |

- **GPU 실사용**: 어댑터 이름·백엔드(기존 로그/진단) + macOS GPU 모니터링에서 렌더 구간의 실제 GPU 활동을 함께 확인. 어댑터 이름만으로 입증하지 않으며, 정확히 귀속할 수 없으면 **미확인**으로 남긴다(이를 위해 신규 Rust 추가 금지).
- **메모리·스왑·발열**: 시스템 메모리 사용량·프로세스별 메모리·Peak Memory·Memory Pressure·Swap Used·CPU·GPU·Thermal State·10회 반복 성능 저하율을 시작/실행 중/종료 시점에 기록. RAM만으로 판단하지 않는다. PASS/FAIL 예: Memory Pressure 대부분 Green(지속 빨강 FAIL), Swap 증가 작업당 512MiB 이하 목표, ComfyUI·화로 동시 GPU 작업 없음, OOM 0, GPU Device Lost 0, 10회 반복 워밍업 후 메모리 증가 10% 이하, 20분 반복 성능 저하 20% 이하 목표(30% 초과 FAIL).
- **프레임 해시·결정론 계약**: Native Run A↔B↔C 72/72 동일, Native Golden↔Blood Run A 72/72 동일, Blood Run A↔B↔C 72/72 동일, 정상↔취소 후 재시작 완료 72/72, 정상↔Snapshot 복구(기존 계약 지원 시) 동일, Native↔three.js는 MD5 동일 요구 안 함. 기존 MD5 계약의 실제 해시 대상(PNG 파일·Raw Pixel·MP4)을 먼저 확인하고 새 해시 방식으로 대체하지 않는다. 고정 대상: Master 이미지·GLB/텍스처·Psychoscript 원본·Minimal Scene IR(정규화)·Rust 실행 바이너리·Blood 실행 바이너리·tear 버전/설정 SHA-256, 렌더 설정·OS·GPU 환경 기록. Scene IR 해시에 실행 시간·작업 ID·임시 경로·성능값 미포함.
- 공통 즉시 중단: OOM, GPU Device Lost, Crash, 심각한 발열, 기존 계약 위반. **측정하지 못한 항목은 PASS로 처리하지 않는다.**

## 7. 미확인·미결정

| 항목 | 상태 | 메모 |
| --- | --- | --- |
| Kling 최신 요금·무료 티어 범위 | **미확인** | 후속 협의 기준일 2026-12-25에도 Kling 무료/유료 “미확인”, 제작 경로에서 제외. 이 문서는 가격을 단정하지 않으며 오늘 재확인하지 않았다 |
| 영상 모델별 메모리 요구량 | **미확인** | 로컬 영상 생성 모델은 기본 비활성·선택 실험 전용. 모델별 요구량 실측 없음 |
| 동일 씬 three.js 우위 | **미확인** | P3 선택 비교 전이며 미실행. 브라우저/CDP 축은 정본 §10.3에서 막힘. 백엔드 간 MD5 비교 기준 아님 |
| GLB 외형 달성 수준(품질 투자 수준 1/2/3) | **미결정(사용자)** | P0 기준은 Reviewer 4/5 이상이나 현재 G1은 미통과·보류. 어떤 투자 수준(1/2/3)으로 갈지는 사용자 결정 사항 |
| Blood–JS 상호운용 | **미확인** | Blood v0.0.22에 Psychoscript/JS 씬 런타임 없음(정본 §10.3). 씬 의미는 Psychoscript가 유지하고 Blood는 기존 인터페이스 호출만 — 실제 상호운용 경로·제약 미검증 |
| 기존 화로 720p 72프레임 실제 성능·메모리 (M1 Air) | **미측정** | §6의 모든 시간·메모리 수치는 실측 전 제안 목표(후속 협의 원문 명시) |
| 실제 데몬 인터페이스·tear 8계약 원문 | **미확인** | 2차 협의 시점에도 미확인. 관찰 불가 시 BLOCKED, 새 엔드포인트·상태 전이 임의 정의 금지 |
| MD5 계약의 실제 해시 대상(PNG/Raw Pixel/MP4) | **미확인** | 먼저 확인 필요. 기존 계약을 새 해시로 대체하지 않음 |
| GPU 실사용 계측 수단(AdapterInfo 노출·시스템 프로파일러) | **미확인** | 귀속 불가 시 미확인 처리, 신규 Rust로 해결 금지 |
| ComfyUI 실측의 일반화 | **미확인(단일 시드·소수 시험)** | txt2img 145~245초/장, img2img 42~84초/장은 로컬 실측값. tx2img 단독 마스터 미달, 포즈 변형 0/3, strength ≥0.30에서 주근깨·스터드·홍채 소실(0.15 이하만) |
| Blender 약 4.2초 | **사용자 브리프 값(원문 미확인)** | 헤드리스 에셋 1회 제작 비용. 협의 원문 2건·로컬 문서에서 수치 미확인 |
| 로컬 영상 생성 모델 실현성 | **미확인·기본 제외** | 메모리·시간 한도 초과 가정이 대체안 A~D의 전제 |

## 8. 출처 (구분)

### 8.1 협의 원문 (ChatGPT 제안 — 실측 아님)

- 1차: `/Users/heojeongho/Desktop/My/docs/research/chatgpt-hwaro-animation-method-2026-12-25.md` (7,173행, ChatGPT 웹 F1 경로 비교 / F2 권장안·단계 계획 / F3 리스크·PoC, 원문 innerText).
- 2차 후속: `/Users/heojeongho/Desktop/My/docs/research/chatgpt-hwaro-animation-method-followup-2026-12-25.md` (8,446행, F1 역할 분해·합격선 / F2 대체 워크플로 / F3 Scene IR+PoC).
  - 역할 분담·합격선: 270–1807행 (4.1~6, M1 정책 1546–1807 포함)
  - 대체안 A~D·최소 워크플로·시간 예산·자동 대체: 3000–3990행, 4024–4218행
  - Blood/Psychoscript 역할·최소 PoC·비용·최종 권장: 4218–4662행, 4856–5009행
  - 아키텍처 ADR·Minimal Scene IR(포함 5162–5471, 예시 5471–5506, 제외 5506–5705, 책임 5705–5737): 5009–5737행
  - PoC 공통 조건·순서·P0/P1/P2: 5737–6800행
  - tear 최소 PoC: 6833–7193행 · P3(선택): 7193–7410행 · 측정 방법: 7410–7825행 · 프레임 해시 계약: 7825–8014행 · Go/No-Go: 8014–8270행 · 최종 결정서: 8270–8446행
- 주의: 원문 스스로 “모든 기술 수치·기준은 실측 전 제안/목표”라고 명시한다.

### 8.2 Reviewer 검수 결론 (대화 기록 기준, 파일 없음)

- 판정: **(나) 수정된 범위로 PoC 권고.**
- 핵심 교정 3건:
  1. **Psychoscript·애니메이션 블렌딩은 이미 존재** → Blood는 선언형 Scene IR·작업 제어로 한정(렌더러·애니메이션 런타임 재구현 금지).
  2. **PoC 순서 교정**: 마스터↔GLB 외형 일치 → 기존 화로 72프레임 → Blood 제어 → 선택적 three.js 비교.
  3. **tear는 신규 도입이 아니라 기존 `@anomaly/tear 0.3.0` 8계약 유지**이며, Blood 제어 경로의 취소/재시작/스냅샷 동등성 확인에 한정.
- Reviewer는 Kling급 픽셀 품질은 화로 단독 미입증이며 기준 이미지+로컬 배경·키아트+화로 애니메이션 혼합이 우선이라고 판정(후속 협의 첫 질문에 인용).

### 8.3 화로 정본 대조 (repo 문서)

- `hwaro/docs/design/blood-full-rewrite-decision-2026-12-24.md` — Blood 전면 재작성(B안) 결정·이관 현황. 특히 §8(MCP 제어면 어댑터·동등성 기록 → Blood MCP 사용 가능), §10.3(막힌 축: wgpu 116종 바인딩 부재·Psychoscript 런타임·브라우저/CDP WebSocket, 재판정 조건).
- `hwaro/docs/design/pilot-12s-v1-remodel-v1.md` — S0 계측·허용오차·S1 상태(GLB md5 `2d71d0329533e4b3bc38d375ee0c0841`, 45,760 tris, 계약 25/25, measure 21/21).
- `hwaro/docs/review/pilot-12s-v1-remodel-v1-r1.md` — G1 프리뷰 r1 시각 판정·정량 결과·체크리스트·**사용자 시각 승인 대기 (G1)**.
- `hwaro/docs/design/pilot-12s-v1-local-workflow.md` — ComfyUI 로컬 실측·한계(txt2img/img2img 실측, 마스터 대체 불가, 포즈 변형 0/3, strength 규칙, gitignored 로컬 자산 경로).

### 8.4 로컬 실측·산출물 (파일 근거)

- `hwaro/stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` — 마스터 (1122×1402, md5 `2c9eef7de4f6972e66872187c9913be5`).
- `hwaro/stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json` — S0 실측 (md5 `34b7c1ee20f0d055e62ef95d4d632855`), `master_landmarks_overlay.png`.
- `hwaro/stage3/assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb` — S1 GLB (md5 `2d71d0329533e4b3bc38d375ee0c0841`, 6,638,488 B, 15 prims, height 1.0951 m).
- `hwaro/stage3/artifacts/clay_p3/rena_master_v1/{front_1080p.png, view34_1080p.png, side_1080p.png, frontLower_1080p.png, front_master_1280x1600.png}` — G1 뷰 PNG. `front_1080p.png` md5 `4cb665163b07f85a74b34ceae89d6bd6`, portrait `6efff0772de234d00b8af6c3b57aba8b`.
- `hwaro/stage3/artifacts/pilot_12s_v1/remodel_v1/preview_r1/compare.png` — 마스터↔G1 대조 (2324×1568, md5 `b96f1d576cf01a2920ef4d55b2b23bb7`).
- ComfyUI 로컬 시험 산출물(로컬 보관, gitignored): `hwaro/stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v3/sweep_manifest.json`, `pose_variation_v1/sweep_manifest.json` 등(경로·규칙은 local-workflow 문서).
- 사용자 브리프(2026-12-25): Blender 약 4.2초(자산 비용), reviewer 교정 요지, 품질 투자 수준 1/2/3 미결정.

## 9. 다음 행동 (실행 아님)

- 이 문서는 **PoC 계획 확정(2026-12-25), 실행 아님** 상태로 닫는다.
- 실제 착수는 별도 사용자 지시 후 **P0(마스터↔GLB 외형 일치·Reviewer 승인)부터** 시작한다. P0 미통과 시 P1 이후로 진행하지 않는다.
- 착수 전 확인 필요: 실제 데몬 인터페이스·tear 8계약 원문·MD5 계약 해시 대상·기존 화로 GPU 계측 수단·Blood v0.0.22의 제어/해시 지원 범위.
