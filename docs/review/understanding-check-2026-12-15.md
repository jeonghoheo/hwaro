# 검수 — 이해 점검: Blender 자산 전용 / hwaro 렌더러 / TypeGPU·시뮬레이션 판정 + 첫 Blender 자산 PoC (2026-12-15)

- 대상(delta): `docs/research/typegpu-kit-fit-2026-12-15.md`, `docs/research/sim-vs-webgpu-2026-12-15.md`, `docs/design/agent-pipeline-plan.md`(§1.1·§3·§7.1·§8), `docs/design/teaser-plan.md`(개정 5차·§1·§6·§9.1·§10), `stage3/tools/blender/build_teaser_prop.py`, `stage3/assets/teaser/clay_matrioshka.glb`, `stage3/scenes/teaser_clay_prop_scene.js`, `stage3/smoke_teaser_asset.sh`
- 검수자: reviewer (`opencode-go/hy4-flash`), 읽기 전용. **1차 판정 검증됨 + 지적 4건(medium 2·low 2)** → 메인이 전건 수정 후 최종 검증.
- 조사: researcher (`opencode-go/deepseek-v4.1-flash`) 2건 — Google AI 모드 + 공식 원문 대조, 출처·기준일·미확인 분리.

## 결론 (사용자 질문에 대한 검증된 답)

1. **Blender 5.3.0 헤드리스 = 에셋 제작 전용(무대 소품 제작소)**: 모델링(Boolean/Bevel/Subdivision)·Geometry Nodes·UV Unwrap·리그·키프레임·glTF export. **렌더링·물리 베이크는 Blender로 하지 않는다**(MacBook Air M1). 렌더 전담 = **hwaro(Rust wgpu = 네이티브 WebGPU/Metal)**.
2. **TypeGPU/TypeGPU Kit 미도입**: `@typegpu/kit` 0.1.3(2026-12-04, MIT)은 TypeGPU 기반 TS GPU 모듈 모음(브라우저/React Native). 공식 headless 런타임 경로 없음, Node+dawn.node는 테스트 도구(`@typegpu/kit/testing/dawn`). TypeGPU 0.12.12·PR #3558 open 유지. 2026-12-13 안D(Rust wgpu + Psychoscript) 유지 — 의존성 추가 근거 없음(참고 패턴만: 버전 일치 스킬/.md 문서, 모듈 계약, recordingRoot/dawn.node 테스트 분리).
3. **물리 시뮬레이션 주장 = 부분참**: Blender 5.3 Mantaflow·Cloth는 CPU 전용(매뉴얼·devtalk 확인). "TypeGPU/WebGPU로 넘기면 훨씬 빠르다"는 조건부 — WebGPU 천 논문(arXiv 2507.11794)은 WebGL 대비이고, WGSL f32 atomic 없음·storage buffer 기본 128MiB·비동기 readback·구현 비용 때문에 일반화 불가. 현재 티저에 액체·천 필수 샷이 없어 시뮬레이터를 도입하지 않고 키프레임/스킨/절차 셰이더/Rust CPU 사전계산 morph·vertex animation으로 처리. hwaro에는 현재 compute op/pipeline이 없다(코드 확인). 액체 샷이 추가되면 저해상도 Blender CPU 베이크 프로토타입 후 필요 시 hwaro wgpu compute를 신규 엔진 작업으로 검토.
4. **Draco·웹 최적화 압축 미사용**: hwaro `glb.rs`가 모든 extensions를 거부(`KHR_draco` 포함, `glb.rs:3420`). Blender exporter에서 extensions 0으로 내보낸다.

## reviewer 지적 및 처리 (4건)

| # | 심각도 | 위치 | 문제 | 처리 |
|---|---|---|---|---|
| 1 | medium | `docs/research/sim-vs-webgpu-2026-12-15.md` / `agent-pipeline-plan.md:23` | hwaro compute 유무가 "미확인"과 "코드 grep 확인 없음"으로 상반 | 메인이 `rg -i compute stage3/src` 재확인(엔진에 ComputePipeline/compute pass 없음, glb.rs CPU `compute_deform`만) → 조사 문서 표·옵션②·미확인 목록 갱신(확인으로 통일) |
| 2 | medium | `docs/research/sim-vs-webgpu-2026-12-15.md:38` | 무출처 수치 행("WebGL 65.5K/3.58fps 약 160배") | 수치 제거, "arXiv 초록 밖 미확인(수치 미채택)" + arXiv 출처 URL 유지 |
| 3 | low | `agent-pipeline-plan.md` §7.1 / `teaser-plan.md` §9.1 | GLB JSON nodes=1과 런타임 model.nodes=4 맥락 미설명 | "GLB JSON nodes=1·hw.kit.gltf model.nodes=4(prims 4 확장 → draws=5)" 명시 |
| 4 | low | `stage3/smoke_teaser_asset.sh` | 성공 판정이 summary의 determinism/distinct 플래그를 직접 확인하지 않음 | jq 없이 grep로 `"determinism_ok": true`·`"distinct_md5": true` 명시 검증 추가 후 재실행 |

## 최종 메인 재검증 (수정 후)

```text
$ cd .../teaser/stage3 && /usr/bin/time -p bash smoke_teaser_asset.sh
real 5.24
...
  ok    summary determinism_ok=true distinct_md5=true
TEASER ASSET OK
```

- exit 0. `artifacts/teaser_asset/summary.json`: `frames=2`, `width=1280`, `height=720`, `runs=2`, `determinism_ok=true`, `distinct_md5=true`, 프레임 md5 `9d440810aef35d916b1fb299cb101191`·`4acca854474dc711884ec2b7ea48e95f`(2회 렌더 2/2 일치), checks 실패 0.
- `artifacts/teaser_asset/result.json`: `frames=2`, `fps=24/1`, `render_ms=80`, `encode_ms=86`, `mp4_bytes=15446`, `status=done`(실행마다 변동; 직전 메인 87/86, worker 82/78).
- GLB: 451,284 B·18,144 tris·extensions 0·buffer 1개(uri 없음)·images 0·빌드 2회 md5 동일 `325549f2a6281c01dffb3c909fc5d8b7`·generator `Khronos glTF Blender I/O v5.3.43`. Blender 빌드 wall 1.05 s(worker 1회).
- `grep -c python3 smoke_teaser_asset.sh`=0, `grep -c jq`=0.
- 메인이 PNG 2장(`artifacts/teaser_asset/frame_0000.png`·`frame_0001.png`)을 직접 열어 시각 확인: 겨울 밤 배경·눈 바닥 위 빨간 클레이 마트료시카(크림 얼굴·검은 눈·스카프·꽃 장식), t1은 3/4 각도·회전으로 상이.
- `git diff --check` clean. 엔진 `src/**`·기존 스모크/씬/툴/자산 수정 0, 커밋 0.

## 미검증 / 남은 항목

- 첫 PoC는 **메시 전용**: 리그/skin(`JOINTS_0`/`WEIGHTS_0`)·morph targets·노드 애니메이션·Geometry Nodes·임베드 PNG/JPEG 텍스처·캐릭터 에셋은 미검증.
- Blender 내장 `bpy`를 에셋 빌드 내부에서만 쓰는 기본안은 사용자 명시 승인 대기(지금까지는 기본안으로 진행).
- M1 8GB에서의 Mantaflow/Cloth 실측 시간·메모리, 1920×1080·20~24초 최종 렌더 시간: 미측정.
- 기존 다른 스모크/regress의 python3 제거(Phase 2·3), Stage 10~12 본 작업: 미착수.
