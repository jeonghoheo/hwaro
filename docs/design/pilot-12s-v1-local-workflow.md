# 파일럿 12초 v1 — 로컬 클레이 이미지 운용 규칙 (확정)

- **상태: 운용 규칙 확정(2026-12-25), 3D 착수는 별도 승인 후**
- 이 문서는 확정 디자인 스펙 `docs/design/pilot-12s-v1-design-spec.md`를 전제로, **ChatGPT 웹 마스터 생성 + 로컬 SDXL(Draw Things 확장·ComfyUI) 이미지 운용**에서 실제로 관찰·검증된 규칙만 기록한다. 스펙 문서 자체는 바꾸지 않는다. 새 이미지 생성은 하지 않았다.
- 실험 환경: 로컬 ComfyUI 0.48.0(`127.0.0.1:8188`) + draw-things-comfyui 확장 gRPC(`localhost:7859` TLS), 모델 **SDXL Base 1.0** 로컬 변환본 `sd_xl_base_1.0_f16.ckpt` (comfyui 표준 체크포인트 `sd_xl_base_1.0.safetensors`는 VAE 대조용). 비용 0, 클라우드/유료 모델 미사용.

## 근거 파일

| 역할 | 경로 |
| --- | --- |
| 확정 스펙 | `docs/design/pilot-12s-v1-design-spec.md` |
| ChatGPT 원문 문답 | `/Users/heojeongho/Desktop/My/docs/research/chatgpt-image-method-raw-2026-12-25.md` |
| ChatGPT 후속 문답 (EXP-01·EXP-02·스크립트 절) | `/Users/heojeongho/Desktop/My/docs/research/chatgpt-image-method-followup-2026-12-25.md` |
| 마스터 생성 기록 | `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/generation_record.md` |
| 로컬 이식 시험 1 (자연어 txt2img / img2img 0.45) | `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v1/generation_record.md` |
| 로컬 이식 시험 2 (sdxl_clay_portrait_v1, 896×1152·DPM++ 2M Karras·32·CFG 5.5) | `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v2/generation_record.md` |
| EXP-01/EXP-02 스윕 | `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v3/generation_record.md` |
| 포즈 변형 시험 | `stage3/artifacts/pilot_12s_v1/design_reconfirm/pose_variation_v1/generation_record.md` |

## 1. 마스터 생성법 (ChatGPT 웹)

- **절차(chatgpt_v1 기록 요지)**: 스킬 `chatgpt-image-browser` 절차로 사용자의 **실제 Brave 브라우저(browse)** 에서 실행. ① **G1 실행 승인**(텍스트만, 참조 이미지 없음, Plus 사용량 1회 고지) → ② **ChatGPT 웹 로그인 확인** → ③ **G3 전송 승인** → ④ **생성 1회 전송**. 참조 이미지가 없어 G2(참조 승인)는 해당 없음. 로그인·2FA는 사용자가 직접. (탭 843087732, 그룹 `chatgpt-image`)
- **다운로드 실패와 채택 방식**: 브라우저 다운로드 버튼은 활성화됐으나 `~/Downloads`에 완성 파일이 생기지 않아, **재전송 없이 사용자가 채팅 화면의 이미지를 복사·붙여넣기한 파일**을 사용자 지정 파일로 채택(스킬 실패 폴백).
- **저장 위치**: `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/` (gitignored 로컬 보관)
  - `candidate.jpg` — 복사본(원본 JPEG), 1122×1402, 243,021 B, md5 `12aea578299aa1cf9ba6a11324c5fa9f`
  - `candidate.png` — PNG 변환본, 1122×1402, 1,852,499 B, md5 `2c9eef7de4f6972e66872187c9913be5` (sha256 `9278c27b29f3406773d9bdad272303999b49fc783aa8e0b85c5da9fa59273333`)
