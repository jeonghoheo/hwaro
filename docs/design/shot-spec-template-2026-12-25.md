# 샷 스펙 8블록 템플릿 — `hwaro.shot/1` 필드 매핑 (2026-12-25)

- 상태: 설계 초안(문서 전용, 코드·스키마 변경 0).
- 작성일: 2026-12-25
- 목적: X 조사(`docs/research/x-meta-muse-guide-okapi-2026-12-25.md`)에서 도출된 8블록 프롬프트 양식을 화로의 `hwaro.shot/1` 샷 스펙에 매핑한다.
- 대조한 실제 스키마: `stage3/tools/blood/shot_spec.blood` 상단(80행까지 + 필드 파싱부) — `SCHEMA = "hwaro.shot/1"`, `OUT_SCHEMA = "hwaro.shot.inputs/1"`.
- 관련 문서: `docs/design/shot-spec-blood-design-2026-12-25.md`(구현 설계), `docs/design/character-lock-2026-12-25.md`, `docs/design/motion-library-2026-12-25.md`, `docs/design/clip-pipeline-2026-12-25.md`.

## 1. 원칙

1. 한 샷 = 한 동작(`action` 1개)·한 카메라(`camera` 1개) — Kling 교훈.
2. 8블록은 **문서 서술 형식**이며, 스키마에 필드가 없는 블록은 샷 스펙 JSON에 억지로 넣지 않는다.
3. **스키마 확장 금지**: `hwaro.shot/1` 필드를 추가·변경·개명하지 않는다(`stage3/tools/blood/shot_spec.blood`의 `shot_spec` 도구는 이번 문서 작업 범위 밖, 무수정). 새 요구가 생기면 이 문서와 `shot-spec-blood-design-2026-12-25.md`를 먼저 개정한다.
4. 8블록은 항상 같은 순서와 같은 제목으로 쓴다: 스타일 → 일관성 → 타임라인 → 전환 → 소리 → 화질 → 금지 → 최종.
5. 디즈니 12원칙 이름(모션 품질 기준)을 참조: Squash and Stretch, Anticipation, Staging, Straight Ahead Action and Pose to Pose, Follow Through and Overlapping Action, Slow In and Slow Out, Arc, Secondary Action, Timing, Exaggeration, Solid Drawing, Appeal. poseBlend 규칙: 샷 종료 자세는 이미지가 아니라 pose ID로 인계하며, `end_pose`와 다음 샷 `start_pose`가 다르면 `poseBlend`로 블렌딩한다(마지막 프레임 이미지를 다음 샷 첫 프레임으로 연결하지 않는다).

## 2. 8블록 템플릿

| # | 블록 | 필수 내용 | 작성 규칙 |
|---|---|---|---|
| 1 | **스타일** | 스타일 스펙 참조(`lock_ref.style_spec`), 질감·재질·조명 톤·렌즈 감각 | 엔진이 아니라 스타일 잠금 파일이 정본. 샷마다 새 스타일을 발명하지 않는다 |
| 2 | **일관성** | 캐릭터·의상·소품 잠금 참조(GLB 경로 + MD5), 시작/종료 포즈 ID(`start_pose`/`end_pose`) | `docs/design/character-lock-2026-12-25.md`의 마스터·불변·허용변형 3단 규칙 준수 |
| 3 | **타임라인** | 초 단위 동작 분해 → 프레임 환산: `duration_frames = round(초 × FPS)` | FPS는 스펙 작성 시 명시(가정: 기본 24fps, 2초 → 48프레임). `duration_frames`는 양의 정수만, 소수·지수 표기 금지 |
| 4 | **전환** | 앞샷 → 이 샷 → 다음 샷의 컷 전환 의도와 리듬(템포, 컷 길이) | `hwaro.shot/1`에 전용 필드 없음 → 문서 서술만. 스키마 확장 금지. pose 인계는 `start_pose`/`end_pose`로 표현 |
| 5 | **소리** | 무대사 기본, 대사·립싱크 금지 기본. 효과음·앰비언스가 필요하면 샷 밖 후처리 트랙으로 분리 | 소리 제약: **무대사·립싱크 금지 기본**(예외는 사람 승인 후 문서에 명시). `hwaro.shot/1`에 소리 필드 없음 |
| 6 | **화질** | 해상도·프레임레이트·노이즈 허용치·텍스처 선명도 기준 | 샷별 임의 보정 금지. 후처리는 `clip-pipeline-2026-12-25.md`의 FFmpeg 허용 목록만 |
| 7 | **금지** | 이 샷에서 엔진이 하면 안 되는 것(외형 변경, 카메라 추가 동작, 텍스트/워터마크, 반려 컷 재사용 등) | 반려 토큰(`color1`)·반려 MD5(`81d3f2aa50d38221cb43da3edd73f5ab`, `a8789e9c4c693700a2cd78dfad83e60d`)는 도구가 거부. 외형 결정권 금지(생성 AI가 캐릭터 외형을 바꾸지 않는다) |
| 8 | **최종** | 승인 상태(`approval`: `approved` | `unapproved`)와 합격 판정 한 줄 | `approved`만 `convert` 입력이 된다. `unapproved`가 하나라도 있으면 변환 전체 거부 |

