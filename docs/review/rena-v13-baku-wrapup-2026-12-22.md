# rena-v13 Baku 제작 중단 정리 (2026-12-22)

상태: 사용자 결정으로 여기서 마무리한다. 본 문서는 커밋에 포함되는 유일한 결과 정리이며, 제작 산출물(`baku/`)은 gitignore 대상이라 저장소에 들어가지 않는다(로컬 보존).

## 계보 요약

- v12 계보 폐기(사용자 결정) 후 Baku 스파이크(S1–S4)로 제작 경로 확정: Baku 스컬프트 + hwaro WebGPU 렌더.
- 본편 M1d(파라메트릭 두상) → M2b(눈 G2 통과) → M3c(헤어) → M1e–M1j 얼굴·헤어 보정. 그러나 reviewer 검수에서 기존 지표(visible/cheek·nose/eye)가 실제 대상을 재지 않음이 확인됐다(묻힌 크라운 정점, Head 띠 폭).
- 개정 계획 승인 → G0 측정 재정의(F1–F6 v2.0, 대조 테스트 T1–T7 통과, 메인 재실행 일치).
- P1 프로토타입: 1a 단일 매스(헬멧·비대칭) 기각, 1b 시트 클럼프(분리 리본·크라운 구멍) 기각.
- P1' 재설계: H-A 겹침 로브(분리 기둥·틈) 기각, H-B join→remesh8 `open surface exceeds a voxel` 1회 실패로 폐기.
- P1'' 방향 전환: Head 파생 오프셋 클로즈드 쉘 + 스컬프트. P0 프로브에서 crease 굴착 실측 동작 확인(해석적 분기 미사용). 단일 HairShell 연속 완성 — 틈·구멍 없는 첫 성공. 단 F2render 0.816(기준 .95–.99 미달, 직선 저헤어라인·decimate serration), 스커트 납작 패널 잔존으로 조건부 이월 판정 대기 중 사용자 결정으로 중단.

## 보존 산출물 (로컬, gitignore)

- 최종 쉘 후보: `baku/rounds-m1n/S/cand_s_final.glb` (md5 `d5994349…`, 141,232 tris, CONTRACT True, F4render L .158/R .393 충족, F2render 0.816 미달)
- 측정 도구 v2.0: `baku/rounds-m1k/scripts/measure_face_v2.py`·`sample_skin_v2.py`
- 라운드 기록: `baku/rounds-m1{ihjklmn}/` 각 REPORT·로그·스냅샷. 원본 기준선(m1i/m1j) 해시는 전 과정 불변 확인.

## 핵심 교훈

1. 통과 수치는 측정 대상이 실제 표면인지 검증(대조 테스트) 후에만 쓴다.
2. 원시 기하를 머리에 붙이는 방식은 비대칭·틈·정렬 실패가 반복됐고, Head에서 파생한 쉘만 연속성을 달성했다.
3. Baku GPU remesh는 열린 표면에서 실패하므로(`open surface exceeds a voxel`) join→remesh 경로는 사전검사·재질 사전배정에도 취약하다.

## 재개 시 다음 명령

1. G1'' 판정: 쉘 방식 조건부 이월 여부(2-B 합격조건: 아치형 헤어라인·스커트 곡률·F2 재잠금).
2. 2-A Head 자체 치수(head/cheek 1.25–1.35 등) → 2-B 쉘 재파생(G_hair) → 2-C 코 2b bridge 마감·눈썹·흰자(G_mid) → 2-D 피부 UV → 2-E 동결(G_head).
3. 설계 정본: `docs/design/rena-v13-baku-revision-plan-2026-12-21.md` (§2 P1'' 포함, §4.3 예외 문안).
