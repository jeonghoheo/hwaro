# 모션 라이브러리 — 번호 모션 ID와 인계 규칙 (2026-12-25)

- 상태: 설계 초안(번호 모션 ID 표는 **초안**이며 화로 채택 수는 미정).
- 작성일: 2026-12-25
- 목적: 모션을 번호 ID(M01…)로 목록화해 샷 스펙의 `start_pose`/`end_pose`가 ID로 인계되게 하고, 모션 품질 기준을 디즈니 12원칙 이름으로 고정한다.
- 근거: `docs/research/x-meta-muse-guide-okapi-2026-12-25.md`(번호 모션 라이브러리·디즈니 12원칙 스킬 관행), `docs/design/motion-ref-prompt-pack-plan-2026-12-25.md`(motion_ref·prompt_pack 계획).
- 관련 문서: `docs/design/shot-spec-template-2026-12-25.md`, `docs/design/character-lock-2026-12-25.md`, `docs/design/clip-pipeline-2026-12-25.md`.

## 1. 디즈니 12원칙 (모션 품질 기준 이름 고정)

| # | 영문 이름 | 한국어 | 화로 검수 관점(요약) |
|---|---|---|---|
| 1 | Squash and Stretch | 스쿼시 앤 스트레치 | 무게감·탄성 표현(과도한 찌그러짐 금지) |
| 2 | Anticipation | 예비동작 | 동작 전 준비 자세 |
| 3 | Staging | 스테이징 | 한 컷에서 읽히는 실루엣·시선 유도 |
| 4 | Straight Ahead Action and Pose to Pose | 스트레이트 어헤드 액션과 포즈 투 포즈 | 동작 생성 방식 구분(키포즈 고정 vs 연속) |
| 5 | Follow Through and Overlapping Action | 팔로우 스루와 오버래핑 액션 | 후속 움직임·부위별 시차 |
| 6 | Slow In and Slow Out | 슬로우 인 앤 슬로우 아웃 | 가속·감속 이징 |
| 7 | Arc | 아크 | 자연스러운 곡선 궤적 |
| 8 | Secondary Action | 세컨더리 액션 | 주동작을 보조하는 부차 동작 |
| 9 | Timing | 타이밍 | 프레임 수·박자 |
| 10 | Exaggeration | 과장 | 표현 과장의 정도(외형 불변과 충돌 금지) |
| 11 | Solid Drawing | 솔리드 드로잉 | 3D 볼륨감·구조 |
| 12 | Appeal | 어필 | 캐릭터 매력·표정 가독성 |

- 각 모션 ID는 위 12원칙 중 주로 쓰는 원칙을 1~3개 태그로 단다(예: M02 idle_breathe → Timing, Slow In and Slow Out).

## 2. 번호 모션 ID 표 초안 (외부 사례 인용, 화로 채택 수 미정)

- 아래 24개는 **외부 사례 인용 기반 초안**이며, 화로가 실제로 채택할 개수·이름·순서는 **미정**이다. 채택 시 별도 개정으로 확정한다.
- 파일/ID 규칙: 대문자 `M` + 두 자리 번호(`M01`~`M24`). 이름은 `[a-z0-9_]+`.

