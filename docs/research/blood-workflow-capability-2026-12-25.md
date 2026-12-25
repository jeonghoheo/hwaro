# Blood v0.0.22 워크플로우 능력 조사 — 화로 도입용 공식 근거

- 확인일: 2026-12-25
- 대상 버전 고정: anomalyco/blood **v0.0.22** (릴리스 2026-12-24, 태그 트리 열람)
- 질의: Google 검색 1회 성공(최초 한국어 질의 1회는 탭 소실로 실패 → 동일 주제 영문 질의 1회 재시도, 총 시도 2회) / Google AI 모드 1회
- 신선도 게이트: **통과** — AI 모드 출처 3건, 본문 기준일 2026년 12월·릴리스 존재, 최신 기준일이 오늘(2026-12-25) 기준 120일 이내. 단 AI 모드는 일부 항목을 틀렸으며(아래 watch·retry), 그 항목은 원문을 따름.
- 로컬 대조: 셸 도구 금지 권한이라 `blood guide` 실행은 하지 못했고, 대신 로컬 설치본 `~/.blood/toolchains/v0.0.22/share/skill/pkg.sig`·`std.sig`를 직접 읽어 웹 원문과 대조함(구분 표기: [로컬 sig]).

## 능력별 판정표

기준일: 각 행의 원문은 v0.0.22 태그 스냅샷이므로 기준일은 **2026-12**로 통일. 확인일은 모두 2026-12-25.

### 1) 이미지

| 능력 | 판정 | 근거 |
|---|---|---|
| PNG 디코딩/인코딩 | [확인됨] 기준일 2026-12 | pkg/image README 표: Decode Gray/gray-alpha/RGB/RGBA/indexed 1/2/4/8/16-bit, tRNS, Adam7 / Encode `png_encode(src)` RGB8(RGBA8 if alpha). 결과 tightly packed straight RGBA. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/image |
| JPEG 디코딩/인코딩 | [확인됨] 기준일 2026-12 | 같은 표: 8-bit Huffman sequential/progressive, L/RGB/YCbCr/CMYK/YCCK scaled decode / `jpeg_encode(src,quality)` 4:4:4, `jpeg_encode_420` 4:2:0, quality 1-100. [로컬 sig] image.jpeg_encode 시그니처 |
| 치수·픽셀 접근 | [확인됨] 기준일 2026-12 | `image.inspect` dimensions/source layout, `image.probe`. [로컬 sig] struct image.Image{w,h,pixels:Vec<u8>}, image.Header{w,h,channels,has_alpha}, image.pixel_bytes |
| 리사이즈/리샘플 | [확인됨] 기준일 2026-12 | `image.resize` Lanczos3, `image.resample` Pillow13 RGBA8 매칭 필터 8종 |
| 합성(composite) | [확인됨] 기준일 2026-12 | `image.flatten_rgba(src,0xffffff)` composite onto white. [로컬 sig] flatten_rgba 시그니처 |
| 프레임 비교(측정) | [확인됨] 기준일 2026-12 | `image.diff(expected,actual,options)` RGBA8 비교, DiffReport(exact/within/mismatched/max_delta/dirty Rect) |
| 컨택트시트(grid/montage) 헬퍼 | [미확인] | pkg/image README·로컬 pkg.sig에 grid/contact/montage/tile API 부재(sig의 grid는 audio.BeatGrid뿐) |

- **화로 판정 1줄**: 측정(diff)·썸네일(resize+png_encode)은 공식 API로 바로 가능하고, 컨택트시트는 pixels에 직접 배치하는 자작 코드가 필요(공식 montage 없음).

### 2) 데이터 / 스펙

| 능력 | 판정 | 근거 |
|---|---|---|
| TOML 파싱 | [확인됨] 기준일 2026-12 | pkg/toml: Parse/validate/edit(comment-preserving)/format TOML 1.1 및 엄격 1.0, toml.parse, toml.encode_json. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/toml |
| YAML 파싱/방출 | [확인됨] 기준일 2026-12 | pkg/yaml: Pure-Blood zero-unsafe YAML 1.2.2 parser and emitter, no FFI. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/yaml |
| 설정 로딩+타입 디코딩 | [확인됨] 기준일 2026-12 | pkg/config: .env+TOML, provenance snapshots, layered merging, @derive(config.Config) typed decode. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/config |
| 코드생성(@derive) | [확인됨] 기준일 2026-12 | README: Compile-time code generation, @derive generates JSON, CLI, HTTP. proto.gen(schema parsing/codegen), abi.derive_c/metal/wgsl/hlsl/swift [로컬 sig] |
| TOML/YAML 전용 코드생성기 | [미확인] | 확인된 생성기는 proto.gen·config derive·abi derive뿐. toml/yaml 파서 결과로 자작 생성기는 가능 |
| 범용 템플릿 엔진 | [미확인] | pkg 트리에 template 패키지 없음. regex.expand_template은 캡처 확장용. 문자열 보간은 언어 기능(README ${i} 예제)으로 확인됨 |
| 해시 | [확인됨] 기준일 2026-12 | [로컬 sig] std.crypto.md5 (기존 assay 실전검증), std.hash.Blake3, std.crypto.Sha1 |
| 증분 처리 | [확인됨/부분] 기준일 2026-12 | README: Incremental checks, blood check reuses earlier results, blood test skips unchanged. 파일 해시+감지 전용 유틸은 미확인이라 watch+해시 조합 자작 |

