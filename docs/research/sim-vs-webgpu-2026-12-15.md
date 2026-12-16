# Blender 물리 베이크 vs WebGPU(TypeGPU) 시뮬레이션 — 주장 검증

- 기준일: **2026-12-15**
- 질문: "Blender 내장 물리 시뮬레이션(액체 Mantaflow·천 Cloth) 대신 TypeGPU(WebGPU)로 넘기는 것이 훨씬 빠른가?"
- 방법: Google AI 모드 1회 질의(신선도 게이트 **통과** — 자체 기준일 2026-12-08, 출처 12건, 11.9초) → 핵심 주장을 공식 원문으로 재대조.
- 대조 원문: docs.blender.org 5.3 매뉴얼, developer.blender.org 릴리스 노트, devtalk.blender.org, W3C WebGPU/WGSL 스펙, arXiv, TypeGPU 공식 문서, docs.rs(wgpu).
- 표기: **[확인]** 원문 대조 완료 / **[추론]** 확인 사실의 조합·판단 / **[미확인]** 2차 자료뿐이거나 대조 실패.

---

## 1. Blender 5.x Mantaflow·Cloth는 CPU 전용인가 (MacBook Air M1 기준)

| 항목 | 내용 | 표기 | 출처 |
|---|---|---|---|
| Cloth | 매뉴얼이 "it is CPU-intensive"라고 명시. Cloth 설정·캐시 페이지에 GPU 디바이스 선택 항목 없음 | [확인] | https://docs.blender.org/manual/en/latest/physics/cloth/introduction.html (Blender 5.3 Manual, 2026-12-15 확인) |
| Mantaflow(액체/가스) | Blender 개발 포럼 제안 스레드: "Currently, Mantaflow simulates FLIP/APIC on the CPU." GPU 디바이스 선택은 **제안(proposal)** 단계이며 구현 아님 | [확인] | https://devtalk.blender.org/t/physics-gpu-acceleration-for-mantaflow-flip-apic/46129 (2026-10-25 게시, 2026-12-15 확인) |
| Fluid 도메인 설정 | Domain Settings 페이지에 GPU/Device 항목이 없음. 캐시 페이지: "Baking takes a lot of compute power (hence time)." | [확인] | https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/settings.html · https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/cache.html (5.3 Manual, 2026-12-15 확인) |
| 버전·릴리스일 | Blender 5.0은 2025-11-18, 5.3은 2026-11-10 릴리스 | [확인] | https://developer.blender.org/docs/release_notes/5.0/ · https://developer.blender.org/docs/release_notes/5.3/ (2026-12-15 확인) |

**판정**: Blender 5.3 기준 Mantaflow(액체·가스)와 Cloth는 CPU 전용이다(위 3개 원문). 매뉴얼에 시뮬레이션용 GPU 가속 옵션이 없다.

**M1 8GB 제약 — 미확인/추론**
- AI 모드가 인용한 "M1 통합 8GB 중 실제 사용 가능 4~5GB", "128 분할 ≈ 210만 복셀 → 256 분할 ≈ 1,680만 복셀(8배)", "권장 RAM 32GB/VRAM 8GB", "팬리스 스로틀링"은 2차 블로그(geturna, Medium)뿐 — 원문 대조 실패 → **[미확인]**. 복셀 수 8배(2³)는 기하학적 사실이나 특정 수치는 **[추론]**.
- 매뉴얼 확인 서술: 계산 시간·메모리 사용이 커질 수 있다("calculation times and memory use might exponentially increase" — 장애물 관련 문맥). M1 8GB 실측 시간은 **[미확인]**.

---

## 2. "TypeGPU(WebGPU)로 넘기면 훨씬 빠르다"는 주장

### (a) TypeGPU compute 지원 [확인]
- 공식 문서 첫 화면에 `'use gpu'` 함수 → WGSL 생성 → `root.createGuardedComputePipeline(main).dispatchThreads()` 예제가 있다. compute shader를 1급으로 지원한다. — https://docs.swmansion.com/TypeGPU/ (2026-12-15 확인)
- 이전 조사(2026-12-13): `typegpu` 0.12.12, `initFromDevice({ device })`로 네이티브 GPUDevice 주입 가능 — `docs/research/typegpu-headless-feasibility.md`.

