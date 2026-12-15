# Khronos glTF 표본 커버리지 조사 (hwarod Stage 6 하드닝 기준)

- 기준일: 2026-12-14
- 대상: 브랜치 `feat/stage7`, 기준 커밋 `e2421d5` (Stage 6 하드닝)
- 출처: KhronosGroup/glTF-Sample-Assets — https://github.com/KhronosGroup/glTF-Sample-Assets
  - 파일 URL 패턴: `https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/<Name>/glTF-Binary/<Name>.glb`
  - 조회 시 `main` 커밋 SHA: `6927e3f720516e33929f0361d564a2c075f4b3d2` (commit date `2026-12-14T17:15:32Z`, GitHub API `commits/main` 응답)
  - 10종 모두 원래 이름의 `glTF-Binary` 경로에서 성공적으로 내려받음(대체 표본 없음).
- 저장 위치: 다운로드 GLB는 ignored 경로 `stage3/run/gltf_probe/samples/`에만 둠(저장소에 GLB 추가 없음).
- 측정 산출물(ignored): `stage3/run/gltf_probe/coverage.json`, `stage3/run/gltf_probe/probe.log`, `stage3/run/gltf_probe/daemon.log`
- 반복 스크립트: `stage3/tools/gltf_coverage_probe.py` (Python 표준 라이브러리만 사용, 새 의존성 0)

## 결과 요약 (Stage 6 기준 초기 프로브, 0/10)

- 초기 기준(Stage 6) 통과: **0 / 10** (`render_ok` 0, `job.status=failed` 10). 모두 GLB 로드 단계에서 실패해 렌더 프레임/MP4(`frame_0000.png`, `result.json`)은 생성되지 않음.
- 초기 프로브 씬: `hw.canvas(160,120)` + `hw.kit.gltf("run/gltf_probe/samples/<Name>.glb")` + 첫 노드 `hw.kit.draw`(고정 카메라) + `hw.renderFramePng` 1프레임. Stage 7 최종 재측정에서는 아래에 적은 대로 프로브 씬을 자동 프레이밍·전체 노드 렌더로 바꿨다. 초기 0/10은 모두 GLB 로드 단계 거부라 씬 차이와 무관하게 비교 유효하다. 독립 데몬 `hwarod daemon --root stage3/run/gltf_probe/daemon --sock stage3/run/gltf_probe/daemon/hwaro.sock`에서 실행 후 `shutdown`으로 종료하고 소켓 제거.
- 기존 `BoxTextured`·`BoxAnimated`는 이번 10종 표본에서 제외했으며 이 스크립트로 재측정하지 않음(미확인). 참고용 스모크는 기존 `stage3/smoke_gltfhard.sh` 소관.

### 표본 표

정확한 1차 에러는 잡 `error` 문자열에서 `Error: ` 뒤부터 첫 `\n`(기록상 리터럴 `\n`) 앞까지의 원문이다. 전체 `psychoscript failed: Diagnostic {...}` 원문은 `coverage.json`과 `probe.log`에 그대로 보존했다(문자열 안의 `\"`는 기록된 그대로).

