# motion-ref 개선 문서 실증 리뷰 — 파일럿 샷 스펙·캐릭터 잠금 체크리스트·스킬 등록 예시 (2026-12-25)

- 상태: **candidate_c 룩 = 기존 확정 기록으로 재확인 완료(2026-12-25)** — 룩 방향(인상·질감·구도)은 `docs/design/pilot-12s-v1-design-spec.md` §1 기준 1순위(cute_v1 C `candidate_c.png` md5 `06c9db35a9f6a0614fda26c02e19ac76`, 사용자 근거 "예쁘네 괜찮은 느낌", 문서 상태 "디자인 스펙 확정(2026-12-25)")와 `stage3/styles/rena_clay_v1.json` basis(candidate_c) approved 75 leaves로 기존 확정이 인용된다. 마스터 GLB 대조·전신 컷·모션 시퀀스는 **미확인 유지**. 이 문서는 도구·문서 실증 기록이며 별도 시각 승인 문서가 아니다.
- 작성일: 2026-12-25 (reviewer 지적 3건·권고 2건 반영 후 갱신)
- 워크트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/motion-ref` (branch `feat/motion-ref`, HEAD `4617dcf299ebb081e6bbbeabc77ff5277c1c0661`)
- 검토 대상(첫 컷 PNG, 워크트리 복제본): `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/candidate_c.png` · 1024x1024 · md5 `06c9db35a9f6a0614fda26c02e19ac76` (메인 원본과 md5 일치, S0-pre 실측)
- 정본: 템플릿 `docs/design/shot-spec-template-2026-12-25.md`, 체크리스트 `docs/design/character-lock-2026-12-25.md` §3.1/3.2, 등록 필드 `docs/design/skill-registry-2026-12-25.md` §2
- 파일럿 샷 스펙: `stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json` (신규, md5 `abe85b6c4b25e6032a7ec72517ad4549`)

## 0. 승인 표기의 분리 (테스트용 스펙 승인 ≠ 사람 시각 승인; candidate_c 룩의 기존 확정 근거)

- JSON의 `approval=approved`는 **스펙(파이프라인·픽스처 테스트) 승인 표기**다. `shot_spec`/`prompt_pack` 도구가 승인 샷만 변환하도록 하는 입력 표시일 뿐이며 **사람의 시각 승인을 뜻하지 않는다**.
- candidate_c 룩 방향의 시각 승인은 **기존 확정 기록으로 재확인 완료**다: `docs/design/pilot-12s-v1-design-spec.md` §1 기준 1순위 = cute_v1 C `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/candidate_c.png`(md5 `06c9db35a9f6a0614fda26c02e19ac76`), 사용자 근거 "예쁘네 괜찮은 느낌", 문서 상태 "디자인 스펙 확정(2026-12-25)", 확정일 2026-12-25. `stage3/styles/rena_clay_v1.json`은 이 이미지를 `basis`(round cute_v1, candidate_c, md5 `06c9db35a9f6a0614fda26c02e19ac76`)로 두고 approved 75 leaves(`grep -c '"approval": "approved"'` = 75)를 가진다. 이 재확인은 **룩 방향 확정에 한정**하며, 마스터 GLB 대조·전신 컷·모션 시퀀스·카메라 최종 앵글·대사(가정)는 이 문서에서 미확인/대기로 남긴다.
- `prompt_pack`의 8번째 블록(최종) 문구는 "approval=approved(스펙 승인 — 파이프라인 입력용 표기이며 사람 시각 승인과 별개); 합격 판정: 사람 시각 승인 대기(승인 전 완료 표기 금지)."로 고정돼 있다(도구가 임의 스펙의 사람 승인 여부를 알 수 없어 둔 일반 가드). 이 문구는 기존 확정 기록(candidate_c 룩 = 디자인 스펙 확정 2026-12-25)을 무효화하지 않는다.
- 카메라 미확정 표기가 남은 샷은 `prompt_pack` verify/convert가 승인 여부와 무관하게 issue로 거부한다. 판정은 camera를 `trim()` 후 ASCII 소문자로 정규화한 결과로 하므로 공백만 있는 값, `Todo`·`tBd` 같은 혼합 대소문자, `undecided`, `미확정` 포함 모두 거부된다(정상 카메라값은 통과).

## 1. 첫 컷 PNG 직접 열람 기록

이미지를 직접 열어 확인한 내용(정지 1프레임, 1024x1024):

- 무광 클레이 질감의 여성 흉상(버스트). 구리빛 오렌지 머리카락이 좌우로 물결지며 조각된 결(그루브)이 보이고, 이마는 한쪽으로 넘긴 가르마형 앞머리다.
- 크림빛 피부, 청록(틸) 홍채의 큰 눈과 짙은 속눈썹, 주황빛 눈썹, 볼의 분홍 블러시, 산호빛 입술(옅은 미소).
- 화면 왼쪽(캐릭터 오른쪽 귀)에 진주 드롭 이어링 1개. 분홍 민소매 상의의 어깨·가슴 상단까지 보이는 흉상 컷.
- 배경은 밝은 회색-흰색 스튜디오 단색, 부드러운 정면 조명. 텍스트·워터마크 없음. 손·발·하반신·전신은 프레임에 없다.
- 출처 표기: 이 후보는 `stage3/styles/rena_clay_v1.json`의 `basis`(round cute_v1, candidate_c, md5 `06c9db35a9f6a0614fda26c02e19ac76`)와 동일 파일이다. 반려된 선행 게이트 산출물(반려 토큰·반려 MD5)은 아니다.

## 2. character-lock §3.1 클로즈업 검수(얼굴·상반신)

| # | 체크리스트 항목 | 판정 | 근거(1줄) |
|---|---|---|---|
| 1 | 마스터 대비 얼굴 비율·눈 색·눈 모양·눈썹 불변 항목 일치 | **미확인** | 마스터 GLB(`clay_matrioshka.glb`)의 렌더 기준 이미지가 이 워크트리에 없어 대조 불가. PNG 단독으로는 청록 홍채·짙은 속눈썹·주황 눈썹·대칭 눈이 관찰됨 |
| 2 | 헤어 실루엣·머리색 불변 항목 일치(프레임 간 흔들림 없음) | **미확인** | 정지 1프레임이라 프레임 간 흔들림 비교 불가. 구리빛 오렌지 머리·웨이브 실루엣·조각 결은 관찰됨 |
| 3 | 피부 재질·스타일 스펙(`lock_ref.style_spec`) 일치 | **통과** | PNG md5가 스타일 스펙 `rena_clay_v1`의 `basis` md5(`06c9db35a9f6a0614fda26c02e19ac76`)와 동일하고, 무광 클레이 그레인·크림 피부가 그 스펙의 파일럿 기준 이미지 그 자체임 |
| 4 | 표정·시선이 허용변형 범위 안인가 | **통과** | 정면 응시·옅은 미소는 character-lock §2 허용변형(표정·시선)에 해당. 샷별 허용 범위 목록은 아직 문서화 전(초안) |
| 5 | 텍스트·워터마크·손가락 왜곡 등 금지 항목 없음(8블록 "금지" 대조) | **통과**(손가락 항목 미확인) | 이미지 전체에 텍스트·워터마크 0건. 손이 프레임에 없어 손가락 왜곡은 판정 대상 없음(미확인으로 분리) |
| 6 | 클로즈업 컷 12원칙 중 Staging, Appeal, Solid Drawing 충족(모션 있으면 Timing·Anticipation) | **통과**(정지 기준) / Timing·Anticipation **미확인** | Staging: 흉상이 중앙·눈높이 정면, 배경 분리 명확. Appeal: 큰 눈·부드러운 비율·대칭 구도. Solid Drawing: 좌우 눈·눈썹·어깨 대칭, 목-어깨 연결 자연스러움. 정지 1프레임이라 Timing·Anticipation은 판정 불가 |

판정 집계(§3.1, 6항목): 통과 4(항목 5·6은 부분 미확인 포함), 미확인 2(항목 1·2), 미통과 0.

## 3. character-lock §3.2 전신 검수(풀샷·원샷)

이 PNG는 얼굴·상반신 흉상 컷이라 전신 항목은 전부 판정 불가다. **임의로 통과 처리하지 않는다.**

| # | 체크리스트 항목 | 판정 | 근거(1줄) |
|---|---|---|---|
| 1 | 신체 비율·키·어깨 너비 등 불변 항목 일치 | **미확인** | 흉상 컷으로 목·어깨 상단만 보이고 키·전신 비율·어깨 너비 측정 불가 |
| 2 | 의상 색·형태·소품 위치 불변 항목 일치 | **미확인** | 분홍 민소매 상의 상단과 왼쪽 귀 진주 드롭 이어링 1개만 관찰. 전신 의상 형태·소품 배치는 프레임 밖 |
| 3 | 실루엣이 블록아웃 마스터와 일치 | **미확인** | 전신 실루엣·블록아웃 대조 자료 없음 |
| 4 | 자세 인계: `start_pose`·`end_pose` 모션 라이브러리 ID 일치 + poseBlend 인계 성립 | **미확인** | 정지 1프레임에 pose ID 없음. 파일럿 JSON의 pose ID(M01→M24, M24→M03, M03→M12)는 스펙 값이며 렌더 검증 전 |
| 5 | 발·그림자 접지, 관절 꺾임·관통 등 결함 없음 | **미확인** | 발·전신이 프레임에 없고 흉상 하단은 수평 절단 |
| 6 | 8블록 "일관성"·"최종"(approval=approved) 확인 | **통과(스펙 승인 표기 한정 — 사람 시각 승인 아님)** | 파일럿 JSON 3샷 모두 `approval=approved`(파이프라인 입력용 스펙 승인)이고 convert 출력 `hwaro.shot.inputs/1`에 3샷 포함됨(§5). 룩 방향의 시각 승인은 기존 확정 기록(2026-12-25)으로 재확인 완료, 전신 컷·마스터 대조는 미확인 |

판정 집계(§3.2, 6항목): 통과 1(스펙 승인 표기 한정), 미확인 5, 미통과 0.

- **candidate_c 룩 = 기존 확정 기록으로 재확인 완료(2026-12-25)** — `docs/design/pilot-12s-v1-design-spec.md` §1 기준 1순위(cute_v1 C `candidate_c.png` md5 `06c9db35a9f6a0614fda26c02e19ac76`, 사용자 근거 "예쁘네 괜찮은 느낌", 문서 상태 "디자인 스펙 확정(2026-12-25)")와 `stage3/styles/rena_clay_v1.json` basis approved 75 leaves가 근거다. 승인 범위는 이 룩 방향(인상·질감·구도) 확정뿐이며, 마스터 GLB 대조·전신 컷·모션 프레임 시퀀스는 **미확인 유지** — 해당 자료가 나온 뒤 §3.1/§3.2 재검수한다.
- 첫 컷 PNG 경로(보고용): `stage3/artifacts/pilot_12s_v1/design_reconfirm/cute_v1/candidate_c.png` (워크트리 복제본, md5 `06c9db35a9f6a0614fda26c02e19ac76`).

## 4. 8블록 콘티 요약표 — 파일럿 12초 v1 (24fps, 3샷 × 96프레임 = 288프레임 = 12.0s)

JSON(스키마 필드)과 문서 서술(스키마에 없는 블록)을 분리해 매핑한다. 전환·소리·화질의 서술부는 `hwaro.shot/1`에 필드가 없어 JSON에 넣지 않았고(`prompt_pack`이 고정 문서 텍스트로 채운다), 이 절이 문서 정본이다.

| 샷(id) | 1 스타일 (JSON: `lock_ref.style_spec`) | 2 일관성 (JSON: `lock_ref.glb_path`+`glb_md5`, `start_pose`→`end_pose`) | 3 타임라인 (JSON: `duration_frames`, `action`, `camera`) | 4 전환·리듬 (문서 서술) | 5 소리 제약 (문서 서술) | 6 화질 (문서 서술) | 7 금지 (문서 서술) | 8 최종 (JSON: `approval`) |
|---|---|---|---|---|---|---|---|---|
| `pilot12_cut01_letter_look` | `rena_clay_v1` | `clay_matrioshka.glb` `325549f2a6281c01dffb3c909fc5d8b7`, M01→M24 | 96f=4.0s. action: 편지를 내려보다 카메라로 눈을 든다. camera: static faceFront close-up, fov 26, pos [0.0, 0.86, 1.13], look [0.0, 0.86, 0.0] | 0s 정지로 시작, 4.0s 끝에서 컷. 다음 샷 start_pose=M24와 같아 poseBlend 0f 연속 | 무대사·립싱크 금지(자막만, `pilot-12s-v1-dialogue.srt`). 앰비언스는 후처리 트랙 | 1920x1080·24fps 프로젝트 상수, 스타일 스펙 선명도 기준, 후처리는 허용 목록만 | 외형 변경·카메라 추가 동작·텍스트/워터마크·반려 컷/반려 MD5 재사용·마지막 프레임 이미지 연결 금지 | approved (스펙 승인 표기) |
| `pilot12_cut02_step_to_door` | `rena_clay_v1` | `clay_matrioshka.glb` `325549f2…`, M24→M03 | 96f=4.0s. action: 문 쪽으로 한 걸음 내딛고 멈춘다. camera: slow dolly-in to medium shot, faceFront axis, fov 26, pos [0.0, 0.86, 1.60], look [0.0, 0.86, 0.0] | cut01 끝 pose(M24)에서 시작해 M03로 끝. 다음 샷 start_pose=M03과 같아 poseBlend 0f 연속 | 무대사·립싱크 금지(자막만). 문 두드리는 효과음이 필요하면 샷 밖 후처리 트랙 | 동일 프로젝트 상수, 샷별 임의 보정 금지 | 동일 금지 목록 + 외형 결정권 금지(난이도 hard) | approved (스펙 승인 표기) |
| `pilot12_cut03_wait_nod` | `rena_clay_v1` | `clay_matrioshka.glb` `325549f2…`, M03→M12 | 96f=4.0s. action: 제자리에서 기다리다 한 번 끄덕인다. camera: static close-up with slow tilt-up, faceFront axis, fov 26, pos [0.0, 0.80, 1.13], look [0.0, 0.90, 0.0] | cut02 끝 pose(M03)에서 시작해 M12로 끝. 마지막 샷(다음 컷 없음), 최종 정지는 유지 | 무대사·립싱크 금지(자막만). 앰비언스는 후처리 트랙 | 동일 프로젝트 상수 | 동일 금지 목록 | approved (스펙 승인 표기) |

- 타임라인 환산: `duration_frames = round(초 × 24)` → 4.0s × 24 = 96프레임 × 3 = 288프레임 = 12.0s (ledger의 3컷 × 96f와 일치).
- cut02·cut03의 `camera` 문자열은 픽스처·도구 검증용 **확정 표기**다(미확정 토큰 `TBD`·`draft`·`미확정` 0건 — grep 확인). 파일럿 스토리보드상의 최종 앵글·문구 확정과 대사(가정) 확정은 여전히 **대기**이며(candidate_c 룩 방향은 디자인 스펙 확정 2026-12-25로 재확인 완료), 미확정 표기가 다시 들어오면 `prompt_pack` verify/convert가 거부한다.
- `approval=approved`는 스펙(파이프라인·테스트) 승인 표기이며 사람 시각 승인과 분리한다(§0).
- JSON 필드 외 문서 서술만 담당하는 블록: 4 전환·리듬, 5 소리, 6 화질(전부), 7 금지(전부), 3의 초 단위 분해. 스키마 확장 0.

## 5. 검증 실측 (워크트리, `stage3/tools/blood`에서 실행)

- `blood run hwaro_tools.shot_spec.main -- ../../.. stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json verify` → `SHOT_SPEC id=pilot_12s_v1_shots schema=hwaro.shot/1 shots=3 declared=3 approved=3 unapproved=0 glb_locks=3 glb_md5_ok=3 issues=0` / `SHOT_SPEC OK id=pilot_12s_v1_shots issues=0`, RC=0.
- `... pilot_12s_v1_shots.json convert` → RC=0, 출력 스키마 `hwaro.shot.inputs/1`, `"shot_count": 3`, 승인 샷 3개 id(`pilot12_cut01_letter_look`, `pilot12_cut02_step_to_door`, `pilot12_cut03_wait_nod`)만 포함, `approval` 키 0건(`grep -c approval` = 0). **파일럿 convert 2회 실행 실측 md5 동일**: `f095a14f447764e35ea996a5b1e4daec` ×2. (도구 인라인 결정론 테스트 대상은 기본 픽스처 `rena_clay_shots_v1.json`이다 — `shot_spec.blood` tests. 파일럿은 이 2회 실측 근거로만 보장한다.)
- `blood run hwaro_tools.prompt_pack.main -- ../../.. <pilot.json> convert` → RC=0, `hwaro.prompt_pack/1`, `"shot_count": 3`, 8블록 생성(예: `duration_frames=96 (24fps 기준 4s)`). **파일럿 prompt_pack convert 2회 실행 실측 md5 동일**: `19e08fa94fd3d6463faa6c767b8f8a6a` ×2 (14175 B).
- 기본 픽스처 `approved_pack_v1.json` prompt_pack convert → md5 `b796d14630a3a4436a9dafd6d368d020` (9334 B) = `prompt_pack.blood` 고정 상수 `FIXED_MD5_APPROVED_V1`, 2회 동일 — 인라인 테스트 대상.
- `negative_unconfirmed_camera.json`(camera `draft angle TBD`, approval=approved) → prompt_pack verify RC=1 `ISSUE shots[0].camera: unconfirmed camera placeholder refused (shot ppcam01_draft_angle): draft angle TBD` / convert RC=1 `reason=invalid spec: shots[0].camera: unconfirmed camera placeholder refused ...`.
- 회귀: 기존 기본 픽스처 `rena_clay_shots_v1.json` verify → `SHOT_SPEC OK id=rena_clay_shots_v1 issues=0`, RC=0 (수정하지 않음).
- 카메라 변형(공백만, `Todo`, `tBd`) → prompt_pack verify 각 RC=1(`ISSUE shots[0].camera: unconfirmed camera placeholder refused (shot s1): ...`), convert 각 RC=1; 정상 pilot JSON verify/convert는 RC=0 유지(md5 `19e08fa94fd3d6463faa6c767b8f8a6a`).
- `blood test .` → `ok listed=0 picked=197 executed=197 passed=197 failed=0 skipped=0 refused=0`. 판정식: `picked = N_start(182) + K(15) = 197` (K = motion_ref 7 + prompt_pack 8; reviewer 수정·재검수 정규화로 인라인 test 4개 추가).

## 6. 스킬 등록 예시 1건 (`skill-registry-2026-12-25.md` §2 7필드)

이번 사이클에서 실제로 실행한 절차: **shot_spec verify/convert → prompt_pack 변환**을 하나의 내부 스킬로 등록하는 예시. 문서만 작성하며 레지스트리 파일·스킬 자동설치는 하지 않는다(자동설치 금지 원칙). 이 예시는 등록 예시일 뿐 사람 승인이 아니다.

| 필드 | 값 |
|---|---|
| **이름** | `hwaro-shot-prompt-pack` (소문자·하이픈, 저장소 내 유일) |
| **버전** | `0.1.0` / Blood `0.0.22` (#609f4152, store vintage #97d9c993) / 기준 커밋 `4617dcf299ebb081e6bbbeabc77ff5277c1c0661` |
| **입출력** | 입력: `hwaro.shot/1` 샷 스펙 JSON (예: `stage3/tools/blood/fixtures/shot_spec/pilot_12s_v1_shots.json`) → 출력 1: `hwaro.shot.inputs/1` 승인 샷 입력 JSON (shot_spec convert, stdout 또는 `out` 파일, 파일럿 md5 `f095a14f447764e35ea996a5b1e4daec`), 출력 2: `hwaro.prompt_pack/1` 8블록 프롬프트 팩 JSON (prompt_pack convert, 파일럿 md5 `19e08fa94fd3d6463faa6c767b8f8a6a`, 기본 픽스처 고정 md5 `b796d14630a3a4436a9dafd6d368d020`) |
| **합격기준** | (1) `cd stage3/tools/blood && blood check .` → `ok: check`; (2) `blood test .` → `picked=197 passed=197 failed=0 refused=0 skipped=0`; (3) `blood run hwaro_tools.shot_spec.main -- ../../.. <spec> verify` exit 0 (`SHOT_SPEC OK ... issues=0`); (4) `... convert` exit 0, 출력 스키마 `hwaro.shot.inputs/1`, `approval` 키 0건, 미승인 샷 있으면 exit 1; (5) `blood run hwaro_tools.prompt_pack.main -- ../../.. <spec> convert` exit 0, 8블록(`block_titles` 8개·샷별 `blocks` 8개), 2회 변환 md5 동일, 미확정 카메라 표기(trim+소문자 정규화 후 빈값/tbd/draft/todo/undecided/미확정) 샷은 exit 1 |
| **출처** | 로컬 저장소 `hwaro` 워크트리 `motion-ref` 문서·도구 (작성: 이 저장소 세션, 2026-12-25). 외부 URL 없음. 근거 문서: `docs/design/shot-spec-blood-design-2026-12-25.md`, `docs/design/shot-spec-template-2026-12-25.md`, `docs/design/motion-ref-execution-2026-12-25.md` |
| **라이선스** | GPL-3.0-only (저장소 루트 `LICENSE` = GNU GPL v3, 2007-06-29) |
| **승인일** | **미정 — 사람 승인 대기** (이 표는 등록 예시이며 승인 문서가 아니다. 실제 등록 시 사람이 YYYY-MM-DD를 기입하고, 미승인 상태에서는 자동화에 연결하지 않는다) |

- 보안 점검 4항목(§3)은 이 예시에서 별도 표로 남기지 않았으며, 실제 등록 시 소유자·라이선스·외부전송(로컬 도구라 네트워크 호출 없음)·자격증명 접근(없음)을 정적 검사로 확인해야 한다(미확인 항목은 실제 등록 절차에서 기입).
- 금지 준수: md5는 회귀 검증용이며 품질 판정이 아니다(MD5=품질 금지). 이 스킬은 캐릭터 외형을 바꾸지 않는다.

## 7. 미확인·후속

- 마스터 GLB 대조 렌더(§3.1 항목 1·2), 전신 컷(§3.2 항목 1~5), 모션 프레임 시퀀스(Timing·Anticipation)는 이번 범위에서 미확인으로 남겼다.
- cut02·cut03의 카메라 최종 확정·대사(가정) 확정은 **대기** 상태다. candidate_c 룩 방향의 시각 승인은 기존 확정 기록(디자인 스펙 확정 2026-12-25, §1 기준 1순위 + rena_clay_v1 basis approved 75 leaves)으로 재확인 완료이며, 마스터 GLB 대조·전신 컷·모션 시퀀스 미확인은 유지한다.
- 실행기록: `docs/design/motion-ref-execution-2026-12-25.md` §8(파일럿 결과)·§9(reviewer 지적 수정 기록).
