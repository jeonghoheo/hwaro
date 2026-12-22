# 레나 v13 — Baku 본편 제작 스펙 (2026-12-21)

## 0. 경위와 결정

- v7~v9 반려, v10·v11 방식 지적, v12 보류 (절차 빌더 한계). 방향 전환 논의 끝에 Baku 스파이크를 실행했고, 사용자 판정으로 **Baku 채택**을 확정했다 (2026-12-21, AI-personal-memory DECISIONS/NOW 기록).
- 스파이크 실측 근거: 설치 ba 0.7.5(서명 검증) → 웜 세션 ping/재연결 성공; v12 빌더 기준선 46.87s(alt 빌드, GLB md5 c10321a9… 결정론 재현) 대비 Baku 라운드 edit→preview 0.17~3.9s; 조각→리메시→GLB→hwaro 웹 렌더 종단 동작; 최종 GLB 113,024 tris·extensionsUsed 없음·임베드 텍스처 0.302MiB 계약 통과. 후보 품질은 v12 대비 후퇴(눈·머리·락)였으나 속도 우위를 근거로 본편 제작에서 확보하기로 했다.
- 채택 조합: **조각은 Baku/Blender 대화형 세션, 최종 렌더·애니메이션은 hwaro WebGPU**. Cycles는 제외 확정 (팬리스 M1 16GB에서 288프레임 비현실적이며 최종 렌더가 웹이라 격차 측정이 합격 판정에 불필요). 재도입은 렌더러 천장이 병목으로 의심될 때만 별도 승인.

## 1. 원칙

- 클린룸 유지: Baku는 도구로 사용하되 소스 참조·복제 금지. Baku 생성 스크립트·.blend·로그는 제작 폴더 안에만 두고 hwaro 소스·빌더로 복사하지 않는다.
- tier-2(script.run Psychoscript JS) 사용처는 전수 기록한다. tier-1 native 명령만으로 되는 단계와 구분한다.
- v12 자산 보존: `stage3/assets/teaser/clay/rena_clay.glb`(md5 c10321a9…)·v12 첫 컷 PNG(ef9509ec…)는 대체 게이트(M6-publish) 전까지 무수정.
- 판정은 Blender 프리뷰가 아니라 hwaro 웹 렌더 결과로만 한다 (workbench 색 드리프트).
- 커밋·푸시는 사용자 몫. 본편 작업은 `feat/clay-rena-v7`에서 분기한 새 워크트리/브랜치(예: clay-rena-v13)에서 진행한다 (M0에서 확정).

## 2. 범위

In: 레나 헤드 본편 → 흉상 연결 → (범위 승인 시) 정호 확장. 각 단계 GLB 계약·hwaro 대조·사용자 판정 게이트.
Out: clay night 통합(GLB 로더 없음, 별도 과제), Cycles 렌더, hwaro 엔진 수정, v12/v11/v10 빌더 수정.

## 3. 마일스톤

| M | 목표 | 합격 기준(측정) | 롤백 |
|---|---|---|---|
| M0 기준선·작업장 | 워크트리 분기, md5 기준선 기록(00-baseline.txt), check_glb 고정, v12 씬 파라미터·얼굴 크롭 rect 고정 문서화, 스모크 골격(베이스라인 OK 확인) | v12 GLB/PNG md5 불변 확인 | 새 워크트리 삭제로 원복 |
| M1 헤드 기준형 | 긴 타원 얼굴형, 코끝 분리 구, 납작한 귀 해소. 형태 동결 후 UV | tris ≤160,000, 계약 True, degenerate 0, bounds 비율 기록, hwaro 1080p 후보컷 + 사용자 승인 G1 | M0/직전 승인 스냅샷 |
| M2 눈 | 초승달 흰자·적갈 홍채 → 헤이즐 (흰자 노출 최소, 홍채·림·동공 비율, 부분 눈꺼풀) | hwaro 렌더로 헤이즐 판독, 계약 유지, 사용자 승인 G2 | M1 승인 스냅샷 |
| M3 머리카락 | 붉은 헬멧·짧은 락 돌기 → 가닥 분리·드레이프 (가는 taper tube 다수, 크라운 축소·하강) | tris ≤160,000, 계약 True, 사용자 승인 G3 | M2 승인 스냅샷 |
| M4 피부·텍스처 마감 | 회녹 얼룩 해소. UV 후 bake.maps 시험 → 실패 시 v12 clay_skin 계열 결정론 텍스처로 교체 | 임베드 총량 ≤32MiB 목표(캡 128MiB), texture_bytes 기록, 얼룩 없음 사용자 확인, 계약 True | M3 승인 스냅샷 |
| M5 헤드 확정·대조 | GLB 동결, 5단 대조 시트(v12 1080p | v13 1080p | 양쪽 얼굴 크롭 | Ref ref2_front_crop_1024·ref2_crop_1024·ref1_27.0), 검수 문서에 "사용자 시각 승인 대기" 칸 | 계약·hwaro 수치 전수 기록, 사용자 승인 G_head | M4 승인 스냅샷 |
| M6 흉상 연결 | 목·어깨·의상 연결 (헤드 동결 후 부품 추가, 헤드 스냅샷 무변경) | 흉상 GLB tris ≤300,000, 계약 True, v12 원 SHOT 대조 시트, 사용자 승인 G_bust | M5 승인 GLB |
| M6-publish | v12 자산 대체 (조건 충족 시 1회) | 전제: G_head·G_bust 승인 + smoke_teaser_clay_rena_v13.sh 신규 CLAY RENA SMOKE OK + regress.sh BASELINE OK (4) 유지 + v12 아카이브 보존/md5 복원 | 백업 md5 복원 |
| M7 정호 확장 | 범위 승인(G_scope) 후 M1~M5 재사용 | M5 동일 검사 + 정호 대조 시트 + 승인 | 정호 폴더 삭제로 원복 |

