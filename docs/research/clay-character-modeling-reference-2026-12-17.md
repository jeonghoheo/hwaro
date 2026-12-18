# 클레이/비닐 인형풍 3D 캐릭터 제작 레퍼런스 — 정호 흉상 5~6차에서 얻은 재사용 가이드 (2026-12-17)

- 상태: **조사·적용 기록 — 다음 캐릭터(레나 등)에 재사용 가능.** 사용자 시각 승인 대기.
- 대상 작업: [5차 설계](../design/teaser-clay-round5.md)(정호 클레이 흉상 신규), [6차 설계](../design/teaser-clay-round6.md)(hex 주석 피드백 v4: 연지·코끝 점·콧대 선 제거, 사람 코·귀·코일 헤어·셔링 칼라)
- 기준일: 2026-12-17. 웹 출처는 실제 열람한 URL만 인용(조회일 2026-12-17), 로컬 수치는 실측, 레퍼런스 이미지는 사용자 제공 6장(개인 워크스페이스 전용·저장소 미복사)을 열람한 해석이다.
- 조사 방법: (1) researcher 웹 조사 — Blender 5.3 Manual(latest)·Blender Python API·Blender StackExchange·Wikipedia(귀 해부) (2) explore 로컬 탐색 — 현재 빌더 인벤토리 + `/opt/homebrew/bin/blender` 5.3.0 headless 인메모리 프로브 (3) 메인 레퍼런스 6장 분석·v4 적용·실측 검증.
- **한계(먼저 읽기)**: 웹 facts 중 "스타일화 적용 아이디어(how_to_apply)"는 원문 주장이 아니라 위 확인된 도구·해부 사실을 조합한 제안이다. AI 모드 응답은 출처 0건이라 인용하지 않았다. Blender Studio·Medium·ArtStation·유튜브 등 스타일화 캐릭터 튜토리얼 원문은 일부 열람 실패로 **미확인**. 로컬 프로브는 읽기 전용 인메모리 확인이며 빌드/스모크는 worker·메인이 별도 실행했다.

## 0. 한 장 요약 (다음 캐릭터 만들 때 먼저 볼 것)

1. **매끈한 캡·떡·튜브로 뭉치지 말고, 보이는 단위(락·층)가 실루엣을 만들게 한다.** 헤어는 숨은 얇은 두피 베이스 + 분리된 점토 코일 볼륨 12~16 + 표면 코일 16~24(25~40% 하이라이트) + 프린지/템플 4~6. 캡+ridge만 쌓으면 “모자/헬멧”이 된다.
2. **얼굴의 코·볼은 별도 오브젝트·색 점 대신 표면 자체를 sculpt field로 변형한다.** `head_map_dir`/`head_surface_point`에 `nose_sculpt(x,z)`를 넣고 head 해상도를 92×56 수준으로 올린다. 별도 콧대 튜브(선)·코끝 구슬·코끝 빨간 점·볼 연지 원형 패치 금지.
3. **귀는 “떡 하나”가 아니라 해부 레이어** — 귀 바닥 + 헬릭스 C자 림 + 대이각 + 이각(crus) + concha(은은한 음영) + 이주(tragus) + 귓불(lobe). 3/4 카메라에서 **양쪽 귀가 보이도록** 귀 중심을 앞·밖으로 두고(정호 v4b: x ±0.27대, y≈-0.03~-0.04) 뒤쪽만 머리에 매립.
4. **칼라는 닫힌 도넛 토러스+큰 소시지 퍼프가 아니라 열린 앞깃 구조** — 뒤·어깨 C 밴드 + 앞가슴으로 열리는 두툼한 라펠 2개 + 작고 촘촘한 양털 tuft(다열 스태거, 부분 매립) + 어깨 플리스. 목도리(루프+꼬리)와 색·형태를 분리해 “무엇인지” 즉시 읽히게.
5. **색 점 패치보다 형태·음영으로 얼굴을 읽힌다** — 정호 v4는 볼 연지·코끝 점·콧대 선을 완전히 제거하고도 사람 코·표정이 읽힌다.
6. **파이프라인 계약을 먼저 지킨다** — Blender 5.3 headless bpy만(외부 python3 0), 결정론 analytic 생성, 단일 메시 `clay_<캐릭터>`(예: `clay_jeongho`·`clay_rena`), 임베드 PNG 2장(1024² normalTexture 전용), 재질 8~14슬롯, 자체 계약 25검사(개수 assert), 2회 빌드/2회 렌더 md5, 1080p, `BASELINE OK (4)`. 고급 모디파이어(remesh/boolean/subsurf/GN)는 Blender 5.3.0에서 **동작은 확인**됐지만 결정론·용량·기존 계약 문서와 충돌하므로 도입 시 계약·README·문서를 함께 갱신해야 한다.
7. **검증은 PNG 전체 + 머리/칼라 크롭으로** — 1080p 전체만 보면 귀·코·칼라 디테일을 놓친다. 수정 요청 전에 크롭으로 확인하고, “완료”는 사용자 시각 승인 후에만.