| 이름 | 바이트 | md5 | 핵심 기능(실제 JSON에서 추출) | 렌더 성공 | 정확한 1차 에러 |
|---|---:|---|---|---|---|
| Duck | 120484 | `cf6b1c5e0b67500c2719e8c47b0e0493` | PNG 1(1텍스처), baseColor만, OPAQUE, prim1, node3, **camera 1** | 실패 | `hw: glb uses cameras (cameras), which is not supported (meshes, nodes and baseColorFactor only)` |
| Avocado | 8110040 | `f9958ebccf51e9f989438b40fe59f7b8` | PNG 3(3텍스처), baseColor+**metallicRoughness+normal**, OPAQUE, prim1, node1, TANGENT | 실패 | `hw: glb material 0 uses metallicRoughnessTexture, which is not supported` |
| BoomBox | 10614184 | `0cdbc12f60369c96709a883b849d7967` | PNG 4(4텍스처), baseColor+M+R+normal+occlusion+emissive, **emissiveFactor 비0**, OPAQUE, prim1 | 실패 | `hw: glb material 0 uses metallicRoughnessTexture, which is not supported` |
| DamagedHelmet | 3773916 | `a3af6ad5a8329f22ba08b7f16e4a97d8` | **JPEG 5**(5텍스처), baseColor+M+R+normal+occlusion+emissive, emissiveFactor 비0, OPAQUE, prim1 | 실패 | `hw: glb image 0 uses mimeType \"image/jpeg\", only embedded PNG (image/png) is supported` |
| WaterBottle | 8966700 | `780be3b0af2661898f76b1d94c28a789` | PNG 4(4텍스처), baseColor+M+R+normal+occlusion+emissive, emissiveFactor 비0, OPAQUE, prim1, TANGENT | 실패 | `hw: glb material 0 uses metallicRoughnessTexture, which is not supported` |
| Lantern | 9564264 | `36abbe95193637146a2833f4ae230028` | PNG 4(4텍스처), baseColor+M+R+normal+emissive, emissiveFactor 비0, OPAQUE, prim3, node4, TANGENT | 실패 | `hw: glb material 0 uses metallicRoughnessTexture, which is not supported` |
| CesiumMilkTruck | 369980 | `ec09786027c1d9e8f65cccdf46ac3d55` | **JPEG 1**(텍스처 2), baseColor(재료2개), OPAQUE, prim4, mat4, node6, **animation 1**(2채널) | 실패 | `hw: glb image 0 uses mimeType \"image/jpeg\", only embedded PNG (image/png) is supported` |
| Fox | 162852 | `bb9a8a062c578f4e7531a979ab7d922d` | PNG 1(1텍스처), baseColor, OPAQUE, prim1, node26, **skin 1**, **animation 3**(63채널, JOINTS_0/WEIGHTS_0) | 실패 | `hw: glb uses skins (skins), which is not supported (meshes, nodes and baseColorFactor only)` |
| AnimatedMorphCube | 6752 | `cda57d089dd133531b8f24654d39d5ce` | 이미지 0, 텍스처 0, baseColor factor만, OPAQUE, prim1, **morph target 2**(1 primitive), **animation 1**(weights 1채널, SCALAR 출력) | 실패 | `hw: glb animation 0 sampler 0 output accessor 11 has type \"SCALAR\", expected VEC3 or VEC4` |
| AlphaBlendModeTest | 2978812 | `0b1343b24d518e55875893898e6a5cc6` | **JPEG 3 + PNG 1**(4텍스처), mat6(baseColor 6, M+R/normal/occlusion 각1), **alphaMode MASK 3·BLEND 1·OPAQUE 2**, **doubleSided 5**, prim9, node9, TANGENT | 실패 | `hw: glb image 0 uses mimeType \"image/jpeg\", only embedded PNG (image/png) is supported` |

### 표본별 특징 상세 (실측)

| 이름 | images(mime) | textures | materials | texture 슬롯(재료 수) | alphaMode | doubleSided | extensions Used/Req | skins | anims | morph targets | cameras | prims | sparse | external URI |
|---|---|---:|---:|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Duck | 1 (png 1) | 1 | 1 | baseColor 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| Avocado | 3 (png 3) | 3 | 1 | baseColor 1, MR 1, normal 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| BoomBox | 4 (png 4) | 4 | 1 | baseColor 1, MR 1, normal 1, occlusion 1, emissive 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| DamagedHelmet | 5 (jpeg 5) | 5 | 1 | baseColor 1, MR 1, normal 1, occlusion 1, emissive 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| WaterBottle | 4 (png 4) | 4 | 1 | baseColor 1, MR 1, normal 1, occlusion 1, emissive 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Lantern | 4 (png 4) | 4 | 1 | baseColor 1, MR 1, normal 1, emissive 1 | OPAQUE 1 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| CesiumMilkTruck | 1 (jpeg 1) | 2 | 4 | baseColor 2 | OPAQUE 4 | 0 | 0 / 0 | 0 | 1 | 0 | 0 | 4 | 0 | 0 |
| Fox | 1 (png 1) | 1 | 1 | baseColor 1 | OPAQUE 1 | 0 | 0 / 0 | 1 | 3 | 0 | 0 | 1 | 0 | 0 |
| AnimatedMorphCube | 0 | 0 | 1 | 없음 | OPAQUE 1 | 0 | 0 / 0 | 0 | 1 | 2 (1 prim) | 0 | 1 | 0 | 0 |
| AlphaBlendModeTest | 4 (jpeg 3, png 1) | 4 | 6 | baseColor 6, MR 1, normal 1, occlusion 1 | OPAQUE 2, MASK 3, BLEND 1 | 5 | 0 / 0 | 0 | 0 | 0 | 0 | 9 | 0 | 0 |

