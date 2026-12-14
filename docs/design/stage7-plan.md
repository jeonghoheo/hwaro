# Stage 7 설계 — glTF 재질 확장: JPEG · PBR 텍스처 슬롯 · alpha/doubleSided · 카메라 허용

- 작성일: 2026-12-14
- 기준: `main` `e2421d5` (Stage 6 하드닝), 작업 브랜치 `feat/stage7`
- 근거 조사: `docs/research/gltf-coverage.md` — Khronos 대표 GLB 10종 실프로브 결과 **0/10 통과**
  - 1차 실패 분류: metallicRoughnessTexture 4, image/jpeg 3, cameras 1, skins 1, morph 1
  - 기능 빈도(10종): PNG 7(18장), JPEG 3(9장), MR 6, normal 6, occlusion 4, emissive 4, emissiveFactor 비0 4, alphaMode 비-OPAQUE 1(MASK 3·BLEND 1), doubleSided 1, skins 1, morph 1, cameras 1, extensions/sparse/외부 URI 0
- 목표: 위 10종 중 **8/10**을 추가 코드 변경 없이 렌더한다(남는 2종: Fox=skins, AnimatedMorphCube=morph weights — 명시적 에러 유지).
- 실측 결과(2026-12-14): Khronos 10종 재프로브 **8/10** — 목표 달성. 예산 128 MiB 조정·u16 인덱스 정렬·코너 자체검사 수정 후 7종 통과 상태였고, BoomBox의 서브픽셀 문제(모델 extent 약 0.02 유닛·고정 카메라)를 프로브 하네스 자동 프레이밍(bbox center/extent 기반 fit scale, 모든 노드 렌더)으로 해소해 최종 8/10. 통과 Duck, Avocado, BoomBox, DamagedHelmet, WaterBottle, Lantern, CesiumMilkTruck, AlphaBlendModeTest; 남은 실패는 Fox(skins), AnimatedMorphCube(morph/weights) 뿐(명시적 거부, 상세 `docs/research/gltf-coverage.md`).
- 원칙: 새 기능은 **옵트인**이다. 기존 baseColorFactor/baseColorTexture(OPAQUE) 경로와 기존 스모크·baseline 산출물은 비트 단위로 변하지 않는다(`BASELINE OK (4)`, 기존 glTF 스모크 md5 유지). 새 의존성은 JPEG 디코더 1개만 추가한다.

## 1. 범위

### 포함 (S7-A~D)
- **S7-A 이미지**: 임베드 `image/jpeg` 디코드(`jpeg-decoder` crate, 새 의존성 1개). PNG 경로는 그대로. 색 공간: baseColor·emissive는 sRGB 업로드(`Rgba8UnormSrgb`), metallicRoughness·normal·occlusion은 선형 업로드(`Rgba8Unorm`). 같은 이미지라도 쓰임(sRGB/선형)이 다르면 별도 텍스처로 업로드하고 중복 제거 키는 `(image_index, sampler, srgb)`다.
- **S7-B 파서(`stage3/src/glb.rs`)**:
  - `Material` 확장: `emissive:[f32;3]`(기본 0, 각 0..1), `metallic`(기본 1, 0..1), `roughness`(기본 1, 0..1), `metallic_roughness: Option<TexUse>`, `normal: Option<TexUse>` + `normal_scale`(기본 1, 유한수), `occlusion: Option<TexUse>` + `occlusion_strength`(기본 1, 0..1), `emissive_tex: Option<TexUse>`, `alpha_mode: AlphaMode`(Opaque/Mask/Blend, 기본 Opaque), `alpha_cutoff`(기본 0.5, ≥0), `double_sided`(기본 false).
  - 모든 textureInfo(`baseColorTexture`/`metallicRoughnessTexture`/`normalTexture`/`occlusionTexture`/`emissiveTexture`)는 `texCoord` 0만 허용(그 외 명시적 에러), `index` 범위 검증, `extensions` 금지 유지.
  - `cameras` 배열은 거부하지 않고 무시한다(정책: glTF 카메라는 쓰지 않고 씬 카메라는 `hw.kit.camera`). 노드의 `camera` 필드도 이미 무시된다. 나머지 거부(`skins`·`extensionsUsed/Required`·`extensions`·morph targets·weights 애니메이션·비-TRIANGLES·sparse·외부 URI·비임베드 이미지·비균일 애니메이션 스케일)는 유지한다. 거부 메시지는 실제 지원 범위를 반영하도록 문구를 정정한다.
  - `Prim`에 재질 필드를 복사/전달한다(또는 material index). 텍스처 슬롯이 하나라도 있는 재질은 `TEXCOORD_0`가 필수다(없으면 명시적 에러). PBR 경로 재질이라도 UV가 없을 수 있는 경우(예: emissiveFactor만 비0, alpha factor만)는 0 UV 버퍼를 채워 파이프라인에 넘긴다.
  - **PBR 경로 선택 조건**: 아래 중 하나라도 있으면 새 PBR 파이프라인을 쓴다 — 추가 텍스처 슬롯(MR/normal/occlusion/emissive) 존재, `emissiveFactor` 비0, `alphaMode`가 OPAQUE 아님. `doubleSided`는 현재 엔진이 모든 파이프라인에서 `cull_mode: None`(양면 렌더)이므로 받아들이고 동작 변화 없음(문서에 명시). baseColor/factor만 있는 재질은 기존 경로 그대로(비트 동일).