## 1. 문제 → 원인 → 재사용 원칙

| 사용자 지적(v4 주석) | 원인 | v4 해결 | 다음에도 지킬 규칙 |
| --- | --- | --- | --- |
| 볼 연지 원형 패치가 이상함(“연지 같은 거 지워”) | `clay_blush` 타원체를 볼에 붙여 진한 색 점처럼 보임 | `blush_r/l` 삭제, `clay_blush`는 `ear_concha_r/l`(속귀)에만 최소 사용 | 얼굴에 원형 색 패치 금지. 색조 변화는 스컬프 음영·아주 옅은 재질 차이로만 |
| 콧대 세로선·코끝 빨간 점이 사람 코 같지 않음 | `nose_bridge` swept tube(선) + `nose_tip_blush`(점) + 별도 구슬 | 별도 nose/nose_bridge/nose_wing/nose_tip_blush 제거, head 표면 sculpt field(콧대 경사·코끝 가우시안·콧방울·미세 오목) | 코는 head 단일 메시의 연속 변형으로. 별도 튜브·구슬·색 점 금지 |
| 귀가 떡 붙인 것 같음 | 단순 ellipsoid + 작은 점, 뒤로 매립 | 7층 해부(바닥·헬릭스 림·대이각·이각·concha·이주·귓불), 앞·밖 배치(v4b) | 귀 림·오목·귓불 위계 + 3/4 뷰 양쪽 노출 확인 |
| 머리카락이 모자/덩어리 같음 | 큰 캡 셸+굵은 락 소수+얇은 ridge, 어두운 단색 | 숨은 얇은 두피 베이스+분리된 점토 코일(볼륨 13·표면 20·프린지/템플 6), 이중 톤·taper·골, 비대칭 크레스트 | 캡은 숨김용 최소. 보이는 단위는 분리된 코일/가닥. 안테나처럼 떠 있는 가는 끝·귀 가림 금지 |
| 갈색 목도리/칼라가 무엇인지 모름 | 닫힌 도넛 토러스+큰 퍼프 10개가 갈색 덩어리 | 열린 앞깃 셔링: C 밴드+라펠 2+어깨 플리스 2+작은 tuft 다열. 네이비 목도리는 얇은 루프+꼬리로 단순화 | 칼라는 “열린 앞깃·두께·라펠” 구조로, 털은 작고 촘촘한 다열 tuft로. 목도리와 형태·색 역할 분리 |

## 2. 웹 조사 — 확인된 사실과 출처 (기준일·조회일 2026-12-17)

### 2.1 헤어 — 헬멧화 방지의 핵심 (Blender 5.3 Manual, 모두 실제 열람)