(모든 primitive mode는 4=`TRIANGLES`; 비삼각형 primitive 0종.)

## 기능 축별 빈도 (표본 10종 기준)

| 기능 축 | 표본 수 | 비고(실측) |
|---|---:|---|
| 이미지 mimeType `image/png` | 7 | 총 18장 |
| 이미지 mimeType `image/jpeg` | 3 | 총 9장 (DamagedHelmet 5, CesiumMilkTruck 1, AlphaBlendModeTest 3) |
| 텍스처 보유(이미지>0) | 9 | AnimatedMorphCube만 이미지 0 |
| baseColorTexture 슬롯 | 9 | 재료 참조 합계 15 |
| metallicRoughnessTexture 슬롯 | 6 | 재료 참조 합계 6 |
| normalTexture 슬롯 | 6 | 재료 참조 합계 6 |
| occlusionTexture 슬롯 | 4 | 재료 참조 합계 4 |
| emissiveTexture 슬롯 | 4 | 재료 참조 합계 4 |
| emissiveFactor 비0 재료 | 4 | BoomBox, DamagedHelmet, WaterBottle, Lantern |
| alphaMode 비-OPAQUE | 1 | AlphaBlendModeTest (MASK 3재료·BLEND 1재료, 같은 표본) |
| doubleSided 재료 | 1 | AlphaBlendModeTest (5재료) |
| extensionsUsed / extensionsRequired | 0 / 0 | 확장 미사용 표본만 존재 |
| skins | 1 | Fox |
| animations | 3 | CesiumMilkTruck 1(2채널), Fox 3(63채널), AnimatedMorphCube 1(weights 1채널) |
| morph targets | 1 | AnimatedMorphCube (primitive 1개에 target 2개) |
| cameras | 1 | Duck |
| sparse accessors | 0 | 해당 없음 |
| 외부 URI(buffer/image) | 0 | 모두 GLB 내장 |
| primitive 수 합계 | 23 | 표본별 1~9 |

## 실패 분류 (1차 에러 기준, 10/10 실패)

| 1차 실패 분류 | 표본 수 | 표본 | 에러 핵심 |
|---|---:|---|---|
| metallicRoughness 텍스처 미지원 | 4 | Avocado, BoomBox, WaterBottle, Lantern | `hw: glb material 0 uses metallicRoughnessTexture, which is not supported` |
| JPEG 이미지 미지원 | 3 | DamagedHelmet, CesiumMilkTruck, AlphaBlendModeTest | `hw: glb image 0 uses mimeType \"image/jpeg\", only embedded PNG (image/png) is supported` |
| cameras 미지원 | 1 | Duck | `hw: glb uses cameras (cameras), which is not supported (meshes, nodes and baseColorFactor only)` |
| skins 미지원 | 1 | Fox | `hw: glb uses skins (skins), which is not supported (meshes, nodes and baseColorFactor only)` |
| morph targets/weights(애니메이션 SCALAR 출력) 미지원 | 1 | AnimatedMorphCube | `hw: glb animation 0 sampler 0 output accessor 11 has type \"SCALAR\", expected VEC3 or VEC4` |