- 마스터 결과는 스펙 체크리스트를 거의 다 충족(무광 클레이, 정면 흉상+회색 배경, 긴 흐르는 락, 단일 구리 눈썹, 주근깨, 양쪽 진주 스터드, 로즈 입술, 헤이즐그린 눈 등)했고, 로컬 생성들의 **비교 기준본·img2img 시작 이미지**로만 사용한다(재생성 금지).

## 2. 프롬프트 템플릿 (Positive B · 공통 Negative 전문)

### Positive B (후속 문답 EXP-01 B 원문 = EXP-02 공통 positive)

```text
A front-facing head-and-shoulders portrait of a cute adult female art doll made from colored matte polymer clay.

She has soft round cheeks, a short rounded chin, a broad smooth forehead, two large open eyes looking directly at the camera, hazel-green irises with amber-brown centers, natural long eyelashes, and one soft copper-brown arched eyebrow above each eye.

She has a small nose with a rounded tip, rose-pink lips with a gentle smile, and visible small brown freckles across her forehead, nose and both cheeks.

Her long copper-red wavy hair is worn loose, center-parted, falling in front of both shoulders and extending to the bottom of the image.

She wears a simple pink-cream blouse covering both shoulders, with one small round pearl stud attached directly to each earlobe.

Warm peach-beige complexion, separate flowing hair locks, fine matte clay texture with subtle grain, soft diffused studio lighting, plain seamless light-gray background.
```

### 공통 Negative 전문 (EXP-01·EXP-02 원문)

```text
closed eyes, duplicate eyebrows, bulging eyes, hair bun, updo, dangling earrings, painted blush circles, bare shoulders, text, watermark, logo
```

- 원문 문답의 9블록 구조(Subject / Style & Medium / Composition / Morphology / Features / Material & Texture / Color / Lighting & Environment / Constraints)와 템플릿 문구(“sculpted entirely from matte modeling clay, with subtle grain”, “only one soft copper-brown arched eyebrow above each eye”, “separate flowing locks with naturally tapered ends”, “plain seamless light-gray studio background”)를 문장으로 반영한다. `eyebrows` 단독 단어는 negative에 넣지 않는다(정상 눈썹까지 사라질 수 있음 — 원문 문서 4.2).

## 3. 로컬 txt2img 규칙

- **첫 문장 규칙(EXP-01 관찰)**: 조각상 표현(**bust sculpture / sculptural / sculpted bust**) 금지. **채색 인형 표현 “cute adult female art doll made from colored matte polymer clay”** 사용(Positive B 첫 문장). 같은 나머지 문장·negative·설정에서 A(“bust sculpture…”)는 무채색 석고/마네킹상, B(“cute adult female art doll… colored matte polymer clay”)는 채색 인형으로 분기했다(단 B도 홍채색·주근깨·스터드·눈썹·아동 비율·블러시 패치·실사 모발 문제로 스펙 완전 충족은 아님).
- **기본 설정**: SDXL Base 1.0 · **1024×1024 · Euler A · 20 steps · CFG 7.0** · seed 예시 421337 · strength 1.0 · LoRA/ControlNet/IP-Adapter/Refiner/Upscale Off. (원문 EXP 표 기준. 문서 예시 DPM++ 2M Karras·32·CFG 5.5·896×1152 프로파일은 로컬에서 고전 조각상으로 이탈한 실패 관찰이 있음 — local_transfer_v2)
- **negative는 짧게**: 태그 스프라이트식 긴 negative 나열 금지. **실제 오류 그룹만** 분리해 넣는다(공통 Negative 예: closed eyes, duplicate eyebrows, bulging eyes, hair bun/updo, dangling earrings, painted blush circles, bare shoulders, text, watermark, logo). 자연어 문안이 이미 “no drop earrings / no gloss / no text”를 문장에 담으므로 negative는 보조로만.
- **한계(관찰)**: **로컬 txt2img 단독으로는 ChatGPT 기준본 수준(주근깨·진주 스터드·헤이즐 홍채 동시 충족)을 재현하지 못했다.** 자연어 한 문단(Euler A·20·CFG 7, 최소 negative)은 업두·드롭 귀걸이·회색 눈·주근깨 없음으로 이탈(local_transfer_v1), 9블록+프로파일(DPM++ 2M Karras·32·CFG 5.5·896×1152)은 무채색 고전 조각상이 됨(local_transfer_v2), EXP-01 B도 핵심 미세 특징 미달. → **txt2img는 마스터 기준본의 대체가 아니라 보조/탐색용**으로만 운용.