- **S7-C 엔진(`stage3/src/engine.rs`)**:
  - `decode_png` 옆에 `decode_jpeg`(jpeg-decoder, RGB/Luma→RGBA8) 추가, `decode_image(mime, bytes, name)` 디스패치. 크기 상한 `TEX_MAX_PX` 동일. 디코드 실패·상한 초과는 잡 에러.
  - `load_glb_op`: 재질별로 필요한 모든 텍스처를 **상태 변경 전에** 디코드·예산 합산 검증 후 업로드한다. 예산은 `TEXTURE_CAP_BYTES`(128 MiB, 2048×2048 RGBA 4~5장+밉체인 수용)/밉체인 계산 그대로, 모든 슬롯 텍스처를 합산한다. 기존 `TEXTURE label=... mip_levels=... format=... bytes=... level0=...` 로그 형식 유지(선형 텍스처는 `format=Rgba8Unorm`). 누락 슬롯은 전역 1×1 대체 텍스처 사용(흰색: base/MR/occlusion/emissive, 평탄 노멀 `(128,128,255)`; 장치 상수 16바이트라 예산 비과금, 문서화).
  - `hw.kit.gltf` 프렐루드: `load_glb_op`가 Mesh의 material/tex/pbr 상태를 직접 설정하도록 하고 프렐루드의 `__hw.material` 호출은 제거한다(노드 반환 필드 color/texture는 호환 유지). 사용자가 `hw.kit.material`을 직접 호출하면 그 mesh의 `pbr`을 해제하고 기존 경로로 덮어쓴다.
  - 새 `bgl_pbr`(group 1): bindings 0..9 = [base sampler, base tex, mr sampler, mr tex, normal sampler, normal tex, occlusion sampler, occlusion tex, emissive sampler, emissive tex]. shadow map은 group 2(`@group(2) @binding(0/1)` 비교 샘플러/텍스처). group 0은 기존 uniform(`bgl3`).
  - `U` 꼬리에 3개 vec4 추가(기존 오프셋 그대로, `UNIFORM_BYTES` 288→336, `slot_align` 512 유지): `pbr0=(metallic, roughness, occlusion_strength, alpha_cutoff)`, `pbr1=(emissive.r, emissive.g, emissive.b, normal_scale)`, `pbr2=(alpha_mode_code, base_alpha_factor, 0, 0)`. 기존 파이프라인은 tail을 읽지 않으며 기존 mesh는 0을 쓴다.
  - 새 WGSL 엔트리: `vs3p`(pos/normal/uv), `fs3p`(shadow 없음), `fs3p_shadow`(group2 shadow 사용). 셰이딩(근사 PBR, 문서화):
    - `base = baseColorFactor.rgb * baseTex.rgb` (baseTex는 sRGB 업로드 → GPU가 선형화), `alpha = baseColorFactor.a * baseTex.a`
    - MASK: `alpha < alpha_cutoff`면 `discard`; BLEND는 알파 블렌딩 출력, OPAQUE는 알파 1.
    - `mr = mrTex`; `roughness = clamp(roughnessFactor * mr.g, 0,1)`, `metallic = clamp(metallicFactor * mr.b, 0,1)`.
    - normal map: 파생 TBN(월드 위치/UV의 화면 미분 `dpdx`/`dpdy`)으로 `nm = normalTex.rgb*2-1`, `nm.xy *= normal_scale`, 정규화. UV 미분 퇴화(`|det| < 1e-12`)면 원래 노멀 사용.
    - occlusion: `occ = mix(1.0, occTex.r, occlusion_strength)`.
    - emissive: `em = emissiveFactor * emissiveTex.rgb`.
    - `L=normalize(light.dir)`, `d=max(dot(n,L),0)`, `vis`(shadow 없으면 1), `k = light.ambient*occ + (1-light.ambient)*d*light.intensity*vis`
    - diffuse `= base*(1-metallic)*light.rgb*k`
    - `V=normalize(eye-wpos)`, `H=normalize(L+V)`, `shin=128+(4-128)*roughness`, `spec_amt=(1-light.ambient)*max(dot(n,H),0)^shin*(1-roughness)*light.intensity*vis`, `F0=mix(vec3(0.04), base, metallic)`, spec `= light.rgb*F0*spec_amt`
    - `rgb = diffuse + spec + em`; 반환 알파는 BLEND면 `alpha`, 그 외 1.0.
  - 파이프라인 변형은 헬퍼 팩토리로 생성: (target Rgba8Unorm / Rgba16Float HDR) × (shadow 유무) × (opaque/mask vs blend). 실제 구현은 PBR 파이프라인 8종(`pipeline3d_pbr`, `pipeline3d_pbr_shadow`, `pipeline3d_pbr_hdr`, `pipeline3d_pbr_shadow_hdr`, `pipeline3d_pbr_blend`, `pipeline3d_pbr_shadow_blend`, `pipeline3d_pbr_hdr_blend`, `pipeline3d_pbr_shadow_hdr_blend`)이다. blend는 `BlendState::ALPHA_BLENDING`, `depth_write_enabled=false`, `depth_compare=LessEqual`. 컬링 없음 유지.
  - 컬러 패스: 불투명(기존 + PBR opaque/mask) 드로우 후 PBR blend 드로우를 뒤에 수행(같은 렌더패스 안 2바퀴). blend는 깊이 쓰기 없음, 정렬 없음(glTF primitive 순서) — 문서화. shadow 깊이 패스는 비-OPAQUE PBR mesh를 제외한다.
  - 자체검사: `expected_center`에서 `mesh.pbr.is_some()`을 sampled(커버리지 검사)로 취급. PBR alpha(MASK/BLEND)가 프레임에 있으면 중앙·코너 자체검사를 모두 완화하고 `PBR_ALPHA_WAIVER` 로그를 캔버스당 1회 남긴다(알파로 컷아웃/혼합된 픽셀은 분석적 추적으로 예측할 수 없으며, 정확한 픽셀은 새 스모크가 검증).
  - 로그: 기존 `GLTF path=...` 필드 순서/내용 불변. PBR 재질이 있으면 추가로 실제 형식 `GLTF_PBR path=<path> prims=<n> pbr_prims=<n> jpeg_images=<n> textures=<n>` 를 1줄 남긴다(`textures`는 업로드된 텍스처 수, 예: `GLTF_PBR path=... prims=1 pbr_prims=1 jpeg_images=0 textures=3`).