주의: 첫 거부에서 즉시 실패하므로 각 표본의 2차·3차 차단 요인은 이번 프로브에서 측정되지 않음(미확인). 예를 들어 metallicRoughness로 실패한 4종은 특징 표에서 보듯 normal/occlusion/emissive 슬롯과 emissiveFactor 비0도 함께 보유한다(실제 이후 에러 문자열은 미측정).

## Stage 7 우선순위 후보 (근거: 빈도·구현 난이도·효과)

측정 수치만 근거로 한 후보이며 최종 범위는 메인 에이전트가 결정한다.

1. **PBR 텍스처 슬롯 수용/렌더링 (metallicRoughness·normal·occlusion·emissive + emissiveFactor)**
   - 빈도: metallicRoughness 6/10, normal 6/10, occlusion 4/10, emissive 4/10, emissiveFactor 비0 4/10 표본. 1차 실패만으로 4/10 표본을 막음.
   - 난이도: 중~상. PNG 디코드/샘플러 경로는 이미 있어 슬롯 파싱·텍스처 업로드는 재사용 가능하지만, metallic-roughness PBR 셰이딩·정밀도 검증은 추가 작업.
   - 효과: PNG 기반 4종(Avocado, BoomBox, WaterBottle, Lantern)의 첫 차단을 해제하는 직접 효과. 단 후속 슬롯들도 함께 처리해야 완주 가능.
2. **JPEG 이미지 디코드 지원**
   - 빈도: 이미지 기준 9/27장, 표본 3/10(DamagedHelmet, CesiumMilkTruck, AlphaBlendModeTest). 1차 실패 3/10.
   - 난이도: 중(디코더 선택·의존성/크기·sRGB·메모리 예산 검증 필요). 현재 PNG 전용 경로와 동일한 업로드/캐시 규칙에 태워야 함.
   - 효과: DamagedHelmet(교과서적 PBR 표본), CesiumMilkTruck(애니메이션 동반), AlphaBlendModeTest(alpha/doubleSided)의 문을 열음. 단 이들의 다른 차단(예: metallicRoughness, MASK/BLEND)도 후속 필요.
3. **cameras 거부 해제(카메라 정의 파싱/무시 정책 명시)**
   - 빈도: 1/10(Duck). 1차 실패 1/10.
   - 난이도: 하~중(카메라 데이터를 거부하지 않고 씬 카메라는 기존 hw.kit.camera를 유지하는 정책이면 파싱 최소; 정책 결정 필요).
   - 효과: 대표 입문 모델 Duck(120KB, PNG baseColor 1장, prim1)의 차단 해제 가능성이 높음. 빈도는 낮지만 비용 대비 효과가 큼.
4. **alphaMode(MASK/BLEND) + doubleSided 렌더링**
   - 빈도: 1/10(AlphaBlendModeTest; MASK 재료3·BLEND 재료1·doubleSided 재료5). 현재 이 표본은 JPEG로 먼저 실패.
   - 난이도: 중(알파 컷오프/블렌딩 정렬·파이프라인 상태, doubleSided 컬링).
   - 효과: 투명/양면 재료 정확도. 이 표본 집합에서는 빈도 1이고 JPEG 선행 차단이라 단독 우선순위는 낮음.
5. **skins / morph targets / morph weight 애니메이션**
   - 빈도: skins 1/10(Fox, animation 3), morph 1/10(AnimatedMorphCube, target 2·weights 채널1).
   - 난이도: 상(스키닝 행렬·JOINTS_0/WEIGHTS_0·몰프 가중치·애니메이션 weights 경로).
   - 효과: 리깅/몰프 자산 커버리지 확대. 현재 10종에서는 각 1종이라 후순위 후보.
6. **확장·sparse accessor·외부 URI·비삼각형 primitive**
   - 빈도: 모두 0/10. 이번 표본 근거만으로는 우선순위 낮음(추가 표본 조사 없이는 수요 미확인).

