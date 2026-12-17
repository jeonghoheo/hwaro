# ComfyUI SDXL 1장 스모크 실측 (2026-12-17)

- 목적: 기존 로컬 `~/ComfyUI` 0.48.0 + `sd_xl_base_1.0.safetensors`가 이 Mac(MacBookAir10,1 M1 8코어·16GB·macOS 27.0.1)에서 실제 생성되는지 1장으로 확인하고 시간·스왑 기록.
- **결과: 기능은 통과, 성능은 미흡.** 1024×1024·20스텝 1장 `427.64초(약 7분 8초)`, PNG 1장 저장·육안 확인(빨간 사과·나무 테이블). 완료 직후 스왑 6.06GB→12.59GB로 증가.
- 서버: `nohup .venv/bin/python main.py --port 8188`(추가 플래그 0, 기본), 로그 `/private/var/folders/_2/9sd9q9h55gv5f_rxs2d_rh7h0000gn/T/opencode/comfyui-smoke/server.log`. 테스트 후 PID 38910 종료, 8188 응답 없음 확인.

## 조건

| 항목 | 값 |
|---|---|
| 체크포인트 | `sd_xl_base_1.0.safetensors`(6,938,078,334 B, 기존 파일, 다운로드 0) |
| 프롬프트 | positive: `studio photo of a red apple on a light wooden table, soft window light, clean neutral background, sharp focus, high detail` / negative: `text, watermark, logo, blurry, low quality, deformed` |
| 해상도·배치 | `EmptyLatentImage` 1024×1024, batch_size 1 |
| KSampler | seed 20261217, steps 20, cfg 7.0, sampler `euler`, scheduler `normal`, denoise 1.0 |
| 출력 | `SaveImage` filename_prefix `sdxl_smoke_2026-12-17`, VAE는 체크포인트 내장 |
| API | `POST /prompt` → `GET /history/{id}` 폴링 → `GET /view`로 PNG 회수. prompt_id `b2d0db65-0228-4255-8fd0-fca17e4df179` |

## 실측 결과

| 항목 | 실측 |
|---|---|
| 실행 시간 | 로그 `Prompt executed in 427.64 seconds`; `execution_start`→`execution_success` 427,633 ms(7분 7.6초). 샘플링 progress 20/20 `06:18`(약 378초, 평균 18.95 s/it), 나머지 약 49.6초는 모델 로드·VAE 등 |
| 제출→완료 벽시계 | 별도 캡처 실패(측정 스크립트 문자열 오류로 결과 JSON 미기록) → **미측정**. 실행 로그 427.64초 기준 약 7분 8초+HTTP 오버헤드 |
| 출력 파일 | `~/ComfyUI/output/sdxl_smoke_2026-12-17_00001_.png`, 1,057,732 B, 1024×1024 PNG, md5 `aff89b8c233bf8565ce49c75e994b601`. `/view` 사본(임시 경로)과 md5 동일, 빨간 사과 이미지 육안 확인 |
| 디바이스 | `/system_stats` devices: `mps`, vram_total 17,179,869,184 B(16GiB) |
| 모델 로드(로그) | CLIP 1,560.80 MB(CPU), diffusion 4,897.05 MB loaded directly to GPU, VAE mps·bfloat16, `model weight dtype torch.float16`, model_type EPS, Using RAM pressure cache, Using split attention in VAE |
| 메모리 | 기동 직후 `/system_stats` ram_free 5,346,066,432 B(약 4.98GiB)·vram_free 동일. 완료 직후 ram_free 11,064,311,808 B, 서버 `ps` RSS 506,368 KB(완료 직후 유휴 값, MPS 할당 미포함). **생성 중 피크 RSS는 샘플링 실패로 미측정** |
| 스왑 | 서버 기동 전: total 7,168.00M / used 6,055.75M / free 1,112.25M. 완료 직후: total 14,336.00M / used 12,588.88M / free 1,747.12M. 서버 종료 후: total 11,264.00M / used 9,527.31M. 생성 중 연속 샘플은 없음(완료 직후 값만 확인) |
| 서버 종료 | PID 38910 종료 후 `http://127.0.0.1:8188/system_stats` 접속 실패 확인 |

## 판단

- 기능 관문 통과: 기본 플래그로 1장 생성·저장·육안 확인. 새 설치·모델 다운로드 0.
- 성능·쾌적 관문은 미흡: 1024×1024·20스텝 1장 427.64초, 완료 직후 스왑 12.59GB. "쾌적"이라 부르기 어렵고 반복 참조 이미지 생성용으로는 느림.
- 미시도 변수: warm(모델 로드 후 두 번째) 실행, `--cache-none`·`--reserve-vram`, 스텝·해상도 조정, Lightning/Turbo LoRA 등 가속 모델, Draw Things 확장, MLX 경로, 발열.
- 다음 제안: **승인 시** Draw Things 확장 1회 스파이크(로컬 무료 모드만, Cloud/DT+ 제외)로 같은 1024×1024 1장 시간·스왑 비교. 승인 전 설치·다운로드하지 않음. 또는 OpenCode 이미지 모델(비용·이용 가능 여부 미확인) / 로컬 SDXL은 저빈도 참조용으로 제한.

## 검증 근거

- `md5` 출력: `aff89b8c233bf8565ce49c75e994b601`(ComfyUI 출력 PNG와 `/view` 사본 동일).
- `sips -g pixelWidth -g pixelHeight`: 1024 / 1024.
- `/history/{prompt_id}`: completed `true`, status_str `success`, messages `execution_start` 1797493933612 → `execution_success` 1797494361245.
- `/system_stats`: comfyui_version 0.48.0, pytorch_version 2.15.0, python 3.12.13, devices `mps`.

관련: [M1 도구 조합 조사](../research/m1-toolchain-fit-2026-12-17.md)
