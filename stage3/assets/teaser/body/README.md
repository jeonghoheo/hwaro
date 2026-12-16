# Teaser body B1 — MPFB2 CC0 neck-down bodies + 절차적 복장·512 피부/아틀라스 텍스처 (정호 172cm · 레나 157cm)

- 기준일: 2026-12-16
- 산출물: jeongho_body.glb, lena_body.glb
- 빌드: blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py (Blender 5.3.0 헤드리스, 외부 프로세스 0, 난수·시계 0)
- 소스: https://github.com/makehumancommunity/mpfb2 @ 232321450cb8f1090efb30dd70465c6749dc94d6 — 번들 에셋 데이터 CC0 1.0 (LICENSE.ASSETS.md), 애드온 코드는 실행하지 않음.

## 사용 데이터 파일 (전부 ignored 사본 stage3/run/teaser_body_src/mpfb2/src/mpfb/data/ 에서 읽음)

- src/mpfb/data/3dobjs/base.obj
- src/mpfb/data/targets/** (head targets, body targets listed per character)
- src/mpfb/data/mesh_metadata/basemesh_vertex_groups.json
- src/mpfb/data/rigs/standard/rig.default.json
- src/mpfb/data/rigs/standard/weights.default.json

## 캐릭터별 타깃

### jeongho (정호)

- 두부 타깃(헤드 세션과 동일): macrodetails/asian-male-young x0.80, macrodetails/caucasian-male-young x0.20, head/head-square x0.60, head/head-rectangular x0.10, chin/chin-bones-incr x0.70, eyes/l-eye-height3-incr x0.45, eyes/r-eye-height3-incr x0.45, eyes/l-eye-scale-incr x0.20, eyes/r-eye-scale-incr x0.20
- 전신 타깃(목 seam 보존 mask, 가중치 0..1): torso/measure-shoulder-dist-incr x1.00, arms/measure-upperarm-length-incr x0.17, arms/measure-lowerarm-length-incr x0.17
- 높이 보정: 목 절단면 피벗 수직 스케일 k=0.95502 (MPFB height 매크로는 발 피벗이라 헤드 정규화와 충돌하므로 사용하지 않음). 결과 발바닥~머리정수리 명목 신장 1.7200 m (목 절단면까지 GLB AABB 1.4761 m), 발바닥 y=0, 좌우 중심 x=0.000000 m, 정면 +Z(glTF Y-up).

### lena (레나)

- 두부 타깃(헤드 세션과 동일): macrodetails/asian-female-young x1.00, head/head-round x0.70, chin/chin-triangle x1.00, chin/chin-width-incr x0.85, eyes/l-eye-height2-incr x1.00, eyes/r-eye-height2-incr x1.00, eyes/l-eye-height3-incr x1.00, eyes/r-eye-height3-incr x1.00, eyes/l-eye-scale-incr x0.60, eyes/r-eye-scale-incr x0.60
- 전신 타깃(목 seam 보존 mask, 가중치 0..1): torso/measure-shoulder-dist-incr x1.00, torso/torso-scale-horiz-incr x0.55, legs/measure-upperleg-height-incr x0.45, arms/measure-upperarm-length-incr x0.65, arms/measure-lowerarm-length-incr x0.60
- 높이 보정: 목 절단면 피벗 수직 스케일 k=0.92973 (MPFB height 매크로는 발 피벗이라 헤드 정규화와 충돌하므로 사용하지 않음). 결과 발바닥~머리정수리 명목 신장 1.5700 m (목 절단면까지 GLB AABB 1.3359 m), 발바닥 y=0, 좌우 중심 x=0.000000 m, 정면 +Z(glTF Y-up).

## B1 복장·피부 텍스처

- 범위: 베이스 바디 지오메트리·리그·웨이트·seam·testpose 계약 불변, 소재 2종(피부 512 PNG / 복장 512 팔레트 아틀라스 16x16x32px)으로 단일 스킨 메시(prim 2개)에 결합.
- 인코딩: 모든 임베드 PNG 픽셀은 표시 sRGB 팔레트 값을 lin_to_srgb로 변환해 저장(헤드 세션 enc_arr 규약). hwaro의 sRGB 텍스처→선형→RGBA8 경로에서 표시 팔레트 색에 도달.

### jeongho (정호)

- 피부 PNG: 512x512, 125247 B, md5 90b1747a635710a58eaad8690fcf5869, 표시 팔레트 base=[0.915, 0.775, 0.665] shade=[0.8, 0.62, 0.53] (저장 인코딩 base=[0.96167, 0.8937, 0.83508] shade=[0.90633, 0.80947, 0.75478]), UV 매핑 41.72%(109371 texel), 3D projection over base.obj UV layout (512): subtle joint/extremity shade from rig landmarks (elbows, knees, wrists, ankles, finger/toe tips) + deterministic micro variation
- 복장 아틀라스: 512x512 (16 cells/grid x 32 px), 41997 B, md5 13ef55e8fb74933d6044c832d5ae8aac, 사용 셀 32, 미사용 셀 표시값 0.5(저장 0.73536)
- 복장 합계: 정점 42023 / 삼각형 83020, 파트 34개, AABB min=[-0.62935, 0.0, -0.33371] max=[0.62935, 1.4731, 0.26212], seam clamp={'clamped_vertices': 0, 'seam_limit_y_m': 1.47585}, weight_histogram={'1': 7313, '2': 13891, '3': 12096, '4': 8723}
- 복장 파트 목록(vertices/triangles/colors/weight_method/weights):
  - coat_body: v=2068 t=4048 colors=['coat_jh'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - coat_lining: v=660 t=1144 colors=['coat_jh_lining'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - hem_band: v=320 t=640 colors=['coat_jh_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - coat_seams: v=240 t=468 colors=['coat_jh_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - placket: v=104 t=204 colors=['coat_jh_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - zipper: v=160 t=312 colors=['zip'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - buttons: v=344 t=672 colors=['coat_jh_lining'] method=rigid_procedural_torso max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - toggles: v=178 t=340 colors=['coat_jh_lining'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - pockets: v=316 t=616 colors=['coat_jh_dk'] method=rigid_procedural_torso max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - pocket_snaps: v=124 t=240 colors=['coat_jh_lining'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - hood: v=202 t=400 colors=['coat_jh'] method=rigid_procedural_torso max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - hood_seam: v=62 t=120 colors=['coat_jh_dk'] method=rigid_procedural_torso max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - turtleneck: v=648 t=1296 colors=['knit_cream_sh', 'knit_cream'] method=procedural_neck_chain max_inf=3 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - shearling_collar: v=282 t=560 colors=['shearling_dk'] method=procedural_neck_chain max_inf=3 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - shearling_puffs: v=1860 t=3600 colors=['shearling_dk', 'shearling'] method=rigid_procedural_neck max_inf=3 min_inf=3 zero=0 sum=[1.000000, 1.000000]
  - scarf_loop: v=360 t=720 colors=['scarf_navy'] method=procedural_neck_chain max_inf=3 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_loop_dk: v=360 t=720 colors=['scarf_navy_dk'] method=procedural_neck_chain max_inf=3 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_knot: v=114 t=224 colors=['scarf_navy'] method=rigid_procedural_neck max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_tail: v=158 t=312 colors=['scarf_navy'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - scarf_fringe: v=104 t=192 colors=['scarf_navy_dk'] method=rigid_procedural_torso max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - gloves: v=13410 t=26720 colors=['glove_jh'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boots: v=9446 t=18800 colors=['boot_jh'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - pants: v=5273 t=10368 colors=['pants_jh'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - sleeves: v=1178 t=2296 colors=['coat_jh'] method=procedural_arm_chain_by_ring max_inf=3 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - shoulder_caps: v=400 t=792 colors=['coat_jh'] method=rigid_procedural_shoulder_blend max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - boot_soles: v=228 t=448 colors=['sole'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_heels: v=68 t=128 colors=['sole'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_foot_boxes: v=1460 t=2912 colors=['boot_jh'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_cuffs: v=448 t=896 colors=['boot_jh_dk'] method=procedural_leg_chain max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_tongues: v=172 t=336 colors=['boot_jh_dk'] method=rigid_procedural_leg max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_laces: v=400 t=768 colors=['lace'] method=rigid_procedural_leg max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - glove_wrist_bands: v=292 t=576 colors=['glove_jh'] method=procedural_arm_chain max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - glove_knit_cuffs: v=292 t=576 colors=['knit_cream'] method=procedural_arm_chain max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - sleeve_cuffs: v=292 t=576 colors=['coat_jh_dk'] method=procedural_arm_chain max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
- shell_info: {'gloves': {'source_faces': 3340}, 'boots': {'source_faces': 2350}, 'pants': {'source_faces': 1296}, 'sleeves': {'method': 'procedural_arm_tube', 'stations': 21, 'segments': 28}}

### lena (레나)

- 피부 PNG: 512x512, 125544 B, md5 9371fcc7327b99e3af9b7f0c5089ba01, 표시 팔레트 base=[0.945, 0.805, 0.71] shade=[0.845, 0.655, 0.565] (저장 인코딩 base=[0.97542, 0.90883, 0.8597] shade=[0.9285, 0.82948, 0.77665]), UV 매핑 41.11%(107758 texel), 3D projection over base.obj UV layout (512): subtle joint/extremity shade from rig landmarks (elbows, knees, wrists, ankles, finger/toe tips) + deterministic micro variation
- 복장 아틀라스: 512x512 (16 cells/grid x 32 px), 41997 B, md5 13ef55e8fb74933d6044c832d5ae8aac, 사용 셀 32, 미사용 셀 표시값 0.5(저장 0.73536)
- 복장 합계: 정점 41333 / 삼각형 81664, 파트 31개, AABB min=[-0.59496, 0.0, -0.24737] max=[0.59496, 1.33353, 0.21449], seam clamp={'clamped_vertices': 0, 'seam_limit_y_m': 1.33564}, weight_histogram={'1': 5956, '2': 16667, '3': 10004, '4': 8706}
- 복장 파트 목록(vertices/triangles/colors/weight_method/weights):
  - coat_body: v=1936 t=3784 colors=['mint'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - coat_lining: v=660 t=1144 colors=['mint_lt'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - hem_band: v=320 t=640 colors=['mint_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - coat_seams: v=240 t=468 colors=['mint_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - front_edge: v=78 t=152 colors=['mint_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - lapels: v=144 t=280 colors=['mint_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - collar_band: v=218 t=432 colors=['mint_dk'] method=procedural_neck_chain max_inf=3 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - belt: v=320 t=640 colors=['mint_dk'] method=procedural_torso_spine_pelvis_clavicle max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - buckle: v=100 t=196 colors=['silver_dk'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - buckle_pearl: v=86 t=168 colors=['pearl'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - pearl_buttons: v=430 t=840 colors=['pearl'] method=rigid_procedural_torso max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - pockets: v=228 t=448 colors=['mint_dk'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - pocket_buttons: v=124 t=240 colors=['pearl'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_loop: v=360 t=720 colors=['knit_cream'] method=procedural_neck_chain max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_loop_dk: v=360 t=720 colors=['knit_cream_sh'] method=procedural_neck_chain max_inf=3 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_knot: v=114 t=224 colors=['knit_cream'] method=rigid_procedural_neck max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - scarf_tail: v=158 t=312 colors=['knit_cream'] method=procedural_torso_spine_pelvis_clavicle max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - scarf_fringe: v=104 t=192 colors=['knit_cream_sh'] method=rigid_procedural_torso max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - gloves: v=13410 t=26720 colors=['glove_lena'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boots: v=9494 t=18896 colors=['boot_lena'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - leggings: v=5239 t=10304 colors=['leg_lena'] method=body_inherit_top4_normalized_cc1 max_inf=4 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - sleeves: v=1122 t=2184 colors=['mint'] method=procedural_arm_chain_by_ring max_inf=3 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - shoulder_caps: v=400 t=792 colors=['mint'] method=rigid_procedural_shoulder_blend max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - boot_soles: v=228 t=448 colors=['sole'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_heels: v=68 t=128 colors=['sole'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - boot_foot_boxes: v=1460 t=2912 colors=['boot_lena'] method=rigid_foot_bone max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - fur_rings: v=576 t=1152 colors=['fur'] method=procedural_leg_chain max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - fur_clusters: v=2480 t=4800 colors=['fur_dk', 'fur'] method=rigid_procedural_limb max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - glove_wrist_bands: v=292 t=576 colors=['glove_lena'] method=procedural_arm_chain max_inf=2 min_inf=2 zero=0 sum=[1.000000, 1.000000]
  - glove_cuffs: v=292 t=576 colors=['glove_lena_dk'] method=procedural_arm_chain max_inf=2 min_inf=1 zero=0 sum=[1.000000, 1.000000]
  - sleeve_cuffs: v=292 t=576 colors=['mint_dk'] method=procedural_arm_chain max_inf=1 min_inf=1 zero=0 sum=[1.000000, 1.000000]
- shell_info: {'gloves': {'source_faces': 3340}, 'boots': {'source_faces': 2362}, 'leggings': {'source_faces': 1288}, 'sleeves': {'method': 'procedural_arm_tube', 'stations': 20, 'segments': 28}}

### 복장 매니페스트

- jeongho: olive/charcoal parka: smooth yoke torso shell (shoulder caps) + inner lining + hem band + front placket + zipper + 4 buttons + 2 toggles + 2 flap pockets w/ snaps + slanted welt lines + side/back seams + larger draped hood w/ seam; compact shearling collar band + 30 full-circle puffs; cream knit turtleneck (2 ribbed bands); navy scarf (2 loops + knot + smooth Catmull tail + 4 fringe); 5-finger gloves (body-surface shell, CC1) + overlapping glove/knit/sleeve cuff cylinders; dark slate pants (shell ending inside boot shaft); brown boots (shell over pants + rounded toe boxes + thick sole + heel + cuff + tongue + 4 lace bars).
- lena: mint A-line wool coat: smooth yoke torso shell (shoulder caps) + inner lining + hem band + front edge strip + 2 lapels + standing collar band + side/back seams; belt + silver/pearl buckle; 5 pearl buttons (3 above belt, 2 below) + 2 flap pockets w/ pearl buttons; cream knit scarf (2 loops + knot + smooth Catmull tail + 4 fringe); cream 5-finger gloves (body-surface shell, CC1) + overlapping glove/sleeve cuff cylinders; dark leggings (shell ending inside boot shaft); brown fur boots (shell over leggings + rounded toe boxes + thick sole + heel + fur ring + 20-puff fur cluster).

### 팔레트 (표시 sRGB / 저장 lin_to_srgb)

- boot_jh: display=(0.460, 0.310, 0.200) stored=(0.70837, 0.59262, 0.48453)
- boot_jh_dk: display=(0.300, 0.200, 0.130) stored=(0.58383, 0.48453, 0.39588)
- boot_lena: display=(0.520, 0.330, 0.200) stored=(0.74838, 0.60971, 0.48453)
- boot_lena_dk: display=(0.360, 0.220, 0.130) stored=(0.63425, 0.50639, 0.39588)
- coat_jh: display=(0.480, 0.530, 0.440) stored=(0.72203, 0.75478, 0.69436)
- coat_jh_dk: display=(0.340, 0.380, 0.310) stored=(0.61803, 0.64996, 0.59262)
- coat_jh_lining: display=(0.680, 0.580, 0.400) stored=(0.84339, 0.78578, 0.66519)
- fur: display=(0.950, 0.880, 0.750) stored=(0.97769, 0.94528, 0.88083)
- fur_dk: display=(0.840, 0.740, 0.600) stored=(0.92607, 0.87561, 0.79774)
- glove_jh: display=(0.320, 0.340, 0.420) stored=(0.60124, 0.61803, 0.67998)
- glove_jh_dk: display=(0.240, 0.260, 0.330) stored=(0.52711, 0.54685, 0.60971)
- glove_lena: display=(0.970, 0.930, 0.840) stored=(0.98670, 0.96858, 0.92607)
- glove_lena_dk: display=(0.880, 0.820, 0.710) stored=(0.94528, 0.91627, 0.85970)
- knit_cream: display=(1.000, 0.970, 0.890) stored=(1.00000, 0.98670, 0.95000)
- knit_cream_sh: display=(0.950, 0.900, 0.800) stored=(0.97769, 0.95469, 0.90633)
- lace: display=(0.760, 0.650, 0.490) stored=(0.88600, 0.82666, 0.72873)
- leg_lena: display=(0.220, 0.190, 0.260) stored=(0.50639, 0.47312, 0.54685)
- leg_lena_dk: display=(0.160, 0.140, 0.190) stored=(0.43663, 0.41002, 0.47312)
- mint: display=(0.610, 0.870, 0.760) stored=(0.80363, 0.94052, 0.88600)
- mint_dk: display=(0.430, 0.690, 0.580) stored=(0.68722, 0.84887, 0.78578)
- mint_lt: display=(0.740, 0.940, 0.860) stored=(0.87561, 0.97315, 0.93574)
- pants_jh: display=(0.340, 0.370, 0.460) stored=(0.61803, 0.64217, 0.70837)
- pants_jh_dk: display=(0.260, 0.280, 0.360) stored=(0.54685, 0.56573, 0.63425)
- pearl: display=(0.990, 0.975, 0.940) stored=(0.99559, 0.98893, 0.97315)
- scarf_navy: display=(0.320, 0.420, 0.620) stored=(0.60124, 0.67998, 0.80947)
- scarf_navy_dk: display=(0.230, 0.310, 0.480) stored=(0.51688, 0.59262, 0.72203)
- shearling: display=(0.990, 0.910, 0.780) stored=(0.99559, 0.95935, 0.89624)
- shearling_dk: display=(0.890, 0.790, 0.650) stored=(0.95000, 0.90131, 0.82666)
- silver: display=(0.788, 0.800, 0.831) stored=(0.90030, 0.90633, 0.92168)
- silver_dk: display=(0.620, 0.639, 0.675) stored=(0.80947, 0.82041, 0.84063)
- sole: display=(0.140, 0.130, 0.120) stored=(0.41002, 0.39588, 0.38109)
- zip: display=(0.860, 0.840, 0.780) stored=(0.93574, 0.92607, 0.89624)

## 정규화 · neck seam 계약 (헤드 세션 GLB와 맞물림)

- 공용 정규화: base.obj(dm, Y-up, +Z front)에서 eye-midpoint (cx,cy,cz)를 원점으로 빼고 scale_from_dm = 0.10876 m/dm을 곱함(헤드 세션 build_meta.json의 normalization과 동일 규격). 목 절단면은 헤드 세션과 같은 joint-neck + 0.06 dm 평면이며, 목 ring과 1-ring은 전신 타깃 변위를 0으로 보존하고 ring y를 절단면에 clamp.
- 헤드 GLB 배치: 헤드 로컬 좌표에 translation = (0, head_offset_y_m, 0) (x=0,z=0)을 적용하면 헤드 neck_cut_y_m이 본문 목 seam y와 일치함.

| 항목 | 정호 | 레나 |
|---|---|---|
| scale_from_dm | 0.10876 | 0.10876 |
| cut_plane_y (local, head frame) m | -0.1342 | -0.1317 |
| 본문 발바닥~seam y m | 1.4761 | 1.3359 |
| 헤드 GLB translation y m | 1.6103 | 1.4676 |
| 목 seam 중심 x m | 0.0000 | 0.0000 |
| 목 seam 중심 z m | -0.0992 | -0.0932 |
| 목 seam ring 정점 수 | 48 | 52 |
| 목 seam 둘레(본문 ring) m | 0.4021 | 0.3701 |
| 목 seam 둘레(헤드 ring) m | 0.4092 | 0.3573 |
| 목 seam 평균 반지름 m | 0.0611 | 0.0536 |

- 헤드 GLB의 목ring 둘레와 본문 ring 둘레 차이는 헤드 세션 컷 규격(평면 위쪽 행을 clamp)과 본문 규격(아래쪽 행을 clamp)의 경계 행 차이다. seam 평면 좌표·중심·반지름은 위 표와 build_meta.json에 기록했고, 헤드 GLB를 얹을 때는 표의 translation만 적용한다.

## 실측 비례·치수 (계획 §4)

| 항목 | 정호 | 레나 | 합격 범위 |
|---|---|---|---|
| 명목 신장(발바닥~머리정수리) m | 1.7200 | 1.5700 | 정호 1.72±0.01 / 레나 1.57±0.01 |
| GLB AABB 높이(목 절단면까지) m | 1.4761 | 1.3359 | 명목 신장 - 헤드 절단 위 높이 |
| GLB min.y m | 0.00000 | 0.00000 | 0±0.002 |
| GLB x 중심 m | 0.000000 | 0.000000 | 0±0.002 |
| 두신비(명목 신장/헤드 face_h) | 7.239 | 7.149 | 7.1~7.5 |
| 어깨너비/머리폭 | 2.354 | 2.146 | 남 2.2~2.5 / 여 2.0~2.3 |
| 팔 길이 비(어깨관절~손끝/명목 신장) | 0.440 | 0.442 | 0.43~0.46 |
| 다리 길이 비(가랑이~발바닥/명목 신장) | 0.475 | 0.474 | 0.47~0.50 |
| 삼각형 수 | 101368 | 99868 | - |
| 정점 수(UV 분할 후) | 52169 | 51408 | - |
| 리그 관절 수 | 104 | 104 | >=20 + 손가락 |

- 측정 정의: 두신비는 헤드 세션 face_h_m(정호 0.2376, 레나 0.2196) 기준. 어깨너비는 표준 리그 joint-l-shoulder 큐브 중심 x의 2배, 머리폭은 절단면 위 두부 정점 bbox 폭. 팔 길이는 joint-l-shoulder -> joint-l-elbow -> joint-l-hand -> joint-l-finger-3-4 거리 합. 다리 길이는 가랑이(|x|<0.05 dm 중심선 최저 정점)에서 발바닥 min.y까지.

## 리그·스킨

- 표준 리그(rigs/standard/rig.default.json)의 신체 본 104개(얼굴 본 59개 제외): breast.L, breast.R, clavicle.L, clavicle.R, finger1-1.L, finger1-1.R, finger1-2.L, finger1-2.R, finger1-3.L, finger1-3.R, finger2-1.L, finger2-1.R, finger2-2.L, finger2-2.R, finger2-3.L, finger2-3.R, finger3-1.L, finger3-1.R, finger3-2.L, finger3-2.R, finger3-3.L, finger3-3.R, finger4-1.L, finger4-1.R, finger4-2.L, finger4-2.R, finger4-3.L, finger4-3.R, finger5-1.L, finger5-1.R, finger5-2.L, finger5-2.R, finger5-3.L, finger5-3.R, foot.L, foot.R, head, lowerarm01.L, lowerarm01.R, lowerarm02.L, lowerarm02.R, lowerleg01.L, lowerleg01.R, lowerleg02.L, lowerleg02.R, metacarpal1.L, metacarpal1.R, metacarpal2.L, metacarpal2.R, metacarpal3.L, metacarpal3.R, metacarpal4.L, metacarpal4.R, neck01, neck02, neck03, pelvis.L, pelvis.R, root, shoulder01.L, shoulder01.R, spine01, spine02, spine03, spine04, spine05, toe1-1.L, toe1-1.R, toe1-2.L, toe1-2.R, toe2-1.L, toe2-1.R, toe2-2.L, toe2-2.R, toe2-3.L, toe2-3.R, toe3-1.L, toe3-1.R, toe3-2.L, toe3-2.R, toe3-3.L, toe3-3.R, toe4-1.L, toe4-1.R, toe4-2.L, toe4-2.R, toe4-3.L, toe4-3.R, toe5-1.L, toe5-1.R, toe5-2.L, toe5-2.R, toe5-3.L, toe5-3.R, upperarm01.L, upperarm01.R, upperarm02.L, upperarm02.R, upperleg01.L, upperleg01.R, upperleg02.L, upperleg02.R, wrist.L, wrist.R
- 손가락 5지×3절(양손, finger1..5-1..3)+중수골 4(metacarpal1..4), 발가락 5지(양발, toe1..5-1..3), 팔/다리/척추/목 본 포함.
- 웨이트: weights.default.json에서 얼굴 본 제외 후 정점당 상위 4개만 남기고 재정규화(합 1). 실측 최대 영향 4, 최소 1, 정점 가중치 합 범위 [1.000000, 1.000000].
- 테스트 포즈 애니메이션 testpose(24 fps, 0~1.0 s): frame 0/24 rest, frame 12에서 팔꿈치 굽힘 1.57 rad (90°), 왼 무릎 굽힘 1.10 rad, 목·머리 yaw 합 0.60 rad + tilt 0.08 rad.
- 변형 검사 jeongho: 유한=true, 최대 정점 변위 0.6845 m (정점 23009, finger3-3.R:1.00). edge stretch [0.1955, 2.6247] — 1.5 초과 120/103603 엣지(0.12%), 0.5 미만 112. 삼각형 붕괴(면적<1e-12) 0, 면적비 [0.147, 2.607], 최소 면적비 부위 lowerarm01.R.
  - jeongho 최대: ratio=2.6247, rest=1.52 mm -> posed=3.99 mm, mid_hw=(-0.0391, 1.4761, -0.0658), A={neck02:0.44, spine01:0.22, neck01:0.22, head:0.13}, B={neck02:0.45, head:0.21, neck01:0.18, spine01:0.16}
  - jeongho 2위 최대: ratio=2.1411, rest=8.11 mm -> posed=17.37 mm, mid_hw=(-0.3974, 1.1786, -0.0641), A={lowerarm01.R:0.56, upperarm02.R:0.44}, B={lowerarm01.R:0.83, upperarm02.R:0.17}
  - jeongho 최소: ratio=0.1955, rest=12.68 mm -> posed=2.48 mm, mid_hw=(0.3784, 1.1845, -0.0454), A={upperarm02.L:0.52, lowerarm01.L:0.48}, B={lowerarm01.L:0.54, upperarm02.L:0.46}
  - jeongho 2위 최소: ratio=0.1955, rest=12.68 mm -> posed=2.48 mm, mid_hw=(-0.3784, 1.1845, -0.0454), A={upperarm02.R:0.52, lowerarm01.R:0.48}, B={lowerarm01.R:0.54, upperarm02.R:0.46}
- 변형 검사 lena: 유한=true, 최대 정점 변위 0.5863 m (정점 20257, finger3-3.R:1.00). edge stretch [0.1114, 2.3876] — 1.5 초과 94/102083 엣지(0.09%), 0.5 미만 82. 삼각형 붕괴(면적<1e-12) 0, 면적비 [0.083, 2.209], 최소 면적비 부위 upperleg02.L.
  - lena 최대: ratio=2.3876, rest=2.24 mm -> posed=5.34 mm, mid_hw=(-0.0156, 1.3359, -0.0516), A={neck02:0.47, spine01:0.42, neck01:0.05, clavicle.R:0.05}, B={neck02:0.53, spine01:0.34, head:0.08, neck01:0.05}
  - lena 2위 최대: ratio=2.1390, rest=10.73 mm -> posed=22.95 mm, mid_hw=(-0.3677, 1.0426, -0.1270), A={upperarm02.R:0.74, lowerarm01.R:0.26}, B={lowerarm01.R:0.57, upperarm02.R:0.43}
  - lena 최소: ratio=0.1114, rest=6.30 mm -> posed=0.70 mm, mid_hw=(0.1451, 0.4326, -0.1261), A={upperleg02.L:0.56, lowerleg01.L:0.44}, B={upperleg02.L:0.65, lowerleg01.L:0.35}
  - lena 2위 최소: ratio=0.1331, rest=6.67 mm -> posed=0.89 mm, mid_hw=(0.1559, 0.4345, -0.1256), A={upperleg02.L:0.56, lowerleg01.L:0.44}, B={upperleg02.L:0.65, lowerleg01.L:0.35}
- 복장 파트 변형 최악 jeongho: stretch=body 2.625, pants 1.668, sleeves 1.574, shearling_collar 1.197 / min_area_ratio=body 0.147, pants 0.165, sleeves 0.175, scarf_loop 0.876
- 복장 파트 변형 최악 lena: stretch=body 2.388, leggings 1.694, sleeves 1.498, scarf_loop_dk 1.180 / min_area_ratio=leggings 0.083, body 0.127, sleeves 0.385, scarf_loop 0.870
- 포즈 변형 판정(복장 포함 전체 메시): 붕괴·찢김 없음(정상 LBS 압축·신장). edge stretch max 정호 2.6247 / 레나 2.3876 (<3.0), min area ratio 정호 0.1466 / 레나 0.0829 (>0.05), 붕괴 삼각형 0. 최대 stretch는 목 절단면 ring 경계와 팔꿈치 바깥쪽 전환 엣지에서 발생하고, 최소 면적비는 팔꿈치 안쪽·무릎 LBS 압축(레나 leggings 포함)에서 발생한다. 슬리브는 팔 체인을 따라 절차적 튜브로 생성하고 팔꿈치 웨이트 대역을 ±0.30 m로 넓게 분산해 기존 바디 표면 파생 셸의 접힘 핀치(면적비 붕괴·국소 7배 신장)를 제거했다.

## GLB 계약·md5

- jeongho_body.glb: 3681680 B, md5 499e21407feb177ebfb76efb23c65631, tris=101368, verts=52169, prims=2, materials=2, textures=2, joints=104, extensionsUsed/Required=0/0, buffers=1, images=2(임베드 PNG ['jeongho_skin:512x512:image/png', 'jeongho_outfit_atlas:512x512:image/png']), samplers=1(9729), skins=1, animations=['testpose'], bounds min=[-0.62935, 0.0, -0.33371] max=[0.62935, 1.4761, 0.26212], ok=true
- jeongho GLB 계약 체크: ok extensions_zero(used=0 required=0 extension_keys=0); ok single_embedded_buffer(buffers=1 uri=0 byteLength=3587900 bin=3587900); ok embedded_png_images(images=2 [jeongho_skin:512x512:image/png, jeongho_outfit_atlas:512x512:image/png]); ok images_two_512_png(count=2 dims=[(512, 512), (512, 512)]); ok textures_count(textures=2); ok texture_sources_valid(texture_sources_ok=True textures=2); ok materials_two_textured(materials=2 [jeongho_skin_mat:True, jeongho_outfit_mat:True]); ok sampler_filter_9729(samplers=1 minFilter=[9729] magFilter=[9729]); ok no_sparse_accessors(accessors=289 sparse=False); ok primitive_attributes(prims=2 [p0:mat=0:attrs=['JOINTS_0', 'NORMAL', 'POSITION', 'TEXCOORD_0', 'WEIGHTS_0']:idx=True; p1:mat=1:attrs=['JOINTS_0', 'NORMAL', 'POSITION', 'TEXCOORD_0', 'WEIGHTS_0']:idx=True]); ok no_joints1_weights1(forbidden_attr=False); ok skin_present(skins=1 joints=104 ibm=True); ok skin_joints_104(skins=1 joints=104); ok animation_testpose(animations=['testpose'] channels=[312] duration=1.000); ok weights_normalized_joints_valid(verts=52169 sum=[1.000000,1.000000] comp=[0.00000,1.00000] min_pos=0.00010 influences=[1..4] zero=0 max_joint=103 joints=104); ok position_finite_bounds(min=[-0.62935, 0.0, -0.33371] max=[0.62935, 1.4761, 0.26212]); ok indices_valid(prims=2 indices=[p0:55044,p1:249060] triangles=101368 verts=52169); ok normals_valid_accessors(prims=2 all NORMAL VEC3 float count==POSITION); ok texcoord0_valid_accessors(prims=2 all TEXCOORD_0 VEC2 float count==POSITION); ok primitives_two(prims=2)
- lena_body.glb: 3634876 B, md5 7f516708f633ede57015832f00d19d58, tris=99868, verts=51408, prims=2, materials=2, textures=2, joints=104, extensionsUsed/Required=0/0, buffers=1, images=2(임베드 PNG ['lena_skin:512x512:image/png', 'lena_outfit_atlas:512x512:image/png']), samplers=1(9729), skins=1, animations=['testpose'], bounds min=[-0.59496, 0.0, -0.24737] max=[0.59496, 1.33589, 0.21449], ok=true
- lena GLB 계약 체크: ok extensions_zero(used=0 required=0 extension_keys=0); ok single_embedded_buffer(buffers=1 uri=0 byteLength=3540524 bin=3540524); ok embedded_png_images(images=2 [lena_skin:512x512:image/png, lena_outfit_atlas:512x512:image/png]); ok images_two_512_png(count=2 dims=[(512, 512), (512, 512)]); ok textures_count(textures=2); ok texture_sources_valid(texture_sources_ok=True textures=2); ok materials_two_textured(materials=2 [lena_skin_mat:True, lena_outfit_mat:True]); ok sampler_filter_9729(samplers=1 minFilter=[9729] magFilter=[9729]); ok no_sparse_accessors(accessors=292 sparse=False); ok primitive_attributes(prims=2 [p0:mat=0:attrs=['JOINTS_0', 'NORMAL', 'POSITION', 'TEXCOORD_0', 'WEIGHTS_0']:idx=True; p1:mat=1:attrs=['JOINTS_0', 'NORMAL', 'POSITION', 'TEXCOORD_0', 'WEIGHTS_0']:idx=True]); ok no_joints1_weights1(forbidden_attr=False); ok skin_present(skins=1 joints=104 ibm=True); ok skin_joints_104(skins=1 joints=104); ok animation_testpose(animations=['testpose'] channels=[312] duration=1.000); ok weights_normalized_joints_valid(verts=51408 sum=[1.000000,1.000000] comp=[0.00000,1.00000] min_pos=0.00010 influences=[1..4] zero=0 max_joint=103 joints=104); ok position_finite_bounds(min=[-0.59496, 0.0, -0.24737] max=[0.59496, 1.33589, 0.21449]); ok indices_valid(prims=2 indices=[p0:54612,p1:244992] triangles=99868 verts=51408); ok normals_valid_accessors(prims=2 all NORMAL VEC3 float count==POSITION); ok texcoord0_valid_accessors(prims=2 all TEXCOORD_0 VEC2 float count==POSITION); ok primitives_two(prims=2)
- 빌드 2회 md5 동일은 stage3/smoke_teaser_body.sh가 run/teaser_body_smoke_build{1,2}에서 재빌드해 현재 assets/teaser/body와 비교한다.

## 재현·검증 명령

```bash
blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py
cd stage3 && bash smoke_teaser_body.sh
```

## 스모크 실행 기록 (실측 1회, 2026-12-16, Blender 5.3.0 headless / Apple Silicon)

- `cd stage3 && bash smoke_teaser_body.sh` → 마지막 줄 `TEASER BODY OK` (exit 0; wall 시간·프레임 md5는 실행 회차의 스모크 로그와 stage3/artifacts/teaser_body/{result.json,summary.json} 참조).
- 빌드 2회 md5 동일·assets 일치: 스모크가 run/teaser_body_smoke_build{1,2}에서 재빌드해 현재 assets/teaser/body와 비교한다.
- hwagent: 13컷 1920×1080, 2회 렌더 13/13 md5 일치·13컷 distinct·픽셀 sanity 13/13·result status=done, 샷 순서 jh_front, jh_threequarter, jh_side, jh_back, lena_front, lena_threequarter, lena_side, lena_back, jh_detail, lena_detail, glove_closeup, boots_detail, test_pose_pair.
- 산출물 복사: artifacts/teaser_body/{frame_0000..0012.png,result.json,summary.json}.

## 한계 (미검증)

- 헤드/얼굴/머리카락/안경/귀걸이/머리띠는 헤드 세션 범위로 제외(목 절단면 위 없음).
- 절차적 클레이 근사: 천·주름 물리 시뮬레이션 없음. 의상은 로프트 껍질·튜브·밴드·클러스터 조합이며, 슬리브는 팔 체인 튜브 + 넓은 팔꿈치 웨이트 대역(±0.30 m)으로 LBS 압축을 억제했다.
- 어깨 요크가 넓고 구조적인 편(정호·레나 모두 어깨선이 각지게 넓어 보일 수 있음), 후드·양털 칼라·칼라 밴드·소매 이음새는 절차적 근사다. 부츠 앞코·어깨 실루엣은 단순화된 클레이 조형이다.
- 메인 13프레임 시각 검수(2026-12-16): 어깨·겨드랑이 배경 비침 0, 누드 부위 미노출, 손목 피부 노출 0, 떠 있는 실선 0, 목 둘레 평판/뾰족 어깨 없음 확인.
- 레나 뒷목 스카프 루프가 두툼한 캡슐처럼 보인다(절차적 근사).
- 실제 헤드 GLB와의 조립 렌더는 헤드 세션 산출물 소유라 이 트랙에서 검증하지 않음(배치 계약 수치만 기록).
- 테스트 포즈는 한 프레임(팔꿈치 90°·왼 무릎 1.10 rad·목 0.60 rad + tilt 0.08 rad)만 검증. 90° 초과 굴곡·완전 쪼그림·걷기/달리기 관통은 미검증.
- hwaro 프리뷰는 클레이 1920x1080 13컷, 8-bit finish 경로(tonemap none·bloom 0)로 128MiB 텍스처 예산을 지킴. 실제 피부·의상 최종 품질 판정은 사용자/검수 대기.
- MPFB2 height/muscle/weight 매크로 전체 조합 대신 헤드 세션 두부 타깃 + 선택 전신 타깃 + 목 seam 피벗 수직 스케일 보정을 사용(근거 수치는 build_meta.json).