## 재현 방법

```sh
# 저장소 루트에서 (기본: 캐시 재사용, cargo build --release --bins --examples, 데몬 기동/종료까지 스크립트가 직접 처리)
python3 stage3/tools/gltf_coverage_probe.py

# 캐시를 무시하고 10종 재다운로드
python3 stage3/tools/gltf_coverage_probe.py --download

# 빌드 생략(이미 release 바이너리 존재 시)
python3 stage3/tools/gltf_coverage_probe.py --no-build
```

스크립트는 `stage3/run/gltf_probe/coverage.json`, `stage3/run/gltf_probe/probe.log`, `stage3/run/gltf_probe/daemon.log`를 갱신하고 요약 JSON을 stdout에 출력한다.

## Stage 7 적용 후 재측정 (2026-12-14)

- 대상: `feat/stage7` Stage 7 구현(JPEG·PBR 텍스처 슬롯·alpha MASK/BLEND·카메라 허용) 후, **같은 표본 10종**(위 표와 동일 md5)을 같은 프로브로 재실행.
- 재실행 명령: `python3 stage3/tools/gltf_coverage_probe.py` (캐시 사용, 빌드 포함). 최종 로그는 ignored 경로 `stage3/run/gltf_probe/coverage.json`, `stage3/run/gltf_probe/probe.log`, `stage3/run/gltf_probe/daemon.log`에 보존했다(실행 stdout은 `stage3/run/gltf_probe_run.log`).
- **프로브 씬 변경 주의**: 최종 프로브는 모델 자동 프레이밍과 전체 노드 렌더로 바꿨다. Python이 GLB JSON의 모든 mesh primitive POSITION accessor min/max를 합쳐 bbox center/extent를 계산하고, `fit_scale = 1.6 / max(max_extent, 1e-6)`을 장면에 주입한다. 카메라는 `fov=50`, `lookAt=center*S`, `pos=center*S+[0,0,3.2]`이고 `model.nodes`의 모든 노드를 `pos=n.pos*S`, `scale=n.scale*S`로 그린다(노드 순서 유지). `PROBE_MODEL` 로그에 `fit_scale=... center=... nodes_drawn=...`를 남긴다. 초기 0/10은 전부 로드 단계 실패였으므로 씬 변경과 무관하게 비교 유효하다.

### 수정 경과 (중간 결과 → 최종)

1. **1차 재측정(수정 전): 2 / 10** — Duck, Avocado만 통과. 실패 8종의 원인은 다음과 같았다.
   - 텍스처 예산 경계 4종(BoomBox, DamagedHelmet, WaterBottle, Lantern): 2048×2048 RGBA 4장 = 64 MiB(`67108864` bytes) + 캔버스 보유분이 64 MiB cap을 초과(DamagedHelmet은 5장 = `83886080` bytes).
   - CesiumMilkTruck: `PROBE_PIXEL_SELF_CHECK failed center=8,10,15 expected=8,10,15 corner=22,22,22` — 모델 기하가 (0,0) 코너 픽셀을 덮는데 엔진 자체검사가 코너를 항상 clear로 가정했다.
   - AlphaBlendModeTest: `status=running`으로 60초 초과, `daemon.log`에 `Queue::write_buffer ... Copy size 18 does not respect COPY_BUFFER_ALIGNMENT` wgpu 검증 panic(인덱스 3개 × u16 = 6/18바이트).
   - Fox(skins), AnimatedMorphCube(morph targets/weights SCALAR 출력): Stage 7 범위 밖 명시적 거부.