| ID | 이름 | 설명 | 주요 12원칙 태그 |
|---|---|---|---|
| M01 | `idle_stand` | 기본 정지 자세 | Staging, Solid Drawing |
| M02 | `idle_breathe` | 호흡 정지 | Slow In and Slow Out, Timing |
| M03 | `walk` | 걷기 | Timing, Arc, Follow Through and Overlapping Action |
| M04 | `run` | 달리기 | Anticipation, Timing, Squash and Stretch |
| M05 | `jump` | 제자리 점프 | Anticipation, Squash and Stretch, Arc |
| M06 | `crouch` | 웅크리기 | Anticipation, Solid Drawing |
| M07 | `turn_left` | 왼쪽 회전 | Arc, Timing |
| M08 | `turn_right` | 오른쪽 회전 | Arc, Timing |
| M09 | `bow` | 인사(절) | Anticipation, Slow In and Slow Out |
| M10 | `wave` | 손 흔들기 | Follow Through and Overlapping Action, Arc |
| M11 | `point` | 가리키기 | Staging, Anticipation |
| M12 | `nod` | 끄덕임 | Timing, Slow In and Slow Out |
| M13 | `shake_head` | 고개 젓기 | Timing, Slow In and Slow Out |
| M14 | `sit_down` | 앉기 | Anticipation, Squash and Stretch |
| M15 | `stand_up` | 일어서기 | Anticipation, Solid Drawing |
| M16 | `pick_up` | 줍기 | Anticipation, Staging |
| M17 | `put_down` | 내려놓기 | Follow Through and Overlapping Action |
| M18 | `push` | 밀기 | Exaggeration, Timing |
| M19 | `pull` | 당기기 | Exaggeration, Timing |
| M20 | `fall` | 넘어지기 | Anticipation, Squash and Stretch, Arc |
| M21 | `get_up` | 일어나기 | Solid Drawing, Timing |
| M22 | `dance_step` | 춤 스텝 | Rhythm=Timing, Arc, Secondary Action |
| M23 | `look_around` | 두리번거리기 | Staging, Anticipation |
| M24 | `gesture_talk` | 말하는 제스처(무대사, 소리 없음) | Secondary Action, Appeal |

- 상태 표기: 위 표 전체 = "초안·외부 사례 인용". 화로 채택 수 = "미정"(채택 시 이 절에 확정 표를 추가).

## 3. poseBlend 인계 규칙

- **인계 문장**: 샷의 종료 자세는 `end_pose`(모션 ID)로 기록하고, 다음 샷의 `start_pose`와 같으면 블렌딩 없이 연속 실행, 다르면 **`poseBlend`**로 두 포즈 사이를 N프레임 블렌딩한다. **마지막 프레임 이미지를 다음 샷 첫 프레임으로 연결하지 않는다**(이미지 연결은 외형 흔들림·품질 저하의 원인).
- poseBlend 파라미터는 샷 스펙 밖(씬·도구 호출 인자)에서 정한다. `hwaro.shot/1`에는 `start_pose`/`end_pose`만 기록한다(스키마 확장 금지).
- 블렌딩 프레임 수는 샷 `duration_frames` 안에서 계산한다(다음 샷에 블렌딩을 얹지 않음).
- `end_pose`와 `start_pose`가 둘 다 라이브러리 ID여야 한다(자유 문자열·이미지 경로 금지).
- 8블록 연결: "2 일관성"에 `start_pose`/`end_pose`, "4 전환"에 poseBlend 계획, "7 금지"에 마지막 프레임 연결 금지, "8 최종"에 승인된 샷만 인계.
- 동작 품질 검수는 §1의 12원칙 이름으로 표기한다.

## 4. motion-ref 계획과의 접점

- `docs/design/motion-ref-prompt-pack-plan-2026-12-25.md`의 `motion_ref.blood`(레퍼런스 영상에서 키프레임/contact sheet 추출·검증·변환)는 이 라이브러리의 **레퍼런스 근거 수집**에 쓴다: 모션 ID별 참조 키프레임/contact sheet를 뽑아 ID 설명·12원칙 태그를 보강한다.
- `prompt_pack.blood`(샷별 프롬프트·레퍼런스 키프레임 경로·메타 생성)는 샷 스펙의 `action`/`camera`/`start_pose`/`end_pose`와 이 표의 ID를 입력으로 받는다.
- 두 도구 모두 **계획 단계(착수 전)**이며 이 문서는 코드·픽스처를 만들지 않는다. 도구 착수 시 모션 ID 표의 "화로 채택 수 미정"을 먼저 확정한다.
- 8블록 중 "3 타임라인"(초→프레임)·"4 전환"(poseBlend)·"5 소리"(무대사·립싱크 금지 기본)·"6 화질"·"7 금지"·"1 스타일"·"8 최종"은 `shot-spec-template-2026-12-25.md`를 정본으로 참조한다.