- **S7-D 픽스처·스모크·문서**:
  - `stage3/tools/make_gltf_fixtures.py`: 기존 음성 9종 중 이제 지원되는 3종(JPEG mime·alphaMode BLEND·normalTexture)을 새 음성 3종(`neg_webp_mime.glb` image/webp, `neg_alpha_invalid.glb` alphaMode INVALID, `neg_texcoord1.glb` normalTexture texCoord 1)으로 교체해 음성 9종 유지. 새 authored 픽스처 8종: `gltf_jpeg.glb`(임베드 JPEG baseColor), `gltf_camera.glb`(cameras 배열 포함), `gltf_alpha_mask.glb`(MASK), `gltf_alpha_blend.glb`(BLEND·doubleSided), `gltf_pbr_mr.glb`(metallicRoughness PNG), `gltf_pbr_occlusion.glb`(occlusion PNG), `gltf_pbr_emissive.glb`(emissive PNG+emissiveFactor), `gltf_pbr_normal.glb`(normal PNG) — 모두 작은 합성 데이터.
  - 새 `stage3/scenes/gltf7_scene.js` + `stage3/smoke_gltf7.sh`: 2회 렌더 전 프레임 md5 일치, ffprobe 프레임 수, 다음을 수치로 검증:
    1) JPEG baseColor 픽셀(손실 허용오차 내 색)·`TEXTURE format=Rgba8UnormSrgb`
    2) PBR: MR 텍스처가 roughness/metallic을 바꿈(대조 픽셀/로그), occlusion이 ambient를 줄임, emissive가 광원과 무관하게 더해짐, normal map이 flat 대비 픽셀을 바꿈(기울인 노멀)
    3) MASK 컷아웃(투명 절반=clear, 불투명 절반=표면), BLEND 알파 0.5가 clear와 표면의 혼합으로 나옴(공식 허용오차)
    4) cameras 픽스처 로드·렌더 성공, `GLTF_PBR`/`TEXTURE format=Rgba8Unorm` 로그
    5) 새 음성(WebP·잘못된 alphaMode·texCoord 1)과 기존 유지 음성(skins·morph·비균일 스케일·예산 초과) 명시적 실패
    6) `cargo test --release` 단위 테스트: 새 파서 수용/거부, PBR 경로 선택, texCoord 검증.
  - `smoke_gltfext.sh`의 음성 목록·기대 수를 새 서브셋에 맞게 갱신(17프레임·md5 유지). 기존 스모크 8종 + `regress.sh` 그대로 통과.
  - 구현 후 `python3 stage3/tools/gltf_coverage_probe.py` 재실행 → 결과(목표 8/10)를 `docs/research/gltf-coverage.md`에 "Stage 7 적용 후 재측정" 절로 추가.
  - `README.md`·`stage3/README.md`·`AGENTS.md` 상태, 의존 라이선스(jpeg-decoder), 한계(PBR 근사·alpha 정렬 없음·항상 양면·카메라 무시·skins/morph 미지원) 갱신. `docs/review/stage7.md`는 검수 후 작성.