2. **적용 수정**:
   - 텍스처 예산 `TEXTURE_CAP_BYTES`를 64 MiB → **128 MiB**(`134217728` bytes)로 조정했다(2048×2048 RGBA 4장=64 MiB, 5장+밉체인 최대 ≈106.6 MiB 수용). 음성 픽스처 `neg_texture_budget.glb`는 4096×4096 임베드 PNG 2장(합산 `134217728` bytes + 캔버스 > 128 MiB)으로 갱신했다.
   - `load_glb_op`(및 동일 경로 `geometry_op`)에서 u16/u32 인덱스 버퍼를 4바이트 배수로 0 패딩해 `create_buffer` 크기와 `write_buffer` 크기를 맞췄다(`index_count`는 원래 값 유지).
   - 코너 픽셀 자체검사를 일반화했다: `Camera`에 basis(right/up/tan_half_fov/aspect)를 저장하고 `expected_center`를 임의 픽셀 광선으로 확장(center는 기존 cam.fwd 유지). 코너 광선이 아무 draw도 맞히지 않으면 기존처럼 clear를 요구하고, 맞힌 경우 sampled/PBR·shadow·alpha waiver·non-sampled interior 여부에 따라 커버리지 또는 해석 색을 검사한다.
3. **2차 재측정: 7 / 10 통과** — 위 수정으로 DamagedHelmet, WaterBottle, Lantern, CesiumMilkTruck, AlphaBlendModeTest가 추가 통과. 남은 실패는 BoomBox(`PROBE_PIXEL_SELF_CHECK failed center=8,10,15 expected=242,242,242 corner=8,10,15`), Fox(skins), AnimatedMorphCube(morph/weights).
4. **BoomBox 원인 진단과 프로브 하네스 개선**: BoomBox POSITION bbox extent는 약 `0.0202` 유닛(약 2cm)이라 고정 카메라 z=3.2(fov 50)에서는 화면 투영 크기가 0.1px 미만(서브픽셀)이었다. 분석적 center 광선은 모델을 맞히지만 래스터 픽셀은 clear로 읽혀 자체검사가 실패한 것이고, 엔진 결함이 아니라 프로브 하네스의 고정 카메라 문제다. 위 자동 프레이밍(전체 bbox center/extent·fit_scale·모든 노드 렌더)으로 하네스를 바꿨다.
5. **최종 재측정: 8 / 10 통과** (`render_ok=8`). 통과 8종 모두 `status=done`, `result_status=done`, `frame_png_bytes>0`, MP4 생성. 남은 실패 2종은 **Fox(skins)** 와 **AnimatedMorphCube(morph targets/weights)** 로 명시적 거부를 유지한다.

### 결과 표 (표본 10종, 최종 실측)

정확한 1차 에러는 `coverage.json`의 `probe.error_core` 원문이다. 성공 표본은 1프레임 PNG·`result.json`(`status=done`)·MP4가 생성됐다.