라운드 운영: 1라운드 = 스냅샷(.blend) + 프리뷰 PNG(640x480 workbench 고정 뷰) + rounds.tsv 벽시계. 형태 변경 라운드만 heavy(변위→remesh→decimate), 이후 UV·재질. 같은 접근 2연속 실패 시 접근 1회 변경 → 그래도 실패 시 중단·보고 (M당 라운드 상한 초안 25회, 미확정).

## 4. 남은 결함 매핑 (R14 후보 기준)

- 긴 타원 얼굴형 → M1 (재비율 sculpt, 동결 후 remesh/UV)
- 코끝 분리 구 → M1 (voxel remesh union 단일 표면화; R14의 0.104mm smooth 같은 no-op 반복 금지)
- 납작한 귀 → M1 (두께 있는 셸·돌출)
- 초승달 흰자·적갈 홍채 → M2 형상 + M4 색 확정 (hwaro 렌더 반복)
- 붉은 헬멧·짧은 락 → M3
- 회녹 얼룩 → M4 (형상 완전 동결 후에만 텍스처 교체)

## 5. 대조·판정 구조

- 씬 통제: v12 씬 파라미터 고정 — GRADE(aa2·ACES·bloom 0.46·vignette 0.22), LIGHT(옆쪽 웜 키 1.45, ambient 0.36), hw.kit.clay(toon bands3·grain 0.075·rim 0.50). 헤드 비교 SHOT은 스파이크 확정값(pos [0.30,0.30,2.62], look [0,0.06,0], scale 0.44), 흉상은 v12 원 SHOT. 변경 허용은 GLB 경로와 배치뿐.
- 마일스톤 게이트: 수치 검사 → hwaro 첫 컷 PNG 경로 + 달라진 점 3줄 → docs/review 검수 문서("사용자 시각 승인 대기" 필수) → 사용자 승인. 승인 없으면 다음 M 착수 금지.
- 비결정성 대체 계약: 대화형 세션은 md5 동일 계약 대신 라운드별 .blend+GLB+PNG+rounds.tsv+md5 보존으로 재현성을 확보한다.

## 6. 리스크

- 재질 슬롯 소실(replace된 메시): 매 익스포트 전 MISSING 검사 필수.
- non_manifold 증가(스파이크 92, 눈꺼풀 셸): 감시, 계약 실패 시 중단·롤백.
- 계약·예산 위반(extensions/외부 참조/텍스처 총량) 1회 발생 시 즉시 중단·직전 스냅샷 롤백.
- remesh는 manifold 베이스 필수(UV심 메시 실패 실증). 같은 접근 2회 실패 규칙 적용.

## 7. 추정 (미확정)

- 스파이크 라운드 벽시계: tier-1 편집 0.17~0.53s, heavy(remesh 포함) 약 3.9s, hwaro 후보 렌더 400~728ms.
- 라운드 수 추정(전부 미확정): M1 8–15, M2 4–8, M3 8–20, M4 3–8, M6 10–25. 실제 기간은 스크립트 작성 시간과 사용자 게이트 대기가 지배한다.