### (b) 유체·천 시뮬레이션 사례/성능 근거
| 근거 | 내용 | 표기 | 출처 |
|---|---|---|---|
| WebGPU 천 시뮬레이션 논문 | arXiv:2507.11794 (2025-07-15 제출). 초록: WebGPU가 고해상도에서 WebGL보다 크게 우수, 최대 640K 노드에서 60fps 유지, 4K~100K 노드 천-충돌 실시간 처리 | [확인] (초록 기준) | https://arxiv.org/abs/2507.11794 |
| AI 모드가 인용한 WebGL 대비 구체 배수·노드 수·한도 제한 수치 | arXiv 초록에는 없고 본문 미대조 → **[미확인]**(수치 미채택) | [미확인] | https://arxiv.org/abs/2507.11794 |
| 유체 WebGPU 사례(Codrops 2025-02-26, Particles4All 등) | 페이지 403(봇 차단)으로 원문 대조 실패 | [미확인] | https://tympanus.net/codrops/2025/02/26/webgpu-fluid-simulations-high-performance-real-time-rendering/ |
| TypeGPU 자체 성능 수치 | 공식 문서에 Blender 대비 또는 네이티브 대비 벤치마크 없음 | [확인: 없음] | https://docs.swmansion.com/TypeGPU/ |
| hwaro 현재 compute 지원 | 2026-12-15 메인 코드 확인: `stage3/src` 전체에 wgpu `ComputePipeline`/compute pass/op 없음. `glb.rs`의 CPU 변형 함수 `compute_deform`만 있음(엔진은 렌더 파이프라인만) | [확인] | 로컬 `stage3/src/*.rs` grep |

### (c) WebGPU 아키텍처 제약 — 1차 스펙 대조 [확인]
| 제약 | 스펙 원문 | 출처 |
|---|---|---|
| f32 원자성 없음 | WGSL: `atomic<T>` — "T must be either u32 or i32". atomic 빌트인도 "Unless otherwise specified, T must be either u32 or i32" (f32 atomic 없음; vec2<u32> 확장만 존재) | https://www.w3.org/TR/WGSL/ (W3C CRD 2026-11-28) §6.2.8, §17.8 |
| Storage buffer 기본 한도 | 기본 `maxStorageBufferBindingSize` = 134,217,728 bytes(128 MiB), `maxBufferSize` = 268,435,456 bytes(256 MiB), `maxComputeWorkgroupsPerDimension` = 65535. requestDevice requiredLimits로 상향 요청 가능(어댑터 한도 내) | https://www.w3.org/TR/webgpu/ (W3C CRD 2026-11-16) §3.6.2 |
| 비동기 readback | 버퍼→CPU 읽기는 `GPUBuffer.mapAsync()` Promise 기반(동기 readback API 없음) | https://www.w3.org/TR/webgpu/ |
| wgpu(Rust) compute | `wgpu::ComputePipeline` 존재 (wgpu 31.0.1) — hwaro가 WGSL compute를 쓸 수 있는 API 경로 | https://docs.rs/wgpu/latest/wgpu/struct.ComputePipeline.html |

**판정**: "항상/훨씬 빠르다"는 **성립하지 않는다. 조건부다.**
- GPU 병렬 입자/격자 연산으로 실시간 상호작용이 가능하다는 연구 사례는 있다([확인], arXiv 초록).
- 그러나 (1) f32 atomic 부재로 SPH/MPM의 그리드 누적(P2G)은 정수 스케일링 등 우회가 필요하고, (2) 기본 128MiB storage buffer 한도가 입자·격자 수 상한을 만들고, (3) 결과를 glTF morph/버텍스 애니메이션으로 굽는 단계에는 비동기 readback 비용이 붙고, (4) 수치 안정성(CFL, PBD 수렴)·구현 난이도는 해상도·구현 품질에 의존한다. 논문 성능은 "Blender 대비"가 아니라 "WebGL 대비"다.
- Blender는 CPU라도 검증된 솔버·GUI·캐시를 제공한다. 비교의 기준(실시간 인터랙션 vs 오프라인 베이크 품질)이 다르다.

---

## 3. 우리 스택(Rust wgpu hwaro) 관점 옵션 비교