| 이름 | 렌더 성공 | bbox max extent / fit_scale / nodes_drawn | 정확한 1차 에러 / 상태 | 실측 산출물·자체검사 |
|---|---|---|---|---|
| Duck | 성공 | 165.4784 / 0.009669 / 1 | — (`status=done`, `result_status=done`) | `frame_png_bytes=372`, `mp4_bytes=1566`; `PROBE_FRAME ok=true center=8,10,15 expected=8,10,15 corner=8,10,15` |
| Avocado | 성공 | 0.0629 / 25.438901 / 1 | — (`status=done`, `result_status=done`) | `frame_png_bytes=6570`, `mp4_bytes=2255`; `PROBE_FRAME ok=true center=111,52,9 expected=218,218,218 corner=8,10,15` |
| BoomBox | 성공 | 0.0202 / 79.394653 / 1 | — (`status=done`, `result_status=done`) | `frame_png_bytes=3617`, `mp4_bytes=2261`; `PROBE_FRAME ok=true center=1,115,214 expected=242,242,242 corner=8,10,15` |
| DamagedHelmet | 성공 | 2.0000 / 0.800000 / 1 | — (`status=done`, `result_status=done`) | `frame_png_bytes=4828`, `mp4_bytes=2184`; `PROBE_FRAME ok=true center=0,0,0 expected=189,189,189 corner=8,10,15` |
| WaterBottle | 성공 | 0.2604 / 6.143434 / 1 | — (`status=done`, `result_status=done`) | `frame_png_bytes=1710`, `mp4_bytes=1733`; `PROBE_FRAME ok=true center=0,0,0 expected=211,211,211 corner=8,10,15` |
| Lantern | 성공 | 25.6642 / 0.062344 / 3 | — (`status=done`, `result_status=done`) | `frame_png_bytes=2134`, `mp4_bytes=1936`; `PROBE_FRAME ok=true center=8,10,15 expected=8,10,15 corner=8,10,15` |
| CesiumMilkTruck | 성공 | 4.8689 / 0.328616 / 5 | — (`status=done`, `result_status=done`) | `frame_png_bytes=2014`, `mp4_bytes=1913`; `PROBE_FRAME ok=true center=8,10,15 expected=8,10,15 corner=8,10,15` |
| Fox | 실패 | 154.7199 / 0.010341 / 0(로드 거부) | `hw: glb uses skins (skins), which is not supported (supported: meshes, nodes, glTF 2.0 materials with PBR texture slots, embedded PNG/JPEG images and node TRS animations)` | `job_status=failed`, `frame_png_bytes=0`. PNG 1, baseColor, OPAQUE, prim1, node26, skin 1, animation 3(63채널, JOINTS_0/WEIGHTS_0) |
| AnimatedMorphCube | 실패 | 0.0200 / 79.999964 / 0(로드 거부) | `hw: glb animation 0 sampler 0 output accessor 11 has type "SCALAR", expected VEC3 or VEC4` | `job_status=failed`, `frame_png_bytes=0`. 이미지 0, 텍스처 0, baseColor factor만, OPAQUE, prim1, morph target 2(1 primitive), animation 1(weights 1채널, SCALAR 출력) |
| AlphaBlendModeTest | 성공 | 8.6000 / 0.186047 / 9 | — (`status=done`, `result_status=done`) | `frame_png_bytes=3783`, `mp4_bytes=2138`; `PROBE_FRAME ok=true center=156,166,14 expected=211,211,211 corner=8,10,15` |

### 성공 모델 렌더 산출물 (실측)

- 8종 모두 `status=done`, `result_status=done`, `frame_png_bytes>0`(372~6570 B), `mp4_bytes>0`(1566~2261 B).
- Duck: 텍스처 1장(PNG 512×512, `TEXTURE ... mip_levels=10 format=Rgba8UnormSrgb bytes=1398100 level0=1048576`).
- Avocado: PNG 3장(2048×2048, 각 `bytes=16777216`), `GLTF_PBR ... prims=1 pbr_prims=1 jpeg_images=0 textures=3`.
- BoomBox: PNG 4장(2048×2048, 각 `bytes=16777216`, 합 `67108864`), `GLTF_PBR ... prims=1 pbr_prims=1 jpeg_images=0 textures=4`.
- DamagedHelmet: JPEG 5장(2048×2048, 각 `bytes=16777216`, 합 `83886080`), `GLTF_PBR ... prims=1 pbr_prims=1 jpeg_images=5 textures=5`.
- WaterBottle: PNG 4장(2048×2048, 각 `bytes=16777216`), `GLTF_PBR ... prims=1 pbr_prims=1 jpeg_images=0 textures=4`.
- Lantern: PNG 4장(2048×2048, 각 `bytes=16777216`), prim 3개 모두 PBR, `GLTF_PBR ... prims=3 pbr_prims=3 jpeg_images=0 textures=4`.
- CesiumMilkTruck: JPEG 1장(2048×2048, `bytes=16777216`), animation 1(duration 1.25), drawable node 5개.
- AlphaBlendModeTest: JPEG 3 + PNG 1(텍스처 4장 합 `54525952` bytes; image3 `4194304`, image0/1/2 각 `16777216`), 9노드 렌더, `GLTF_PBR ... prims=9 pbr_prims=6 jpeg_images=3 textures=4`.

### 남은 차단과 후속 후보