- **화로 판정 1줄**: TOML/YAML 파싱과 @derive 코드생성은 공식 지원이라 빌더 입력층에 바로 쓸 수 있으나, TOML/YAML 전용 생성기와 범용 템플릿 엔진은 없어 생성기 본체는 자작해야 함.

### 3) 프로세스 / 오케스트레이션

| 능력 | 판정 | 근거 |
|---|---|---|
| 파일 감시 | [확인됨] 기준일 2026-12 (AI모드 미확인→원문 정정) | pkg/watch: recursive filesystem watcher, Linux inotify+epoll, macOS FSEvents, Windows ReadDirectoryChanges, Watch.open/next_batch, Create/Update/Delete, C ABI blood_watch_*. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/watch |
| 재시도 | [확인됨] 기준일 2026-12 (AI모드 미확인→원문 정정) | pkg/schedule: composable retry/repeat schedules, deterministic jitter, retry/retry_with/retry_with_budget, cron. [로컬 sig] schedule.retry_with, RetryBudget. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/schedule |
| 백그라운드 동시성 | [확인됨] 기준일 2026-12 | README: Structured concurrency, tasks race/parallel/time limit, scope waits. [로컬 sig] std.tasks.Task.join/cancel, job_id |
| 영속 잡 큐/데몬 | [미확인] | pkg 목록·sig에 영속 큐 없음. schedule은 in-process runner(caps [.Clock]) |
| rate limit | [확인됨] 기준일 2026-12 | pkg/ratelimit 존재 (v0.0.22 pkg 트리) |

- **화로 판정 1줄**: 파일 감시→변경 시 재실행+schedule 재시도는 공식 부품으로 조립 가능하나, 영속 큐·데몬 수명주기는 자작 오케스트레이션으로 남음.

### 4) 코드 주도 캐릭터 / 애니메이션 파이프라인

| 능력 | 판정 | 근거 |
|---|---|---|
| 모션 프리미티브 | [확인됨] 기준일 2026-12 | pkg/motion: Pure-Blood motion primitives reusable across UI, terminal, games, WASM. spring Pose/Form/Segment+retarget, ease Bezier, flow Measured Reach. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/motion |
| 타임라인/편집시계 | [확인됨] 기준일 2026-12 | pkg/timeline: frame_to_ns exact, EditClock, ShotWindow(pose clamping,cut_frame), TimeRamp/TimePin, Stagger choreographic beats. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/timeline |
| ui 애니메이션 | [확인됨] 기준일 2026-12 | README: ui draws native windows on GPU, controls/layout/text/animation. Linux wgpu-native v29+Clang19 요구 명시(ui 내부 경로, 범용 wgpu 바인딩과 구분). https://github.com/anomalyco/blood |
| ui.web | [확인됨] 기준일 2026-12 | pkg/ui/web: browser host adapter for ui.App, frame snapshot, input/edit bridge, JS modules. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/ui/web |
| pkg/gpu 프리미티브 | [확인됨(제한)] 기준일 2026-12 | standalone, no in-repo consumers. Gpu.Sim does not rasterize render-pass ops. Backend drivers stay outside package. 즉 실행 백엔드 아닌 핸들/레이아웃/캐시 프리미티브. https://github.com/anomalyco/blood/tree/v0.0.22/pkg/gpu |
| 캐릭터 전용(리깅/IK/스키닝/블렌드트리) | [미확인] | pkg 트리 전수에 없음. [로컬 sig] bone/skin/skeleton은 무관 항목(ui 로딩 skeleton 등), keyframe은 ffv1 인코더 필드뿐. math/noise/materials는 있으나 캐릭터 파이프라인 사례 미확인 |

- **화로 판정 1줄**: 수치 시간층(motion+timeline)은 공식 표면이 있어 키프레임/포즈 샘플링 입력으로 쓸 수 있으나, 본/IK/스키닝 계층은 공식 패키지가 없어 화로 빌더가 계속 소유해야 함.

## AI 모드와의 차이 (원문 우선)
- AI 모드는 watch·retry를 미확인으로 답했으나 원문 pkg/watch·pkg/schedule과 로컬 sig가 확인 → 정정함. 나머지는 원문과 일치.

## 출처 목록 (전부 직접 열람, 확인일 2026-12-25)
1. 릴리스 v0.0.22 (2026-12-24): https://github.com/anomalyco/blood/releases/tag/v0.0.22
2. 저장소 README: https://github.com/anomalyco/blood
3. pkg 전체목록 v0.0.22: https://github.com/anomalyco/blood/tree/v0.0.22/pkg
4. pkg/image: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/image
5. pkg/toml: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/toml
6. pkg/yaml: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/yaml
7. pkg/config: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/config
8. pkg/watch: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/watch
9. pkg/schedule: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/schedule
10. pkg/motion: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/motion
11. pkg/timeline: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/timeline
12. pkg/gpu: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/gpu
13. pkg/ui/web: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/ui/web
14. pkg/proto: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/proto
15. 로컬 대조본: ~/.blood/toolchains/v0.0.22/share/skill/pkg.sig · std.sig (파일 직접 읽음, 셸 실행 대체)

## 미확인 요약
- 이미지 컨택트시트 헬퍼, TOML/YAML 전용 코드생성기, 범용 템플릿 엔진, 파일해시 증분 전용 유틸, 영속 잡 큐/데몬, 리깅/IK/스키닝/블렌드트리 패키지.
- 로컬 blood guide/pkg 셸 실행 대조는 권한(셸 금지)으로 미실행, sig 파일 대조로 대체.

산출물 경로: ~/Desktop/My/hwaro/docs/research/blood-workflow-capability-2026-12-25.md