## 4. 로컬 img2img 강도 규칙 (기준본 동일 포즈 약한 보정)

- **시작 이미지 준비**: ChatGPT 기준본 `chatgpt_v1/candidate.png`(1122×1402) → **정사각 크롭 box (0,30,1122,1152)=1122×1122 → LANCZOS 균일 0.9127배 리사이즈 1024×1024**(가로 왜곡 없음, 상단 30px·하단 250px 절단; 정규화본 md5 `2f68d3efbc7b976095a1b008a09a11cd`, sha256 `9780bc3d7947a087d3c2bd5a903fa76fd98eb652bb0a494db0f612c01e2e8ce4`). ComfyUI input 임시 사본은 작업 후 **삭제**. 시각 결함은 재시도 금지(기술 오류만 예외).
- 설정: SDXL Base 1.0 · 1024×1024 · Euler A · 20 steps · CFG 7.0 · seed 421337 고정 · strength만 변경 · LoRA/ControlNet/IP-Adapter/Refiner/Upscale Off.

| strength | 관찰 결과 (EXP-02 + local_transfer_v1) | 권장 용도 |
| --- | --- | --- |
| **≤ 0.15** (시험값 0.15) | 주근깨·양쪽 진주 스터드·헤이즐그린 홍채·단일 눈썹·긴 락·무광 클레이·회색 배경 **모두 유지**(주근깨 약간 옅어짐) | **기준본 동일 포즈의 약한 보정용 권장** |
| 0.30 | **진주 스터드 소실 · 주근깨 약화**, 홍채 헤이즐-앰버 쪽으로 이동 | 비권장(미세 특징 손실 시작) |
| 0.35 | 포즈 시험에서 주근깨·스터드·홍채(골드-앰버) 손실 | 비권장 |
| 0.45 | **주근깨 거의 소실 · 스터드 소실 · 홍채 골드-앰버 변색**(눈 커짐, 머리 매끈화). local_transfer_v1 0.45도 주근깨·스터드 소실·회색-모브 눈·주황빛 눈꺼풀 라인 | 비권장(디테일 소실 심함) |

- **VAE round-trip 대조(EXP-02)**: KSampler 없이 표준 ComfyUI `CheckpointLoaderSimple(내장 VAE)→VAEEncode→VAEDecode→SaveImage`로 처리한 결과는 기준본과 **시각적으로 구분 불가 수준(무손실에 가까움)**. → 미세 특징 소실 원인은 VAE 압축이 아니라 **strength(샘플링 재구성 강도)** 쪽이다.
- 운용 규칙: **같은 포즈의 미세 보정은 strength 0.15 이하만.** 0.30 이상은 신원 미세 특징(주근깨·스터드·홍채)이 먼저 소실되므로 금지.

## 5. 포즈 변형 한계

- 시험(pose_variation_v1): 기준본 img2img에 포즈 문장만 추가, seed 421337 고정, **strength 0.30~0.35** — V1 3/4 고개 돌림(0.35), V2 고개 기울임+눈 감은 미소(0.30, negative에서 `closed eyes` 제거), V3 시선 상향(0.30).
- 결과: **포즈 변경 성공 0/3.** 세 변형 모두 정면·같은 구도 그대로였고(V2는 눈도 감지 않음), 그 상태에서 **주근깨 0/3 · 진주 스터드 0/3 · 헤이즐그린 홍채 0/3(→골드-앰버)**로 미세 특징만 잃었다. 단일 눈썹·긴 락·무광 클레이·핑크 상의·회색 배경·젊은 성인 인상은 유지.
- **규칙**: 문장 추가만으로 img2img 0.30~0.35에서 포즈·표정 변경은 **불가(0/3)**. 포즈 변경이 필요하면 ① **ControlNet/OpenPose 등 구조 제어**(현재 미구성·미검증)를 구성하거나, ② **포즈별로 ChatGPT 웹 마스터 생성을 새로 받아** 그 이미지를 기준본으로 삼는다. 로컬 img2img 0.30 이상으로 포즈를 바꾸는 운용은 하지 않는다.