1. **skins(Fox)** — Stage 7 범위 밖 명시적 에러 유지. 후속 후보: 스키닝 행렬·JOINTS_0/WEIGHTS_0.
2. **morph targets/weights(AnimatedMorphCube)** — Stage 7 범위 밖 명시적 에러 유지. 후속 후보: morph targets·weights 채널·MORPH/SCALAR 애니메이션.

목표였던 8/10은 달성했으며, 남는 실패 2종은 모두 로드 단계의 명시적 거부(엔진 셰이더/렌더 버그 아님)다.

### 근거 로그

- 최종 재측정 산출물(ignored): `stage3/run/gltf_probe/coverage.json` (summary `render_ok=8`, passed 8·failed 2, failure_classes `morph targets/weights` 1·`skins` 1), `stage3/run/gltf_probe/probe.log`, `stage3/run/gltf_probe/daemon.log`, `stage3/run/gltf_probe_run.log`
- 이전 로그 보존 경로(대상 파일이 재프로브 전 없어 미생성): `stage3/run/gltf_probe_before_stage7_coverage.json`, `stage3/run/gltf_probe_before_stage7_probe.log`

## Stage 8 적용 후 재측정 (2026-12-15)

- 대상: `feat/stage8` Stage 8 구현(CPU skins + CPU morph targets/weights) 후, 같은 표본 10종(위 표와 동일 md5)을 캐시로 재실행.
- 명령: `python3 stage3/tools/gltf_coverage_probe.py --no-build` (출력 요지: `== SUMMARY total=10 render_ok=10 failed=0`, `coverage.json` `summary.render_ok=10`, `summary.failed=[]`).
- 프로브 하네스 보정: 자동 프레이밍 fit_scale 계산에 노드 TRS 최대 스케일을 곱하도록 했다(`fit_scale = 1.6 / (max_extent * node_scale_max)`; `features.node_scale_max`, `bbox_world_max_extent` 추가). AnimatedMorphCube 노드 스케일 100이 `hw.kit.draw` 허용 범위 0..1000을 넘던 문제를 해결하며, 스케일 없는 나머지 표본의 fit_scale은 변하지 않는다. 표본/URL/md5/10종 목록은 불변.
- 결과: **10 / 10 통과** (`render_ok=10`, `failed=[]`). 신규 통과 2종:
  - Fox (`bb9a8a062c578f4e7531a979ab7d922d`): `status=done`, `result_status=done`, `frame_png_bytes=1588`, `mp4_bytes=1829`; JS 로그 `GLTF_SKIN path=run/gltf_probe/samples/Fox.glb skins=1 joints=24 skinned_prims=1 max_influences=4`; `PROBE_FRAME ok=true center=109,104,96 expected=112,112,112 corner=8,10,15`.
  - AnimatedMorphCube (`cda57d089dd133531b8f24654d39d5ce`): `status=done`, `result_status=done`, `frame_png_bytes=410`, `mp4_bytes=1671`; JS 로그 `GLTF_MORPH path=run/gltf_probe/samples/AnimatedMorphCube.glb morph_prims=1 targets=2 weight_channels=1`; `PROBE_FRAME ok=true center=128,128,128 expected=128,128,128 corner=8,10,15`.
- 이전 통과 8종(Duck, Avocado, BoomBox, DamagedHelmet, WaterBottle, Lantern, CesiumMilkTruck, AlphaBlendModeTest)도 같은 실행에서 `render_ok=true` 유지.
- 근거 로그(ignored): `stage3/run/gltf_probe/coverage.json`, `stage3/run/gltf_probe/probe.log`, `stage3/run/gltf_probe/daemon.log`. 자체 픽스처 스모크는 `bash stage3/smoke_gltf8.sh` → `GLTF8 SMOKE OK` (9프레임 2회 PNG md5 일치, 스킨/모프 픽셀·동치·결합·CUBICSPLINE·모프 노멀 lambert 셰이딩, 음성 10종 거부·데몬 생존).
