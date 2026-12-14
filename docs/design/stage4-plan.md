# Stage 4 계획 — 회귀 게이트·재질 v2·2데몬 동시성 (2026-12-14)

상위 정본: `webgpu-daemon-design.md` §5. 이 문서는 **Stage 4의 범위·합격 기준·비목표**만 정한다.
출발 상태: Stage 3 완료(2026-12-13) — 스모크 5종 통과, 당시 tear 계약 6종. 검수 기록 `docs/review/stage3.md`.

## 0. 결론

Stage 4 = 세 단위. **공통 원칙은 옵트인(opt-in)** 이다 — 새 기능은 명시적으로 켤 때만 픽셀을 바꾼다.
그래야 S4-A(회귀 baseline)가 S4-B(재질)의 무효과를 증명하는 장치가 된다. 순서도 이 원칙에서 고정된다: **A를 먼저 캡처해야 B의 불변을 말할 수 있다.**

| 단위 | 내용 | 합격 기준 | 실패 시 |
|---|---|---|---|
| **S4-A** | 회귀 baseline: 현재 4씬의 PNG md5·프레임 수·MP4 md5를 `stage3/baseline/manifest.json`에 고정, `regress.sh`가 재렌더 후 대조 | `BASELINE OK (4)` · 2회 연속 동일 · 재-bless는 `BLESS=1`로만 | baseline을 손으로 고치지 않고 원인 조사 |
| **S4-B** | 텍스처 v2: 밉 체인+trilinear, sRGB 옵트인, 재질당 두 번째 텍스처(detail) | `MULTITEX SMOKE OK` + **`BASELINE OK (4)` 유지**(옵트인 무효과) | 기능을 빼고 옵트인 경계를 다시 긋는다 |
| **S4-C** | 2데몬 동시성: 살아있는 소켓·같은 root 거부, 다른 root+sock 2데몬 병행 | tear 계약 7종 `TEAR CONTRACT OK (7)` | 거부 규칙을 계약에서 빼고 문서에 한계로 남긴다 |

## 1. S4-A — 회귀 게이트

문제: 지금까지 "기존 씬 절대 바이트 불변"을 **사전 baseline이 없어** 한 번도 확인하지 못했다(`docs/review/stage3.md` 미검증 항목). 이후 모든 변경의 안전망이 없으면 매번 수동 비교다.

- 대상 4씬과 파라미터는 **각 스모크가 쓰는 값을 그대로** 쓴다(`kit 320×240/120`, `gltf 320×240/48`, `postfx 320×240/120`, `texlight 320×240/24`).
- manifest 필드: 씬별 `script, width, height, frames, fps, seed, png[].md5, mp4.md5, mp4.bytes` + 메타(`ffmpeg version, hwarod sha256, captured_at`).
- **하드 게이트 = PNG md5·프레임 수**. MP4는 같은 머신에서 md5까지, 다른 머신에서는 `mp4.md5` 불일치를 경고로만 낸다(ffmpeg 빌드 차이).
- `BLESS=1 bash regress.sh`만 manifest를 덮는다. 의도적 변경은 커밋 메시지에 이유를 남긴다.

## 2. S4-B — 재질 v2 (전부 옵트인)

| # | 기능 | API | 합격 기준(관찰 가능) |
|---|---|---|---|
| B1 | 밉 체인 + trilinear | `hw.kit.texture(path, {mip: true})` | 미설정 시 기존과 동일 픽셀. 설정 시 밉 체인 생성(로그 `mip_levels=N`), 축소 렌더에서 고주파 분산이 **유의하게 감소** |
| B2 | sRGB | `hw.kit.texture(path, {srgb: true})` | 포맷 `Rgba8UnormSrgb`. 미설정 시 기존 `Rgba8Unorm` 그대로 → baseline 불변 |
| B3 | 재질당 두 번째 텍스처 | `hw.kit.material({mesh, texture, detail})` | `detail`은 repeat 어드레스·uv×2로 샘플, 결과 = `base.rgb * detail.rgb`. 체커×체커 조합에서 **예상 픽셀값과 일치** |
| B4 | 한 씬 다중 텍스처 | 기존 `hw.kit.texture` 여러 장 + 메시별 `material` | 3메시 × 3텍스처에서 각 영역의 텍셀 통계가 기대와 일치 |

제약: 텍스처 바이트 예산 64MiB(`TEXTURE_CAP_BYTES`)는 **밉 체인 포함**으로 계산한다. 경로 구속은 `resolve_png` 규칙을 그대로 상속한다(새 파일 op 없음).
비목표: 큐브맵, 텍스처 배열, 압축 포맷(KTX2/Basis), glTF 머티리얼 확장.

## 3. S4-C — 2데몬 동시성

현재 코드는 기동 시 **소켓 파일을 무조건 unlink**한다(`main.rs` `stale socket removed`). 그래서 두 번째 데몬이 같은 소켓으로 뜨면 첫 데몬의 소켓을 지워 **살아있는 데몬이 도달 불가**가 된다. 계약으로 못 박는다.

| # | 상황 | 기대 |
|---|---|---|
| C1 | 살아있는 소켓에 두 번째 데몬 | `SOCKET IN USE` + exit≠0, **unlink 금지**, 첫 데몬 ping·렌더 정상 |
| C2 | 같은 `--root`, 다른 소켓 | `ROOT IN USE` + exit≠0(pid 락 `run/hwaro.lock`, 죽은 pid는 회수) |
| C3 | 다른 root + 다른 sock, 2데몬 병행 | 둘 다 렌더 성공, 같은 script+seed면 md5가 **직렬 참조와 동일** |

죽은 소켓(연결 거부)은 지금처럼 unlink 후 기동 — 복구 동작 불변. tear 계약은 6→7종이 되고 `run.sh`·README·설계 §9의 개수를 함께 고친다.

## 4. 비목표·리스크

- 비목표: 그림자, 블룸, 다중 카메라, glTF 머티리얼/스킨, 성능 최적화. 단 **320×240/120프레임 wall time ±10% 회귀는 금지**.
- 리스크 1: 밉 생성은 blit 패스가 필요하다(`RENDER_ATTACHMENT | TEXTURE_BINDING`). wgpu 31에서 포맷별 blit 호환을 확인해야 한다.
- 리스크 2: sRGB는 렌더 타깃·포스트FX 체인과 포맷이 어긋나면 이중 감마가 된다. **텍스처 샘플만** sRGB로 두고 타깃은 건드리지 않는다.
- 리스크 3: detail 텍스처는 파이프라인 변형을 하나 늘린다(텍스처 있음 + detail 있음). 변형 수를 3개로 제한한다(무텍스처/텍스처/detail).

## 5. 순서와 검증

1. S4-A 캡처(현재 코드) → `BASELINE OK (4)`
2. S4-B 구현 → `MULTITEX SMOKE OK` **그리고** `BASELINE OK (4)` 유지
3. S4-C 구현 → `TEAR CONTRACT OK (7)` + 기존 스모크 회귀
4. 검수 1패스(읽기 전용) → 지적은 국소 수정 1회

## 6. Stage 5 후보(미확정)

장면 완성도(그림자·블룸·톤매핑) / glTF 확장(머티리얼·스킨) / 성능(프레임 파이프라인 재사용·GPU 타이밍) / Rune 카드 실제 위젯 연동. 어느 것도 아직 수요 근거가 없다 — Stage 4 결과를 보고 정한다.