| 옵션 | 장점 | 단점 | 적합성 |
|---|---|---|---|
| ① Blender CPU 베이크(현행) | 검증된 솔버, GUI·캐시, glTF/USD 내보내기 | CPU 전용([확인]), M1 8GB에서 고해상도 액체는 느림·메모리 부담, 파이프라인 외부 의존 | 액체·천 샷이 꼭 필요할 때만 |
| ② hwaro 내 WGSL compute (wgpu ComputePipeline) | Rust 스택 통합, GPU 데이터가 GPU에 머묾, 렌더 패스와 직접 interop, 의존성 최소 | 직접 작성(수치 안정성·f32 atomic 우회·한도 관리), 개발 시간 큼. hwaro에는 현재 compute op/pipeline 없음(2026-12-15 코드 확인) | 짧은 절차적 효과(눈·스카프 흔들림)에 과함 |
| ③ Rust CPU 사전계산 → glTF vertex/morph 애니메이션 또는 씬 JS keyframe 굽기 | 결정적·재현 쉬움, 데이터가 기존 hwaro 로더 경로로 들어옴, 디버깅 쉬움, 20~24초 단편 규모엔 충분 | 고해상도 유체는 부적합, 생성 데이터 크기 | **겨울 오프닝 규모에 가장 현실적** |
| ④ TypeGPU(TS) 도입 | compute 문서·타입 안전 버퍼, WGSL 생성 | Rust 스택 밖 별도 JS 런타임, 헤드리스 경로 추가 작업(이전 조사 참고), Blender 대체 이득이 규모상 불명확 | 채택 근거 부족 |

**Teaser 필요성**: 액체/천 시뮬레이션이 필수인 샷이 현재 기획에 없다(눈·스카프 흔들림 정도) → ②④ 도입 정당화 어려움. 스카프는 본/스킨 변형 또는 짧은 절차 클로스, 눈은 파티클/셰이더 또는 CPU 사전계산 keyframe이면 충분하다 **[추론]**.

---

## 미확인 목록
- M1 8GB에서 Mantaflow/Cloth 베이크 실측 시간·메모리(1차 수치 없음)
- AI 모드가 인용한 2차 블로그 수치: 복셀 210만/1,680만, 권장 RAM 32GB, 사용 가능 메모리 4~5GB, M1 Air 스로틀링
- arXiv 2507.11794 본문의 WebGL 대비 세부 수치·128MiB 제약 서술(초록 밖)
- Codrops WebGPU 유체 기사(403), Particles4All 등 유체 사례 1차 확인

---

## 결론

**주장 판정: 부분참.**
- "Blender 5.x의 Mantaflow·Cloth는 CPU 전용이다" → **참** [확인: 5.3 매뉴얼 + devtalk 2026-10-25].
- "TypeGPU/WebGPU로 넘기면 훨씬 빠르다" → **조건부**다. 실시간 인터랙션이 목표이고 입자/노드 수·해상도를 제한하면 GPU compute가 유리할 수 있으나, f32 atomic 부재·128MiB storage buffer 한도·비동기 readback·수치 안정성·구현 비용 때문에 오프라인 베이크 품질을 Blender 대비 "항상/훨씬" 빠르다고 일반화할 수 없다. 논문 근거도 "WebGL 대비"다.

**고쳐 쓴 표현(제안)**:
> "Blender 5.x의 Mantaflow·Cloth는 CPU 전용이라 M1 8GB에서 고해상도 베이크는 부담이 크다. 다만 GPU(WebGPU/TypeGPU)로 옮길 때의 이득은 실시간 인터랙션·제한된 입자 규모에서 조건부이며, 오프라인 품질·데이터 반출 비용·구현 난이도를 함께 따져야 한다."

**우리 프로젝트 권고**: 액체·천 시뮬레이션이 필수인 샷이 없는 20~24초 클레이/툰 오프닝에서는 ②④(WebGPU/TypeGPU 시뮬레이터 신규 도입)를 하지 말고, **③ Rust CPU 사전계산 → glTF morph/버텍스 애니메이션 또는 씬 JS keyframe**으로 스카프·눈을 굽고, 잔여 움직임은 절차 셰이더로 처리하는 것을 1순위로 제안한다. 추후 액체 샷이 기획에 추가되면 Blender CPU 베이크(①)로 저해상도 프로토타입 후 필요 시 ②를 검토한다. (결정은 메인 몫.)