### 비범위 (Stage 8 이후 후보, 명시적 에러 유지)
- skins(JOINTS_0/WEIGHTS_0, 스키닝 행렬), morph targets/weights 애니메이션(SCALAR·MORPH), 카메라 사용(glTF 카메라로 렌더), 확장(KHR_materials_*, Draco/meshopt, KTX2/WebP), 외부 URI, sparse accessor, 비-TRIANGLES primitive, TEXCOORD_1+, 진짜 metallic-roughness BRDF/IBL/다중광원.

## 2. 단계·검증 계획
1. **G2 설계**: 본 문서. 범위·합격 기준 확정.
2. **G3 구현(worker 1, 순차)**: S7-A/B 파서·단위테스트 → S7-C 엔진 → S7-D 픽스처·스모크·문서. 기존 스모크가 깨지면 즉시 수정(옵트인 원칙).
3. **G4 검증(메인 실측)**: `cargo build --release --bins --examples`, `cargo test --release`, 새 `smoke_gltf7.sh`, `smoke_gltfext.sh`, `smoke_gltf.sh`, `smoke_gltfhard.sh`, `smoke.sh`, `smoke_postfx.sh`, `smoke_texlight.sh`, `smoke_multitex.sh`, `smoke_scenefinish.sh`, `regress.sh`(`BASELINE OK (4)`), `tear/run.sh --node`, `gltf_coverage_probe.py` 재측정(8/10 기대). 실행 로그는 `stage3/run/`에 보존.
4. **검수(reviewer, 최대 2패스, 패스당 7건)**: delta만. 1차 지적 → 국소 수정 → 재검수 1회. 기록 `docs/review/stage7.md`.
5. **문서·기억 갱신** 후 커밋·머지·푸시·공개는 항목 2·3과 함께 마무리.

## 3. 위험과 완화
- 파이프라인 변형 증가(8개)로 engine.rs가 커진다 → 헬퍼 팩토리 1개로 생성하고, 기존 파이프라인은 손대지 않는다.
- WGSL 컴파일 오류·uniform 정렬 오류 → `UNIFORM_BYTES=336`(16바이트 배수), 기존 오프셋 0..288 유지, 컴파일 로그로 확인.
- 기존 스모크 로그 파싱과 충돌 → 기존 `TEXTURE`/`GLTF` 줄 형식 불변, 새 `GLTF_PBR` 줄 추가만.
- JPEG 디코더 의존성 → 순수 Rust 1개, Cargo.lock 갱신, 라이선스(MIT/Apache-2.0) README 명시.
- alpha/doubleSided 근사(정렬 없음, 항상 양면) → 문서에 명시하고 스모크는 고정 합성 장면으로 검증.
