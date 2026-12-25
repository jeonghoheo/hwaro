# motion_ref·prompt_pack 실행 기록 (2026-12-25)

- 상태: S0-pre·S1·S2·S3(픽스처)·문서 실증 1사이클·reviewer 지적 수정 완료, 기존 추적 파일 수정 0. 리뷰·커밋은 범위 밖(미실행).
- 작업 위치: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-worktrees/motion-ref` (브랜치 `feat/motion-ref`, HEAD `4617dcf299ebb081e6bbbeabc77ff5277c1c0661`, 메인 체크아웃과 동일 HEAD).
- 계획 정본: `docs/design/motion-ref-prompt-pack-plan-2026-12-25.md` (이 문서는 계획을 수정하지 않고 실행 실측만 추가로 남긴다).
- 시각 판정 없음: motion_ref는 메타데이터 확인·프레임/contact sheet 추출과 md5 리포트만 수행하며(`"visual_judgement": "none"`), 시각 품질은 판정하지 않는다. prompt_pack은 `hwaro.shot/1` 스펙의 8블록 문서 변환만 수행한다.
- 승인 표기 분리: JSON의 `approval=approved`는 **스펙(파이프라인·픽스처 테스트) 승인 표기**이며 사람 시각 승인과 별개다. 사람 시각 승인은 새로 판단하지 않고 기존 확정 기록 인용 또는 **사용자 시각 승인 대기**로만 적는다.
- 기존 확정 근거 연결(2026-12-25): candidate_c 룩 방향(인상·질감·구도)의 시각 승인은 `docs/design/pilot-12s-v1-design-spec.md` §1 기준 1순위(cute_v1 C `candidate_c.png` md5 `06c9db35a9f6a0614fda26c02e19ac76`, 사용자 근거 "예쁘네 괜찮은 느낌", 문서 상태 "디자인 스펙 확정(2026-12-25)")와 `stage3/styles/rena_clay_v1.json` basis approved 75 leaves로 **기존 확정 기록으로 재확인 완료**. 승인 범위는 룩 방향뿐이며 마스터 GLB 대조·전신 컷·모션 시퀀스는 미확인 유지.

## 1. S0-pre 실측 (게이트)

| 항목 | 실측 | 판정 |
|---|---|---|
| 메인 HEAD | `4617dcf299ebb081e6bbbeabc77ff5277c1c0661` (branch `main`) | 기준 |
| 메인 `git diff --name-only` | 빈 값 (추적 수정 0) | 통과 |
| 메인 `git status --short` | 미추적 8건만(다른 세션 작업: `docs/design/pilot-12s-v1-remodel-v3-r1.md`, `docs/review/...r1/r2.md`, `stage3/assets/teaser/clay_p3/rena_master_v3/`, `stage3/scenes/teaser_clay_p3_rena_master_v3.js`, `stage3/smoke_teaser_clay_p3_rena_master_v3.sh`, `stage3/tools/blender/build_clay_p3_rena_master_v3.py`, `stage3/tools/measure_clay_p3_rena_master_v3.mjs`). 손대지 않음 | 통과 |
| 워크트리/브랜치 사전 존재 | 없음 (`branch_exists_rc=1`, worktree 디렉터리 부재) | 통과 |
| 워크트리 생성 | `git worktree add .../hwaro-worktrees/motion-ref -b feat/motion-ref 4617dcf...` → 새 워크트리 HEAD `4617dcf...`, branch `feat/motion-ref` | 일치 |
| gitignored 입력 복제 | 메인 `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/{candidate_c.png,generation_record.md}` → 워크트리 동일 상대경로. 원본/복제본 md5 각 2회 동일: candidate_c.png `06c9db35a9f6a0614fda26c02e19ac76`(기대값 일치), generation_record.md `a9630fb94d6f44f6761527d9f7e47df4`. `stage3/.gitignore:3:artifacts/`로 ignored | 통과 |
| `blood --version` | `blood 0.0.22 (#609f4152, store vintage #97d9c993)` | 일치 |
| `blood check .` | `ok: check` | 통과 |
| `blood test .` N_start | `ok listed=0 picked=182 executed=182 passed=182 failed=0 skipped=0 refused=0` | **N_start = 182** |
| `cd stage3 && bash regress.sh` | 1차: 워크트리에 release 바이너리 없음 → `BASELINE ERROR (no binary)` rc=1. 워크트리 gitignored `stage3/target/`에 `cargo build --release --locked --bins --examples`(1m 54s) 후 재실행 → `BASELINE OK (4)` rc=0 | 통과 |

## 2. S1 스파이크 실측 (전부 고유 TD에서만)

- TD: `/var/folders/_2/9sd9q9h55gv5f_rxs2d_rh7h0000gn/T/hwaro-motion-ref-Wtvh0E`
- lavfi 클립: `ffmpeg -f lavfi -i testsrc2=size=320x240:rate=24:duration=2 -f lavfi -i sine=frequency=440:sample_rate=48000:duration=2 -c:v libx264 -pix_fmt yuv420p -g 12 -c:a aac -shortest clip.mp4` → 100077 B.
- `ffprobe -show_streams -show_frames -of json`: `probe.json` 105008 B, 최상위 키 2개(`frames`, `streams`), streams=2, frames=142 → `std.json.Cursor` 파싱 가능.
- tile contact sheet 결정성: `-vf "fps=2,scale=160:120,tile=4x4" -frames:v 1` 3회 → PNG md5 `e48333e32ff0555c24d184e9aa5d2a37` 3회 일치.
- `std.sys.Command` 긴 argv: 스파이크 파일(임시, 삭제 완료)로 프로세스 자신 argv 19개·총 884자, 내부 `bash -c`에 인수 20개(총 660자+) 전달 → `SPIKE inner ok exit=0` rc=0. 임시 파일 잔존 없음.

## 3. S2 구현 (신규 파일만, 기존 tracked 수정 0)

### 3.1 `stage3/tools/blood/motion_ref.blood` — namespace `hwaro_tools.motion_ref`

역할: 레퍼런스 영상 메타데이터(ffprobe JSON) 검증과 fps 샘플 프레임 + tile contact sheet 추출, PNG md5 리포트. 시각 판정 없음(리포트에 `"visual_judgement": "none"`).

CLI (모드별 argv 배치 분리 — reviewer 차단3 수정):

```
cd stage3/tools/blood && blood run hwaro_tools.motion_ref.main -- <root> <video> <mode> ...
  root    레포 루트(hwaro/), stage3/tools/blood에서 ../../.. (기본 ../../..)
  video   레포 루트 기준 상대경로 또는 절대경로 (기본 stage3/tools/blood/fixtures/motion_ref/ref_clip_lavfi_2s.mp4)
  verify  : <root> <video> verify [key=value ...]           -> opts는 argv[3]부터 (out_dir 없음)
  convert : <root> <video> convert <out_dir> [key=value ...] -> out_dir는 argv[3], opts는 argv[4]부터
  key=value 선택 파라미터(두 모드 공통 검증, 기본 fps=2 cols=4 rows=4)
          fps=N(1..=30) cols=N(1..=16) rows=N(1..=16)
          중복 키·모르는 키·= 누락·범위 밖 값은 거부(exit 1). verify에서 fps=0이면 opts로 잡혀 exit 1.
```

- verify: `ffprobe -v error -print_format json -show_format -show_streams` 출력을 `std.json.Cursor`로 파싱. 스트림 1개 이상, video 스트림 존재, width/height>0, duration>0, avg_frame_rate 존재를 요구. **배열 파싱 오류 전파(reviewer 권고4)**: streams 배열을 읽다 `std.json.Bad`가 나면 부분 파싱을 버리고 `ffprobe json streams array malformed (partial parse refused after N streams)` issue를 추가한다. `format.duration`/`video stream duration` 문자열이 숫자가 아니면 issue를 추가한다. 손상 JSON 루트는 `probe json root must be a JSON object` issue. 출력 요약 `MOTION_REF video=... md5=... bytes=... streams=... video_streams=... audio_streams=... codec=... width=... height=... fps=... frames=... duration_s=... params=fps:...,cols:...,rows:... issues=N` + `MOTION_REF OK`/`FAIL`.
- convert: verify 검사를 통과해야 진행. `ffmpeg ... -vf fps=<fps> -start_number 1 <out_dir>/frames/frame_%04d.png`와 `ffmpeg ... -vf fps=<fps>,scale=320:-2,tile=<cols>x<rows> -frames:v 1 <out_dir>/contact_sheet.png` 실행 → `<out_dir>/report.json` 작성(스키마 `hwaro.motion_ref.report/1`).
- **기존 출력 보호(reviewer 차단1)**: `<out_dir>/frames`가 이미 존재하면 재귀 삭제하지 않고 `ISSUE frames directory already exists (not deleted recursively; pass a unique temp out_dir, e.g. mktemp -d): <path>`로 거부(exit 1)한다. `out_dir`/`frames` 생성 실패는 `ISSUE cannot create ... (mkdir failed)`로 전파한다. 호출자는 실행별 고유 임시 경로를 쓴다(`TD=$(mktemp -d "${TMPDIR:-/tmp}/hwaro-motion-ref-XXXXXX")`).
- report.json 키 순서(고정, 타임스탬프·out_dir 경로 없음): `schema, video, video_md5, video_bytes, streams, video_streams, audio_streams, video_codec, width, height, avg_frame_rate, nb_frames, duration_s, fps, cols, rows, frames[{file,md5,bytes}], frame_count, contact_sheet{file,md5,bytes,cols,rows}, visual_judgement, note`.
- exit 의미론: 0 ok / 1 거부(영상 없음·읽기 불가, ffprobe 실패, JSON 파싱 실패·부분 파싱, video 스트림 없음, 크기·길이 비양수, 잘못된·중복 파라미터, **기존 frames 디렉터리 존재**, mkdir 실패, 추출 프레임 0, 시트 없음, 리포트 쓰기 실패) / 2 사용법 오류(모르는 mode, convert에 out_dir 누락).
- PNG/리포트 md5는 같은 머신·같은 ffmpeg 빌드에서만 재현된다(테스트는 2회 실행 md5 일치만 검증하고 PNG md5 고정 상수는 두지 않음).

### 3.2 `stage3/tools/blood/prompt_pack.blood` — namespace `hwaro_tools.prompt_pack`

역할: `hwaro.shot/1` 샷 스펙 JSON → 승인(`approval=approved`, 스펙 승인 표기) 샷만 8블록 결정론 프롬프트 팩(`docs/design/shot-spec-template-2026-12-25.md` 형식: 1 스타일 / 2 일관성 / 3 타임라인 / 4 전환 / 5 소리 / 6 화질 / 7 금지 / 8 최종). 파싱·검증은 `hwaro_tools.shot_spec.load_spec` + `verify_glb_locks`를 그대로 재사용해 shot_spec과 같은 거부 사유·의미론을 유지한다.

CLI:

```
cd stage3/tools/blood && blood run hwaro_tools.prompt_pack.main -- <root> <spec> <verify|convert> [out]
  root  레포 루트 (기본 ../../..)
  spec  스펙 경로(기본 stage3/tools/blood/fixtures/prompt_pack/approved_pack_v1.json) 또는 절대경로
  mode  verify(기본) | convert
  out   convert 전용 출력 경로(루트 기준/절대). 생략 시 stdout 출력
```

- verify: shot_spec verify와 동일 규칙(필수 필드, action/camera 단일 문자열, duration_frames 양의 정수, enum, lock_ref, GLB md5 실파일 대조, color1 반려 참조, 중복 id). 미승인 샷은 개수만 세고 허용(`PROMPT_PACK OK`). **미확정 카메라 가드(reviewer 차단2 + 재검수 정규화)**: camera를 `trim()`한 뒤 ASCII 소문자로 정규화(`lower_ascii`)한 결과가 빈 문자열이거나 `tbd`/`draft`/`todo`/`undecided`/`미확정`을 포함하면(공백만 있는 값, `Todo`·`tBd` 같은 혼합 대소문자 포함) 승인 여부와 무관하게 issue `shots[i].camera: unconfirmed camera placeholder refused (shot <id>): <camera>`를 추가해 verify/convert 모두 거부(exit 1)한다. 기존 픽스처의 정상 카메라값은 통과한다. 출력 `PROMPT_PACK id=... schema=... shots=... declared=... approved=... unapproved=... glb_locks=... glb_md5_ok=... issues=N` + `PROMPT_PACK OK`/`FAIL`.
- convert: 검증 실패(미확정 카메라 포함) 또는 미승인 샷 존재 시 전체 거부. 출력 스키마 `hwaro.prompt_pack/1`, 키 순서 고정: `schema, source_schema, spec_id, shot_count, block_titles[8], shots[{id, difficulty, duration_frames, start_pose, end_pose, lock_ref{style_spec,glb_path,glb_md5}, blocks[8 x {n,title,text}], prompt}]`. `prompt`는 `"N. 제목: 텍스트\n"` 8줄 연결. approval 필드는 출력에 없다.
- 블록 4(전환)·5(소리)·6(화질) 서술부는 스키마에 필드가 없으므로 고정 문서 텍스트를 쓴다(스키마 확장 금지). 블록 3은 `duration_frames`와 24fps 가정 환산 초(`24fps 기준 Ns`)를 쓴다. 블록 8(최종) 고정 문구(reviewer 차단2 수정): `approval=approved(스펙 승인 — 파이프라인 입력용 표기이며 사람 시각 승인과 별개); 합격 판정: 사람 시각 승인 대기(승인 전 완료 표기 금지).` — 사람 승인 마침을 주장하는 문구 없음.
- exit 의미론: shot_spec과 동일 — 0 ok / 1 거부(스펙 없음·읽기 불가, 검증 이슈, 미확정 카메라, 미승인 샷, 쓰기 실패) / 2 사용법 오류(모르는 mode).
- 고정 md5 상수: `FIXED_MD5_APPROVED_V1 = b796d14630a3a4436a9dafd6d368d020` (fixtures/prompt_pack/approved_pack_v1.json 변환 결과 9334 B; 블록 8 문구 수정으로 이전 값 eff326aa…에서 갱신).

### 3.3 인라인 test (K = 15)

- motion_ref 7개: 파라미터 파싱(기본/중복/범위/모르는 키), 픽스처 클립 verify, 음성·잘못된 파라미터·bogus mode exit 1/2, TempDir lavfi 합성 클립 verify + convert 2회 report/contact_sheet/프레임 md5 일치, 심볼 엔트리 verify + convert 2회 md5 일치, **손상 ffprobe JSON 전파·verify_res exit 1(권고4)**, **심볼 엔트리 CLI 음성: verify fps=0 RC=1·기존 frames 디렉터리 convert RC=1과 기존 파일 보존(차단1·3)**.
- prompt_pack 8개: 픽스처 verify, convert 결정론·고정 md5·8블록 순서·키 순서, 미승인/필수필드 누락 픽스처 거부, bogus mode exit 2·스펙 없음 exit 1, 인라인 승인 스펙 8블록·미승인 거부, 심볼 엔트리 verify + convert 2회 고정 md5 일치, **미확정 카메라 플레이스홀더 거부(차단2)**, **카메라 가드 trim+소문자 정규화 회귀(공백만·`Todo`·`tBd` verify·convert RC=1, 정상 카메라·pilot 통과)**.
- 판정식: `picked = N_start + K = 182 + 15 = 197 = passed`, `failed = refused = skipped = 0` (실측: `ok listed=0 picked=197 executed=197 passed=197 failed=0 skipped=0 refused=0`).

## 4. S3 픽스처와 생성 명령

- `stage3/tools/blood/fixtures/motion_ref/ref_clip_lavfi_2s.mp4` (21292 B, md5 `786f7828ecc603e452f02bba6f534517`): 160x120·12fps·2s·h264(24프레임) + aac(22050Hz) 2스트림. 생성 명령:
  ```
  ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=size=160x120:rate=12:duration=2 -f lavfi -i sine=frequency=440:sample_rate=22050:duration=2 -c:v libx264 -preset veryslow -crf 28 -pix_fmt yuv420p -g 12 -c:a aac -b:a 24k -shortest stage3/tools/blood/fixtures/motion_ref/ref_clip_lavfi_2s.mp4
  ```
- `stage3/tools/blood/fixtures/motion_ref/negative_not_video.txt`: 비영상 텍스트(ffprobe 실패 → exit 1 검증용).
- `stage3/tools/blood/fixtures/prompt_pack/approved_pack_v1.json` (md5 `ca81e2749b2ffde87954e11af93accfd`): 승인 2샷(둘째 샷에 기존 픽스처의 GLB 잠금 `stage3/assets/teaser/clay_matrioshka.glb` md5 `325549f2a6281c01dffb3c909fc5d8b7` 재사용, 실파일 md5 일치 확인). 카메라 확정 표기.
- `stage3/tools/blood/fixtures/prompt_pack/negative_unapproved_only.json`: 미승인 2샷(verify 0, convert 1).
- `stage3/tools/blood/fixtures/prompt_pack/negative_mixed_unapproved.json`: 승인 1 + 미승인 1(verify 0, convert 1).
- `stage3/tools/blood/fixtures/prompt_pack/negative_missing_fields.json`: 필수 필드 누락 7건(verify 1 issues=7, convert 1).
- `stage3/tools/blood/fixtures/prompt_pack/negative_unconfirmed_camera.json` (md5 `ad889486ce0728b1c75378ebe0a17f45`): camera `draft angle TBD` + approval=approved → prompt_pack verify 1·convert 1(차단2 실증용).
- 실측 산출 md5(이 머신, 기본 파라미터): motion_ref convert → frames=4, contact_sheet.png `d09421b12662c65cfedb0d83c4a6d2ce`, report.json `dc0d79246c69f5bf8a64a9946961fb69` (2회 동일, ffmpeg 빌드 의존이라 테스트 고정 상수 아님). prompt_pack convert(approved_pack_v1) → `b796d14630a3a4436a9dafd6d368d020` (2회 동일, 테스트 고정 상수).

## 5. 허용 목록 (신규 파일만; 기존 tracked 수정 금지 유지)

- `stage3/tools/blood/motion_ref.blood`
- `stage3/tools/blood/prompt_pack.blood`
- `stage3/tools/blood/fixtures/motion_ref/ref_clip_lavfi_2s.mp4`
- `stage3/tools/blood/fixtures/motion_ref/negative_not_video.txt`
- `stage3/tools/blood/fixtures/prompt_pack/approved_pack_v1.json`
- `stage3/tools/blood/fixtures/prompt_pack/negative_unapproved_only.json`
- `stage3/tools/blood/fixtures/prompt_pack/negative_mixed_unapproved.json`
- `stage3/tools/blood/fixtures/prompt_pack/negative_missing_fields.json`
- `stage3/tools/blood/fixtures/prompt_pack/negative_unconfirmed_camera.json`
- `stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json`
- `docs/review/motion-ref-2026-12-25.md`
- `docs/design/motion-ref-execution-2026-12-25.md` (이 문서)

수정 금지 유지: `package.blood`, `shot_spec.blood`, `style.blood`, 기존 measure/smoke 도구, `stage3/src/**`, 기존 `*.mjs`/`*.py`/`*.sh`, `AGENTS.md`, 기존 픽스처 `fixtures/shot_spec/rena_clay_shots_v1.json`. `package.blood`는 수정하지 않았고 두 신규 모듈은 기본 배치에서 자동 발견됐다(`blood test .` picked 197로 확인).

## 6. 검증 명령과 실측 결과

- `cd stage3/tools/blood && blood check .` → `ok: check`
- `blood test .` → `ok listed=0 picked=197 executed=197 passed=197 failed=0 skipped=0 refused=0`
- exit 실증:
  - motion_ref verify 양성 `RC=0` (`MOTION_REF OK ... issues=0`), 음성 `negative_not_video.txt` `RC=1`, **verify fps=0 `RC=1`** (`ISSUE parameter fps must be an integer in 1..=30 (got 0)`), **기존 frames 디렉터리 convert `RC=1`** (`ISSUE frames directory already exists ...`), bogus mode `RC=2`.
  - prompt_pack verify 양성 `RC=0` (`PROMPT_PACK OK id=prompt_pack_approved_v1 issues=0`), 변조(glb_md5 0) verify `RC=1`, 미확정 카메라 픽스처 verify/convert `RC=1`, **변형 카메라(공백만·`Todo`·`tBd`) verify/convert 각 `RC=1`**, 미승인 전용 convert `RC=1`, bogus mode `RC=2`.
- md5 대조: motion_ref convert 2회 → contact_sheet.png·report.json·frame_0001..0004.png 전부 동일 md5. prompt_pack convert(approved_pack_v1) 2회 → `b796d14630a3a4436a9dafd6d368d020` = 고정 상수 일치.
- 정상 카메라 회귀: pilot JSON shot_spec/prompt_pack verify `RC=0`, pilot prompt_pack convert md5 `19e08fa94fd3d6463faa6c767b8f8a6a`, 기본 픽스처 `b796d14630a3a4436a9dafd6d368d020` 유지.
- `git diff --name-only` → 0줄(추적 수정 0). `git status --short` → §5 신규 파일만(`??`).
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)`.

## 7. 가정·미확인

- 가정: `regress.sh`가 사전 빌드 바이너리를 요구해 워크트리 gitignored `stage3/target/`에 release 빌드를 만들었다(추적 파일 수정 0, 산출물은 gitignored).
- 가정: contact sheet 타일 폭 320(높이는 `-2`로 종횡비 유지), 시트·프레임 샘플 fps는 같은 `fps` 파라미터를 쓴다.
- 가정: prompt_pack의 초 환산은 템플릿 기본 24fps를 쓴다(스키마에 fps 필드 없음).
- 가정: `approval=approved`는 스펙(파이프라인·픽스처 테스트) 승인 표기이며 사람 시각 승인과 별개다(문서·블록 8 문구에 명시).
- 미확인: 다른 ffmpeg 빌드/다른 OS에서 motion_ref PNG·리포트 md5 재현성(같은 머신 2회는 실측 일치). prompt_pack 고정 md5는 순수 문자열 변환이라 플랫폼 무관.
- 후속 예정(이번 범위 밖): 커밋·푸시(사용자 몫), 사용자 시각 승인, 마스터 대조 렌더·전신 컷.

## 8. 파일럿 결과 (문서 실증 1사이클)

- 파일럿 샷 스펙(신규): `stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json` — `hwaro.shot/1`, id `pilot_12s_v1_shots`, 승인 샷 3개 × 96프레임(24fps, 288f = 12.0s), lock_ref는 기존 GLB `stage3/assets/teaser/clay_matrioshka.glb`(`325549f2a6281c01dffb3c909fc5d8b7`) + `style_spec: rena_clay_v1` 재사용. JSON md5 `abe85b6c4b25e6032a7ec72517ad4549`. 기존 `fixtures/shot_spec/rena_clay_shots_v1.json`은 수정하지 않음. camera 3샷 모두 확정 표기(미확정 토큰 0건, reviewer 차단2 반영: cut02 `slow dolly-in to medium shot, faceFront axis, fov 26, pos [0.0, 0.86, 1.60], look [0.0, 0.86, 0.0]`, cut03 `static close-up with slow tilt-up, faceFront axis, fov 26, pos [0.0, 0.80, 1.13], look [0.0, 0.90, 0.0]`).
- 8블록 매핑: 스키마 필드는 1 스타일(`lock_ref.style_spec`), 2 일관성(`lock_ref.glb_path`+`glb_md5`, `start_pose`/`end_pose` = M01→M24, M24→M03, M03→M12), 3 타임라인(`duration_frames`, `action`, `camera`), 8 최종(`approval=approved` — 스펙 승인 표기, 사람 시각 승인 아님). 4 전환·리듬 / 5 소리 제약 / 6 화질 / 7 금지의 서술부는 스키마 필드가 없어 JSON 밖 문서 서술로 분리했다(리뷰 문서 §4 콘티 표, 스키마 확장 0). `prompt_pack`이 없는 블록을 고정 문서 텍스트로 채운다.
- 리뷰 문서(신규): `docs/review/motion-ref-2026-12-25.md` — 첫 컷 PNG `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/candidate_c.png`(워크트리 복제본, 1024x1024, md5 `06c9db35a9f6a0614fda26c02e19ac76`)를 직접 열어 character-lock §3.1/§3.2 판정. §3.1: 통과 4 / 미확인 2 / 미통과 0. §3.2: 통과 1(스펙 승인 표기 한정) / 미확인 5 / 미통과 0. **사용자 시각 승인 대기** 표기·§0 승인 표기 분리 절. 스킬 등록 예시 1건(`hwaro-shot-prompt-pack`, 7필드 — 승인일은 "미정 — 사람 승인 대기") 포함.
- 검증 실측(워크트리 `stage3/tools/blood`):
  - `blood run hwaro_tools.shot_spec.main -- ../../.. stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json verify` → `SHOT_SPEC id=pilot_12s_v1_shots schema=hwaro.shot/1 shots=3 declared=3 approved=3 unapproved=0 glb_locks=3 glb_md5_ok=3 issues=0` / `SHOT_SPEC OK id=pilot_12s_v1_shots issues=0`, RC=0.
  - `... pilot_12s_v1_shots.json convert` → RC=0, 스키마 `hwaro.shot.inputs/1`, `"shot_count": 3`, 승인 샷 3개만 포함, `approval` 키 0건, **2회 실행 md5 동일** `f095a14f447764e35ea996a5b1e4daec`.
  - `blood run hwaro_tools.prompt_pack.main -- ../../.. stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json convert` → RC=0, `hwaro.prompt_pack/1`, `"shot_count": 3`, 8블록 생성, **2회 실행 md5 동일** `19e08fa94fd3d6463faa6c767b8f8a6a` (14175 B).
  - 회귀: `blood run hwaro_tools.shot_spec.main -- ../../.. stage3/tools/blood/fixtures/shot_spec/rena_clay_shots_v1.json verify` → `SHOT_SPEC OK id=rena_clay_shots_v1 issues=0`, RC=0.
  - `blood test .` → `ok listed=0 picked=197 executed=197 passed=197 failed=0 skipped=0 refused=0` — 판정식 `picked = N_start(182) + K(15) = 197` (파일럿 JSON은 테스트 미추가, reviewer 수정으로 인라인 test 4개 증가).
- 커밋·푸시는 하지 않았다(사용자 몫).

## 9. reviewer 지적 수정 기록 (차단 3건·권고 2건)

| # | 지적 | 수정 | 실증 |
|---|---|---|---|
| 차단1 | `motion_ref.blood` convert가 임의 출력 경로의 기존 `frames`를 재귀 삭제하고 실패도 무시 | `remove_tree` 삭제. `<out_dir>/frames` 존재 시 삭제 없이 거부(exit 1) + 고유 임시 out_dir 안내 문구. `out_dir`/`frames` mkdir 실패를 issue로 전파. 헤더 주석에 `mktemp -d` 사용 유도 | 기존 frames 있는 `out`으로 2차 convert → `RC=1`, `ISSUE frames directory already exists ...`; 1차 생성 frame_0001..0004.png·contact_sheet.png md5 그대로 남음(인라인 test + CLI 실측) |
| 차단2 | 미확정 카메라를 승인 처리, `prompt_pack` 블록 8이 사람 승인 마침을 주장(허위 완료 문구) | `prompt_pack`에 camera 플레이스홀더 가드 추가(`TBD`/`draft`/`TODO`/`미확정`/빈값 → issue, verify·convert 모두 exit 1, 승인 여부 무관). 블록 8 문구를 "스펙 승인 — 파이프라인 입력용 표기이며 사람 시각 승인과 별개; 합격 판정: 사람 시각 승인 대기"로 교체. 실행기록·리뷰 문서에 §0/승인 표기 분리 절 추가, 허위 완료 문구 0건(grep 0). 파일럿 JSON cut02·cut03 camera를 확정 표기로 교체(미확정 토큰 0건) | `negative_unconfirmed_camera.json` verify/convert `RC=1` (`ISSUE shots[0].camera: unconfirmed camera placeholder refused ...`); pilot `grep -c -E 'TBD\|draft\|미확정'`=0; 변환 출력 `grep -c '허위 완료 문구'`=0 |
| 차단3 | `verify fps=0`의 첫 옵션이 out_dir로 소비돼 검증 우회 | `main`에서 모드별 argv 시작 위치 분리(verify opts는 argv[3]부터, convert는 out_dir=argv[3]·opts=argv[4]부터) | CLI `... verify fps=0` → `RC=1`, `ISSUE parameter fps must be an integer in 1..=30 (got 0)`; 심볼 엔트리 인라인 test 추가 |
| 권고4 | streams 배열 파싱 오류를 정상 종료와 동일 처리 → 부분 파싱 통과 가능 | `next_elem`의 `std.json.Bad`를 `parse_bad`로 기록해 `ffprobe json streams array malformed (partial parse refused after N streams)` issue 추가. duration 문자열 비숫자도 issue 전파 | 인라인 test `corrupted ffprobe json is propagated as issues and verify_res exits 1` — 부분 절단 JSON(첫 비디오 스트림 완전, 둘째 원소 절단)에서 issues>0·`verify_res` exit 1 |
| 권고5 | 리뷰 문서가 파일럿 결정론을 인라인 테스트 보장처럼 표기(실제 인라인 대상은 기본 픽스처) | 리뷰 문서 §5에 파일럿 convert 2회 실측 md5(`f095a14f...` ×2, prompt_pack `19e08fa9...` ×2) 추가 + "인라인 결정론 테스트 대상은 기본 픽스처 `rena_clay_shots_v1.json`(shot_spec.blood)"로 문구 완화, 고정 md5 상수 `b796d146...` 갱신 | §5·§8 수치와 실측 일치 |

- 재검증: `blood check .` → `ok: check`; `blood test .` → `picked=197 passed=197 failed=0 refused=0 skipped=0`; `bash regress.sh` → `BASELINE OK (4)`; `git diff --name-only` 0줄.

### 9.1 재검수 차단 1건 수정 (카메라 가드 정규화)

| 지적 | 수정 | 실증 |
|---|---|---|
| 카메라 가드가 공백뿐인 문자열과 `Todo`·`tBd` 같은 혼합 대소문자를 통과 | `camera_unconfirmed`를 `trim()` + `lower_ascii`(A-Z→a-z, UTF-8 바이트 보존) 정규화 후 빈 문자열·`tbd`/`draft`/`todo`/`undecided`/`미확정` 포함 판정으로 교체. 기존 픽스처 정상 카메라값은 비탐지 | 공백만·`Todo`·`tBd` 변형 verify 각 `RC=1`(`ISSUE shots[0].camera: unconfirmed camera placeholder refused (shot s1): ...`), convert 각 `RC=1`; pilot verify `RC=0`; 인라인 test `camera guard trims and lowercases: whitespace-only, Todo and tBd are refused` 추가; `blood test .` `picked=197 passed=197` |