## 6. 스크립트 자산 (artifacts, gitignored 로컬 보관)

| 자산 | 경로 | 비고 |
| --- | --- | --- |
| EXP-01/EXP-02 스윕 스크립트 | `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v3/clay_sdxl_sweep.py` | 14,917 B. 원문 `clay_sdxl_sweep.py`는 문서에 인라인되지 않아(다운로드 UI 산출물) 7.2 핵심 로직·서술 기반 동등 구현. ComfyUI HTTP + DrawThingsSampler 노드, VAE Only는 표준 VAEEncode/VAEDecode, 컨택트시트·manifest 생성 |
| EXP manifest | `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v3/sweep_manifest.json` | 12,503 B — 파라미터·프롬프트·md5·prompt_id·레퍼런스 sha256 |
| 포즈 변형 스윕 스크립트 | `stage3/artifacts/pilot_12s_v1/design_reconfirm/pose_variation_v1/pose_sdxl_sweep.py` | 12,985 B — clay_sdxl_sweep.py 로직 재사용, V1~V3·시트 |
| 포즈 manifest | `stage3/artifacts/pilot_12s_v1/design_reconfirm/pose_variation_v1/sweep_manifest.json` | 10,800 B |

- 위 경로는 모두 **`stage3/.gitignore`(artifacts/)로 gitignored — 커밋되지 않는 로컬 보관**이다. 필요 시 별도 백업할 것.
- 참고: 두 스크립트의 원문 대비 차이(엔드포인트·노드 구성·레퍼런스 크롭·시드 범위 등)는 각 실험의 generation_record에 명시돼 있다.

## 7. 미확인·한계

- 대부분 **단일 시드 관찰**이다: EXP-01은 지시 범위상 seed 421337 하나만 A/B(문서 표의 421338/421339 미실행), EXP-02·포즈 시험도 seed 421337 단일, txt2img 시험들은 각 1회 생성. 경향성의 통계적 유의성은 **미확인**.
- **런타임 차이**: ComfyUI(MPS/표준 노드) · Draw Things gRPC 확장 · ChatGPT 웹은 샘플러·난수·구현이 달라 같은 설정에서도 결과가 달라질 수 있다(원문 문답도 동일 취지 명시). VAE 대조만 ComfyUI 표준 체크포인트 내장 VAE 사용(생성은 Draw Things 변환 모델 — 같은 SDXL Base 1.0 계열).
- **ChatGPT 내부 파라미터는 알 수 없음**: 후속 문답의 프리셋(EXP 파라미터 표, 프로파일 `sdxl_clay_portrait_v1`, 9블록 템플릿)은 **설계 제안**이며 로컬 검증 결과 일부는 기대와 어긋났다(고전 조각화 등). 검증되지 않은 제안을 사실로 취급하지 않는다.
- 평가는 축소하지 않은 1024² PNG **직접 열람에 의한 정성 판정**(수치 지표 없음). Euler A는 Draw Things의 Euler Ancestral 매핑이고 scheduler `normal`은 별도 입력 없이 기본 스케줄(근사). 레퍼런스 전처리는 후속 문답 제안(비율 유지 패딩) 대신 프로젝트 지시의 정사각 크롭을 사용했다.
- 이 문서 이후의 새 이미지 생성·3D 재조형은 별도 지시/승인 후에만 한다.

## 상태

- **운용 규칙 확정(2026-12-25), 3D 착수는 별도 승인 후** — 이 문서는 규칙 기록이며 이미지 생성·스펙 수정·커밋을 하지 않았다.
