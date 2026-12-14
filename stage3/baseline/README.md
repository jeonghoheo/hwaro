# baseline/ — stage3 회귀 기준선 (regress baseline)

`manifest.json`은 2026-12-14에 현재 `target/release/hwarod` 바이너리로 4개 기존 씬을 렌더해 고정한 픽셀 기준선이다.

## 고정 파라미터 (각 스모크와 동일)

| scene | script | width×height | frames | fps | seed |
|---|---|---|---|---|---|
| kit | `scenes/kit_scene.js` | 320×240 | 120 | 24 | 20260101 |
| gltf | `scenes/gltf_scene.js` | 320×240 | 48 | 24 | 20260101 |
| postfx | `scenes/postfx_scene.js` | 320×240 | 120 | 24 | 20260101 |
| texlight | `scenes/texlight_scene.js` | 320×240 | 24 | 24 | 20260101 |

파라미터는 `smoke.sh`(kit) / `smoke_gltf.sh` / `smoke_postfx.sh` / `smoke_texlight.sh`의 `create_session` 호출부와 같다. 스모크와 값이 다르면 이 기준선은 스모크를 대변하지 못한다.

## 사용법

```bash
cd stage3
bash regress.sh              # 재렌더 후 대조. 마지막 줄: BASELINE OK (4) | BASELINE DIFF (n) | BASELINE ERROR (..)
bash regress.sh --png-only   # MP4 md5를 무시하고 PNG md5만 비교
BLESS=1 bash regress.sh      # 기준선 재캡처(재-bless). 마지막 줄: BASELINE BLESSED (4)
```

- 자기 전용 데몬: root `run/regress`, socket `run/regress.sock`. 개발용 `run/hwaro.sock`은 건드리지 않는다.
- 산출물: `artifacts/regress/<scene>/{frame_%04d.png,anim.mp4}` — 매 실행마다 이 경로만 `rm -rf`로 새로 만든다. 다른 스모크의 `artifacts/{gltf,postfx,texlight,j*}`는 읽지도 지우지도 않는다.
- 재빌드는 하지 않는다. `target/release/hwarod`/`smoke_client`가 없으면 `BASELINE ERROR (no binary)`로 멈춘다.

## 판정

- `BASELINE OK (4)`: 4씬 전부 기준선과 PNG md5·bytes, MP4 md5·bytes, 파라미터가 일치.
- `BASELINE DIFF (n)`: n개 씬이 다름. `DIFF scene=<scene> frame=<n> baseline md5=.. now md5=..` 줄로 어느 씬/프레임인지 출력(씬당 첫 불일치 포함 전부).
- `BASELINE ERROR (..)`: 기준선 없음, 렌더 실패, 바이너리 없음 등 판정 불가.

## MP4 주의

`mp4.md5`는 같은 머신 + 같은 ffmpeg 빌드에서만 재현된다(인코더가 플랫폼/빌드 의존). 다른 머신·ffmpeg으로 옮겼다면 `--png-only`로 PNG만 하드 게이트로 쓰고, 그 머신에서 `BLESS=1`로 기준선을 다시 캡처한다. `meta.ffmpeg`·`meta.hwarod_sha256`·`meta.captured_at`이 캡처 당시 환경을 기록한다.

## 재-bless 절차

의도된 렌더 변경(코드 수정으로 픽셀이 정당하게 바뀐 경우)만 재-bless한다:

1. `cd stage3 && BLESS=1 bash regress.sh` → `BASELINE BLESSED (4)`
2. `bash regress.sh` 두 번 연속 → 둘 다 `BASELINE OK (4)` (결정론 확인)
3. 변경 이유를 커밋 메시지/PR에 남긴다(이 저장소의 기준선은 사람이 승인한다).