## 3. `hwaro.shot/1` 필드 매핑표 (실코드 대조)

`stage3/tools/blood/shot_spec.blood`의 `Shot` 구조체와 `shot-spec-blood-design-2026-12-25.md` §1 기준.

### 3.1 최상위

| JSON 필드 | 타입 | 규칙 | 대응 8블록 |
|---|---|---|---|
| `schema` | string | 정확히 `hwaro.shot/1` | (문서 헤더) |
| `id` | string | 비어있지 않음, 반려 토큰 금지 | (스펙 식별자) |
| `shots` | array | 비어있지 않은 배열, 원소는 샷 객체 | 1~8 반복 |

### 3.2 샷 객체

| JSON 필드 | 타입/규칙 | 대응 8블록 |
|---|---|---|
| `id` | string, `shots` 안에서 유일 | (샷 식별자) |
| `duration_frames` | 양의 정수(>0). 0·음수·소수·지수 표기·문자열 거부 | 3 타임라인 |
| `action` | 비어있지 않은 **단일 문자열**(배열 거부) | 3 타임라인 / 7 금지 |
| `camera` | 비어있지 않은 **단일 문자열**(배열 거부) | 1 스타일 / 3 타임라인 |
| `start_pose` | 비어있지 않은 문자열(모션 ID, `motion-library-2026-12-25.md`) | 2 일관성 / 4 전환 |
| `end_pose` | 비어있지 않은 문자열(모션 ID) | 2 일관성 / 4 전환 |
| `difficulty` | `easy` \| `hard` | (검수 난이도) |
| `approval` | `approved` \| `unapproved` | 8 최종 |
| `lock_ref.style_spec` | string \| null. 비어있지 않으면 유효 | 1 스타일 |
| `lock_ref.glb_path` + `lock_ref.glb_md5` | 쌍으로만 유효. md5는 32자 소문자 hex, verify 시 실제 파일 md5 대조 | 2 일관성 / 6 화질 |
| `lock_ref` | 필수 객체. `style_spec` 또는 glb 쌍 중 하나 이상 유효해야 함 | 1 스타일 + 2 일관성 |

- 내부 구조체(`Shot`)는 `lock_style_spec`/`lock_glb_path`/`lock_glb_md5` 필드로 받지만, JSON 키는 `lock_ref` 하위 `style_spec`/`glb_path`/`glb_md5`다.
- 출력 스키마는 `hwaro.shot.inputs/1`이며 `approval`은 출력에 없다(승인된 샷만 변환됨).
- 스키마에 없는 8블록(전환·소리·화질의 서술부)은 **문서 서술로만** 유지한다. 필드 추가로 해결하지 않는다 — **스키마 확장 금지**.

## 4. 작성 예시 (2초 샷, 24fps)

```markdown
1. 스타일: lock_ref.style_spec=stage3/styles/rena_clay_v1.json, 점토 질감·따뜻한 주광
2. 일관성: 캐릭터 마스터 고정(불변 항목 변경 0), glb_path+glb_md5 쌍 기록, start_pose=M01, end_pose=M02
3. 타임라인: 0.0s 정지 → 0.6s 준비(안티시페이션) → 1.4s 동작 → 2.0s 정지. duration_frames=48
4. 전환: 앞 샷은 하드 컷으로 들어오고, 이 샷 끝은 0.4s 홀드 후 컷아웃. poseBlend는 end_pose→다음 start_pose에서만
5. 소리: 무대사·립싱크 금지 기본. 앰비언스는 후처리 트랙에서만
6. 화질: 해상도·FPS는 프로젝트 상수, 선명도 기준은 스타일 스펙 준수. 후처리는 허용 목록만
7. 금지: 외형 변경 금지, 카메라 추가 동작 금지, color1 반려 컷 재사용 금지, 텍스트/워터마크 금지
8. 최종: approval=unapproved → 사람 검수 후 approved로 전환해야 convert 가능
```

## 5. 검수 체크리스트

- [ ] 8블록이 순서대로 모두 있는가(스타일/일관성/타임라인/전환/소리/화질/금지/최종).
- [ ] `duration_frames`가 양의 정수이고 초×FPS 환산과 맞는가.
- [ ] `action`·`camera`가 배열이 아닌 단일 문자열인가.
- [ ] `lock_ref`가 유효(style_spec 또는 glb_path+glb_md5 쌍)한가.
- [ ] `approval`이 `approved`일 때만 변환 대상으로 표시했는가.
- [ ] 스키마에 없는 블록을 새 필드로 만들지 않았는가(스키마 확장 금지).