| 사실 | 출처 | 우리 적용 |
| --- | --- | --- |
| **Clump Hair Curves**: 주변 커브를 가이드 주위로 모음. Factor(0~1), Shape(0=상수, 0.5=root→tip 선형 감쇠), Tip Spread(팁 분산으로 완전 수렴 방지), Clump Offset(클럼프별 랜덤 오프셋), Preserve Length | [Clump Hair Curves](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/clump_hair_curves.html) | 한 덩어리로 합치지 말고 클럼프 2단(큰 반경 낮은 Factor → 작은 반경 높은 Factor)으로 층을 만든다. Shape<1로 팁에서만 모이게 |
| **Curl Hair Curves**: Curl Start(길이 %), Radius, Factor Start/End, Frequency, Random Offset | [Curl Hair Curves](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/curl_hair_curves.html) | 뿌리는 곧고 팁만 코일로(점토 코일 콤마). Curl Start 0.3~0.5, Factor End 낮게 |
| **Set Hair Curve Profile**: 커스텀 Shape 곡선으로 root→tip 반지름(Replace/곱셈, Radius, Factor Min/Max) | [Set Hair Curve Profile](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/write/set_hair_curve_profile.html) | 뿌리 0.6 → 25~35% 지점 1.2 → 팁 0으로 비대칭 프로파일. 균일 원형 튜브(소시지) 금지 |
| **Curve Geometry**: Taper Object(X=길이 위치, Y=스케일), Bevel, Tilt, Radius | [Curve Geometry](https://docs.blender.org/manual/en/latest/modeling/curves/properties/geometry.html) | 초승달/눈물방울 단면 + taper + Tilt. round bevel만 쓰면 스파게티 |
| **Curve to Mesh**(GN): Profile Curve·Scale·Fill Caps(닫힌 프로파일만) | [Curve to Mesh](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/curve/operations/curve_to_mesh.html) | 커브를 결정론적으로 메시화할 때. headless는 evaluated_get(depsgraph) 결과를 new_from_object로 영구화 |
| **Braid Hair Curves**: 가이드 주위로 꼬아 브레이드(Factor, Subdivision, Braid Start, Radius, Shape) | [Braid Hair Curves](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/braid_hair_curves.html) | 큰 락 사이에 좁은 꼬임 락 몇 가닥으로 밀도를 깬다(향후 옵션) |

- **적용 판단(v4는 analytic 경로)**: 우리 빌더는 외부 파일·모디파이어 없이 `swept_lock`/`swept_tube`로 직접 메시를 만든다. 위 GN Hair Curves 아이디어는 **원칙(비균일 프로파일·클럼프 계층·팁 분산·비대칭 단면)** 으로 이식했다. `swept_lock`의 width/thick/end taper와 오프셋 차별화가 같은 역할.

### 2.2 귀 해부 (Wikipedia, 조회 2026-12-17)

- 귀`auricle/pinna` 구조: **helix**(바깥 접힌 테두리), **antihelix**(Y자, 상각 crus·하각, 사이 fossa triangularis), **scapha**(helix-antihelix 사이 홈), **concha**(귀구멍 옆 오목), **tragus**, **antitragus**, **intertragic incisure**, **lobule**(귓불), auricular sulcus, crus of helix. 출처: [Auricle (anatomy) — Wikipedia](https://en.wikipedia.org/wiki/Auricle_(anatomy)) (개정일 미표기, 조회 2026-12-17).
- **v4 적용**: `ear_base`(머리에 매립되는 얇은 판) + `ear_helix`(C자 swept tube, r 0.0094→0.0064) + `ear_antihelix`(r 0.0068→0.0046) + `ear_crus` + `ear_concha`(`clay_blush` 얇은 타원) + `ear_tragus` + `ear_lobe` — 한쪽 귀 7파트×2. 6차(v4b)에서 앞·밖 배치·약간 확대로 양쪽 노출.
- **제안(확인된 사실 조합, 원문 튜토리얼 아님)**: 스타일화를 더 밀려면 helix/lobe를 과장하고 antihelix는 1~2면으로 단순화. 향후 계약을 넓히면 head와 boolean union→voxel remesh로 융합 후 Crease/Pinch 홈(아래 2.4)로 “붙인 티”를 더 줄일 수 있다.

### 2.3 코·얼굴 sculpt 브러시 (Blender 5.3 Manual)

- **Clay Strips**: 사각 팁으로 부피를 쌓고 깎는 러프 패스용. [Clay Strips](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/brushes/clay_strips.html)
- **Crease/Pinch**: 안으로 밀어 날카로운 홈/융기, Pinch는 중심으로 끌어당겨 뾰족하게. [Crease](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/brushes/crease.html)
- **v4 적용**: 우리는 bpy 스크립트라 브러시 대신 **수식 sculpt field**(`nose_sculpt(x,z)`: 콧대 경사 폭 0.012→0.028·돌출 0.004→0.022, 코끝 가우시안 ≈0.026, 콧방울 ±0.019·돌출 0.0125, 콧방울 사이/아래 오목 −0.0046/−0.0030, 인중 −0.0018)를 head 표면에 가산했다. **원문이 “sculpt field 통합”을 직접 주장한 것은 아니며**, Clay Strips/Crease/Remesh 사실을 조합한 우리 적용이다.

### 2.4 Remesh·스컬프 워크플로 (Blender 5.3 Manual)

- **Remesh Modifier(Voxel)**: OpenVDB로 현재 기하를 매니폴드로 재생성, 원 부피 보존 지향. 입력은 두께가 있어야 하고 평면이면 Solidify 먼저. [Remesh Modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/remesh.html)
- **Sculpt Voxel Remesh**: Voxel Size 작을수록 정밀·고밀도, Adaptivity로 면 감소. [Remesh tool settings](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/tool_settings/remesh.html)
- **적용 판단**: v4는 analytic 단일 메시 경로 유지(계약·삼각형 예산·결정론). 향후 복셀 융합을 쓰려면 `docs/design` 계약과 README의 “Bevel/Subdivision/모디파이어 미사용” 문구를 함께 갱신해야 한다.

### 2.5 양털/털 뭉치 (Blender StackExchange)

- **Modeling Fur Clumps and Tufts for Stylized Hair or Fur**: Sculpt Stencil·Checker Deselect+rotate/scale 스파이크+Randomize·Mesh Filter Enhance Details·Proportional Editing 기울이기. [Blender StackExchange 280322](https://blender.stackexchange.com/questions/280322/modeling-fur-clumps-and-tufts-for-stylized-hair-or-fur) (질문 2022-11-29, 수정 2025-07-09, 조회 2026-12-17)
- **v4 적용**: 고정 시드 결정론 스태거 배치 + `ellipsoid` tuft를 리본 표면에 부분 매립. 6차(v4b)에서 tuft를 더 작고 촘촘(0.015~0.021)하게 다열로 배치해 “공 목걸이” 느낌을 줄였다(실측값은 §5).

### 2.6 bpy headless 파이프라인 주의점 (확인된 사실)

| 사실 | 출처 | 메모 |
| --- | --- | --- |
| `Object.to_mesh()` 결과는 임시라 메인 데이터로 못 씀. 영구화는 `bpy.data.meshes.new_from_object` 또는 `bpy.ops.object.convert(target='MESH')` | [SE 265215](https://blender.stackexchange.com/questions/265215/how-can-i-convert-a-curve-to-a-mesh-object) | convert는 선택 오브젝트 기반 → headless에서 select_set/temp_override 필요 |
| `obj.to_mesh(scene, apply_modifiers=True, ...)` 구식 API; modern은 `obj.evaluated_get(dg).to_mesh()`·`new_from_object(eval)`, 사용 후 `to_mesh_clear()`/`bpy.data.meshes.remove` | [SE 7196](https://blender.stackexchange.com/questions/7196/how-to-get-a-new-mesh-with-modifiers-applied-using-blender-python-api) | 메모리 정리 필요 |
| `bpy.ops.export_scene.gltf(export_apply=True)`는 모디파이어를 굽지만 **shape key export를 막음** | [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html) | 표정 morph를 쓸 때는 미리 modifier_apply/convert 후 export_apply=False |
| `bpy.ops.object.convert(target='MESH', ...)` 존재; MetaBall→MESH도 가능 | [bpy.ops.object](https://docs.blender.org/api/current/bpy.ops.object.html) | MetaBall은 convert로 메시화 |
| Blender Studio “Stylized Character Workflow”(Julien Kaspar, Sculpting Fundamentals 포함) 페이지 존재하나 본문 텍스트는 JS 로드로 **미확인** | [Blender Studio](https://studio.blender.org/training/stylized-character-workflow/) | 원칙 참고용으로만 기록, 인용 근거 아님 |

### 2.7 웹 조사 미확인·실패 (정직 기록)

- Google AI 모드 1회 응답은 출처 0건 → **인용 안 함**.
- Medium(remesh+multires) 타임아웃, ArtStation 블로그 ECONNRESET, Life Drawing Academy 구독 페이지만, 유튜브/페이스북/핀터레스트는 영상이라 본문 미열람.
- A(귀)·D(셔링)·F(비닐토이)의 스타일화 모델링 **튜토리얼 1차 원문은 충분히 확보하지 못함** → 위 적용 원칙은 해부·Blender 공식 문서·StackExchange 기술 사실을 조합한 자체 제안.

## 3. 로컬 Blender 5.3.0 headless 가용성 프로브 (explore, 읽기 전용·인메모리)

환경: `/opt/homebrew/bin/blender` 5.3.0 (hash 02f0899d78e3, 2026-11-10). 각 프로브는 `blender -b --factory-startup --python-expr "..."`로 실행. **주의: Blender는 파이썬 예외가 나도 exitCode 0을 반환하므로 stdout의 `Traceback`을 직접 확인해야 한다.**

| 기법 | 동작 | 근거(프로브 출력 요약) | 우리 계약 관점 |
| --- | --- | --- | --- |
| Curve + bevel_depth → `new_from_object(evaluated_get)` | ✅ 결정론(2회 동일) | CURVE bevel 0.05 → 32 verts 24 polys | 사용 가능(직접 메시화 대안) |
| Hair Curves 생성(`curves_empty_hair_add`, `add_curves`) | ✅ 생성만 | HAIR_OBJ CURVES, add_curves 8 points | `bpy.data.curves.new(...,'CURVES')` 불가 |
| Hair Curves → Mesh 변환 | ❌ 실패 | `new_from_object` RuntimeError “Object does not have geometry data”; convert → 0 verts | Curves 데이터로는 단일 메시 계약 불가 → Curve/GN→mesh 또는 analytic |
| Metaball → Mesh | ✅ 결정론 | radius 1 → 144 verts 170 polys | 계약(“모디파이어 미사용” 문서) 충돌 주의 |
| Remesh modifier VOXEL | ✅ | cube voxel 0.1 → 2648 verts 2646 polys | 삼각형 80k·결정론 관리 필요 |
| Subdivision Surface / Displace / Smooth / Boolean / Solidify / Shrinkwrap | ✅ 각각 동작 | SUBSURF 98v/96p, DISPLACE 81v/64p, SMOOTH 8v/6p, BOOLEAN 457v/470p, SOLIDIFY 8v/6p, SHRINKWRAP 4v | Displace 텍스처는 외부 파일 의존 0 계약과 충돌 가능, Boolean은 solver 민감 |
| Geometry Nodes modifier | ✅ | GeometryNodeTree 연결 → GEONODES 8v/6p | factory-startup 노드 라이브러리 로그 혼입 주의 |
| bmesh 연산 | ✅ | subdivide_edges + create_icosphere → 19v 21f 36e | 직접 메시 조작 대안 |

**결론**: v4는 기존 analytic 헬퍼 확장만으로 구현 가능했다(현재 빌더 유지). 고급 기법은 “가능”하지만 결정론·계약 문서·삼각형 예산을 함께 갱신하는 별도 패스가 필요하다.

### 3.1 현재 빌더의 재사용 자산 (build_clay_jeongho.py, 6차 v4b 기준)

- 기하: `ellipsoid`, `torus`, `lathe`, `catmull_rom`, `swept_tube`, `swept_lock`, `arm_mesh`, `mesh_object`
- 얼굴: `head_mesh`(92×56), `head_map_dir`·`head_surface_point`(nose_sculpt 포함), `nose_sculpt`
- 귀: `ear_origin`/`ear_axes`/`ear_pt`/`ear_ellipsoid`, `ear_helix_points`/`ear_antihelix_points`/`ear_crus_points`
- 헤어: `hair_pt`/`hair_coil_dir`/`hairline_pol`/`hair_cap_off`/`hair_cap_mesh`(숨은 얇은 베이스), `hair_coil`(코일 락/가닥/프린지 래퍼)
- 칼라: `collar_tuft`(표면 정렬 tuft), `shear_collar_band`/`shear_lapel_r/l`/`shoulder_fleece_r/l`/`fur_tuft_*`
- 계약: `composition_parts_present`(부재·존재 그룹), `len(checks)==25` assert — **부재 검사를 추가만 하면 25개 assert에서 빌드 실패**하므로 기존 검사와 교체·통합할 것.
- 다른 빌더 자산: `teaser-body` 계열 `teaser_body_outfit.py`의 `loft_path`/`slab_loft`/`tube_curve`/`ellipse_band`는 열린 리본·칼라 loft 참고 후보. 레나 빌더(`build_clay_rena.py`)는 같은 헬퍼 계열.

## 4. 사용자 제공 클레이/비닐 인형 레퍼런스 6장에서 뽑은 원칙 (개인 워크스페이스 전용·미복사)

| 레퍼런스 | 관찰 | 우리가 가져올 것(복제 아님) |
| --- | --- | --- |
| ref_4 (비닐 디자이너 토이 남성) | 빗질되어 위·옆으로 넘어간 **두툼한 코일 락 여러 개**가 층·골을 만듦. 큰 라운드 귀가 머리에 자연스럽게 붙어 실루엣으로 읽힘. 재킷 위 **셔링 칼라 라펠 2개**가 앞으로 열려 있어 즉시 칼라로 읽힘. 블러시는 거의 안 보일 만큼 은은 | 코일 락 단위 실루엣, 열린 셔링 라펠, 색 점 최소화 |
| ref_5 (점토 소년) | 두툼한 점토 코일 다발이 겹치며 **틈·끝 taper**가 보임. 매트 클레이 표면, 큰 부드러운 귀, 두꺼운 후드·소매 볼륨 | 코일 간 틈·taper·매트 질감, 큰 실루엣 우선 |
| ref_6 (점토/울 인형 여성) | 코일 로제트 클러스터가 **분리된 덩어리 층**을 이룸. 니트 터틀넥·가디건이 두께·짜임으로 읽힘 | 층별 분리·재질 대비(헤어 vs 니트 vs 코트) |
| ref_1~3 (장면·소품·팔레트 참고) | 따뜻한 저채도 팔레트, 매트 재질, 부드러운 스튜디오 조명 | 팔레트 밝기·명도 분리(어두운 옷도 내부 디테일 읽히게) |

- **핵심**: 레퍼런스는 “매끈한 캡 + 표면 요철”이 아니라 **보이는 락·층·라펠이 형태를 만든다**. 단, 원본 캐릭터·구도를 복제하지 않고 오리지널 정호로 해석한다(저장소에 이미지 미포함).

## 5. v4/v4b(6차 패스) 적용 내역과 실측 (2026-12-17)

- 주석 피드백 5건: 볼 연지 삭제, 코끝 빨간 점 삭제, 콧대 tube·별도 코 파트 제거→head 일체형 `nose_sculpt`, 귀 7층 해부(양쪽 노출·앞·밖 배치), 헤어 코일 레이어(숨은 얇은 두피 베이스+볼륨 13+표면 20+프린지/템플 6; `clay_hair_black` #5E4E4A·`clay_hair_highlight` #947B73), 열린 셔링 칼라(C 밴드+라펠 2+어깨 플리스 2+작은 tuft 48; `clay_fur_brown` #9B7856).
- 패스 기록: **v4 최초**(132파트·64,048 tris·GLB md5 `cf3a3ebfd98c9944f1302f9e5f8065fd`·PNG md5 `dc084454165a72d2c997b4701e1ea3b3`) → 메인 열람에서 왼쪽 귀 미노출·귀 위/관자 가는 코일 안테나·공 목걸이 같은 터프트 지적 → **v4b 최종**(귀 중심 ±0.276, −0.036, 0.902·1.08배·13°; 귀 위 pol 75~77 마감·템플 병합·정수리 오른쪽 크레스트 +0.005~0.006; 라펠 width_r 0.050·thick_r 0.023·tuft 48개 r 0.015~0.021·40~55% 매립·스태거 다열).
- **최종 실측(메인 재실행, 2026-12-17)**: GLB md5 `17bcde561b014ef400c1160740d4444f`, bytes 7,271,352, verts 48,332·tris 66,792, 14 materials·prims 14·pbr_prims 10, 146파트, 높이 1.29734, `checks=25_all_pass`; 2회 빌드 md5 동일, 2회 렌더 md5 동일 `f9e827dde21a02d96f6be9f837f53abc`, 1920×1080, render_ms 138/132(최종 재실행 217/203 — 회차 변동), texture_bytes 27,773,608; PNG/frame 487,533 B; `build_meta.json` 41,181 B·md5 `2065e22a0c03d1118508e3814a5a317b`, `README.md` 13,373 B·md5 `b4bc34c494822b5b9f5d4077f481e1a0`, `anim.mp4` 34,317 B·md5 `92c7ff3b654dc31ea8a12ae8b5437086`; `BASELINE OK (4)`. 사용자 시각 승인 대기.

## 6. 다음 캐릭터에 바로 쓰는 체크리스트·레시피

### 6.1 착수 전
1. [ ] 새 작업이면 G0 워크트리·브랜치·`git status`·기준 커밋 확인. 기존 워크트리 재사용 시 사용자 확인.
2. [ ] 설계 문서 먼저: 얼굴형·코·귀·헤어·복장·팔레트·계약·시각 관문·변경 파일.
3. [ ] 레퍼런스 이미지는 개인 워크스페이스에서 열람만(저장소 복사·형상 복제 금지). 클레이/펠트 6장의 “코일·층·실루엣” 원칙 확인.
4. [ ] 재질 슬롯 8~14 한도 계산: 새 재질이 필요하면 안 쓰는 슬롯을 합치고(예: iris_rim→pupil) PALETTE/MATERIAL_NORMAL/EXPECTED_PBR_PRIMS·스모크 패턴까지 동기화.

### 6.2 제작 레시피
- **얼굴/코**: head 해상도 88~112×56~72. `head_map_dir`과 `head_surface_point` 둘 다에 같은 sculpt 필드를 가산(배치 기준 일관). 콧대는 폭 0.012→0.028·돌출 0.004→0.022, 코끝 가우시안 0.026, 콧방울 ±0.019·0.0125, 미세 오목 −0.003~−0.005. 별도 nose/bridge/wing 파트·색 점 금지. 입·눈 배치는 `head_surface_point` 기준으로 클리어런스 재확인.
- **귀**: `ear_origin` 앞·밖(±0.27대, y −0.03~−0.04, z 눈~코 사이) + 12~16° flare. 레이어 = 바닥 판 → 헬릭스 C 림(r 0.0094→0.0064) → 대이각 → 이각 → concha(`clay_blush` 얇게) → 이주 → 귓불. 3/4 PNG에서 **양쪽 귀 실루엣** 확인(한쪽만 보이면 뒤·안쪽 매립 과다).
- **헤어**: 숨은 두피 베이스 오프셋 0.004~0.008(실루엣에 기여 금지). 볼륨 코일 12~16(width 0.036~0.055·thick 0.026~0.038·radial 10·samples 8·end taper ~0.32), 표면 코일 16~24(width 0.020~0.032·thick 0.014~0.022·radial 8, 25~40% 하이라이트), 프린지/템플 4~6. 파트=정면 왼쪽, 흐름=오른쪽·뒤 대각선, 비대칭 크레스트·락 끝 불일치. **ppol이 귀 위(~80°)를 넘어가는 얇은 끝 금지**(안테나), 관자 분리 방울 금지. 색은 검정 한 덩어리 금지 — 다크 브라운-차콜 + 한 단계 밝은 하이라이트 재질.
- **셔링 칼라**: 열린 C 밴드(목 뒤·어깨) + 앞 라펠 2개(넓고 평평, width_r 0.048~0.052·thick 0.022~0.024, 아래 끝 z≈0.44) + 어깨 플리스 2 + 작은 tuft 42~50(r 0.015~0.021, 부분 매립 40~55%, 다열 스태거). 닫힌 도넛 토러스 금지. 목도리는 얇은 루프 2겹+꼬리+프린지 4.
- **프리미티브 수칙**: 균일 반지름 튜브(소시지) 금지 → taper·비대칭 단면(`swept_lock`)·겹침. 두께·층으로 실루엣을 만들고, 색 점 패치로 얼굴 특징을 대신하지 않는다.

### 6.3 빌드·검증
1. [ ] `bash stage3/smoke_teaser_clay_<name>.sh` → `CLAY ... SMOKE OK`: 빌드 2회 md5 동일, 자체 계약 25검사(존재+**부재** 검사: 연지·코끝점·콧대선·토러스 칼라·큰 퍼프·캡 등), 1080p 2회 렌더 md5 동일, dims, 로그 패턴.
2. [ ] `cd stage3 && bash regress.sh` → `BASELINE OK (4)`.
3. [ ] PNG 전체 + 머리/칼라 크롭을 직접 열람(귀 양쪽·코 선 없음·색 점 없음·헤어 코일 층·셔링 라펠·목도리 구분).
4. [ ] `triangle_budget_80k`·height 1.10~1.36·bbox·material_slots 8~14·pbr_prims·README/build_meta/문서 수치 일치.
5. [ ] reviewer 정적 검수(델타·file:line·최대 7건) → low 국소 수정 1회 → 재검수.
6. [ ] 설계·검수 문서에 첫 컷 PNG 경로·달라진 점 3줄·**사용자 시각 승인 대기** 명시, NOW.md 갱신. 커밋·푸시는 사용자.

### 6.4 다음 업그레이드 후보 (실험 시 계약 갱신 필요)
- **Curve bevel/taper→mesh**: Blender 5.3.0에서 결정론 동작 확인. 초승달 단면·taper object로 코일 헤어를 더 자연스럽게(평가 결과를 `new_from_object`로 메시화 후 병합).
- **Hair Curves GN(Clump/Curl/Profile/Braid)**: 매뉴얼 확인. 단, 로컬 프로브에서 Hair Curves의 직접 메시 변환은 실패 → Curve/GN→Mesh 경유 필수.
- **Metaball/Boolean/Voxel Remesh 융합**: 귀·코·칼라를 하나의 스컬프 필드로 융합 가능(동작 확인). 단 결정론·삼각형 예산·“모디파이어 미사용” 계약 문구 갱신 필요.
- **선행 제안 연계**: [teaser-character-method.md](../design/teaser-character-method.md)(얼굴 2D 선화 레이어)는 클레이 방향과 별개 보류 맥락 — 클레이 POC가 승인·고도화되면 “정밀 얼굴은 페인팅/노멀 디테일, 3D는 실루엣·리그” 하이브리드도 후보.
- **컨셉 레퍼런스 생성**: 로컬 이미지 생성 기본 경로는 ComfyUI + Draw Things gRPC(DECISIONS 2026-12-17). 새 캐릭터 착수 전 턴어라운드 참고 이미지를 만들 때 사용 가능하나, 개인 사진을 입력으로 넣지 말고 오리지널 프롬프트·출처 기록 원칙 유지(미검증).

## 7. 출처 목록 (열람 2026-12-17)

- Blender 5.3 Manual(latest): [Clump](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/clump_hair_curves.html), [Curl](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/curl_hair_curves.html), [Braid](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/guides/braid_hair_curves.html), [Set Hair Curve Profile](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/write/set_hair_curve_profile.html), [Curve Geometry](https://docs.blender.org/manual/en/latest/modeling/curves/properties/geometry.html), [Curve to Mesh](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/curve/operations/curve_to_mesh.html), [Remesh Modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/remesh.html), [Remesh tool settings](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/tool_settings/remesh.html), [Clay Strips](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/brushes/clay_strips.html), [Crease](https://docs.blender.org/manual/en/latest/sculpt_paint/sculpting/brushes/crease.html)
- Blender Python API: [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html), [bpy.ops.object](https://docs.blender.org/api/current/bpy.ops.object.html)
- Blender StackExchange: [CURVE→MESH 265215](https://blender.stackexchange.com/questions/265215/how-can-i-convert-a-curve-to-a-mesh-object), [modifiers applied 7196](https://blender.stackexchange.com/questions/7196/how-to-get-a-new-mesh-with-modifiers-applied-using-blender-python-api), [Fur clumps/tufts 280322](https://blender.stackexchange.com/questions/280322/modeling-fur-clumps-and-tufts-for-stylized-hair-or-fur)
- [Auricle (anatomy) — Wikipedia](https://en.wikipedia.org/wiki/Auricle_(anatomy))
- [Blender Studio — Stylized Character Workflow](https://studio.blender.org/training/stylized-character-workflow/)(본문 미확인)
- 로컬: `/opt/homebrew/bin/blender` 5.3.0 프로브(explore) + `build_clay_jeongho.py` 실측, [5차 설계](../design/teaser-clay-round5.md), [6차 설계](../design/teaser-clay-round6.md).
- 사용자 제공 레퍼런스 6장(2026-12-16 22:23 blobs; 개인 워크스페이스 전용) — 저장소 미포함.
