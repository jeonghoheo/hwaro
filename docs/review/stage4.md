# Stage 4 검수 기록 — 회귀 게이트·텍스처 v2·2데몬 동시성 (2026-12-14)

설계: `docs/design/stage4-plan.md`. 이전: `docs/review/stage3.md`.
판정: **합격** — 1차 검수 수정필요 4(중간 2·낮음 2) → 전건 수정 → 재검수 4/4 닫힘, 신규 지적 0.

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| S4-A 회귀 baseline | `stage3/regress.sh`, `stage3/baseline/manifest.json`(4씬) | `BASELINE OK (4)` 연속 2회 · manifest 임시 변조 → `DIFF scene=gltf frame=0007` + `BASELINE DIFF (1)` → 원복 |
| S4-B 밉 | engine.rs 밉 blit 체인 | `mip_levels=10`(512px), 축소 고주파 \|dL\| **53.48 → 8.22**(84% 감소) |
| S4-B sRGB | `Rgba8UnormSrgb` 옵트인 | 밝기 142.9 → 108.1(0.756), 블랙 프레임 아님 |
| S4-B detail | group1 4바인딩, uv×2 repeat | 밴드비 **0.0616** vs 기대 (58/235)²=0.0609 |
| S4-B 조합 | {mip,srgb} · sRGB base+detail | 톤비 0.623 vs 자산 기대 0.622 · 밴드비 0.0105 vs EOTF 기대 0.0126(이중감마 0.0609와 구분) |
| S4-C C1 | 살아있는 소켓 거부 | 두 번째 데몬 exit=2 `SOCKET IN USE … (pid=…)`, 소켓 보존, 첫 데몬 ping `{"ok":true,"pong":true,"pid":7782}` |
| S4-C C2 | root pid 락(create_new) | 같은 root exit=2 `ROOT IN USE (pid=8557)`, 정상 종료 시 락 제거 |
| S4-C C3 | 2데몬 병행 | 동시 렌더 md5 = 직렬 참조 md5(4프레임 전부) |
| 계약 7종 | `tear/contract/concurrency.tear.ts` | `TEAR CONTRACT OK (7)` |

## 최종 게이트 (2026-12-14 메인 실측)

| 명령 | 결과 |
|---|---|
| `bash stage3/regress.sh` | `BASELINE OK (4)` |
| `bash stage3/smoke_multitex.sh` | `MULTITEX SMOKE OK` |
| `bash stage3/tear/run.sh` | `TEAR CONTRACT OK (7)` (5/5 파일, 7계약) |
| `git status` 범위 | 금지 파일(store/mcp/glb·기존 scenes·기존 스모크 본체) 변경 0 |

## 검수 이력

1차(reviewer, 2026-12-14): 수정필요 4.

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 중간 | regress.sh가 ffmpeg 빌드 차이에도 MP4 md5를 하드 실패시킴(설계 §1 위반) | `ff_same` 대조 → 다르면 WARN, 같으면 하드 게이트 |
| 2 | 중간 | root 락이 read→write라 같은 root 동시 기동 시 둘 다 성공 가능 | `OpenOptions::create_new` 원자 생성 + AlreadyExists에서만 생존 판정, 2회 후 `LOCK CONTENDED` exit 2 |
| 3 | 낮음 | {mip,srgb} 조합 미검증(blit sRGB 파이프라인 미실행) | multitex 프레임 5 추가, `mip_levels`·포맷·고주파 감소 assert |
| 4 | 낮음 | sRGB base+detail 미검증 | 프레임 6 추가, EOTF 기대값 계산·이중감마와 구분 |

2차(reviewer): 4건 전부 `ok=true`, 신규 지적 0.

## 남은 미검증

- 소켓 프로브→bind 사이 TOCTOU 창(그 창에서는 bind 실패로 끝나 첫 데몬 소켓은 보존 — 코드 확인, 경합 재현은 미실행).
- pid 락이 다른 사용자 소유 root에서 `kill -0` 권한에 걸릴 수 있음(미검증).
- 텍스처 배열·큐브맵·압축 포맷은 범위 밖(설계 §2 비목표).
- Stage 5 방향 미정(설계 §6).
