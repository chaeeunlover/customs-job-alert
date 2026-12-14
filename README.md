# 관세 채용공고 알림

8개 채용 사이트에서 관세·FTA·원산지·Trade Compliance 공고를 **하루 3번(08시·12시·18시)** 자동으로 모으고,
**매주 월요일 오전 9시**에 한 주 동안 새로 올라온 ⭐ 추천 공고를 **카카오톡 1통**으로 보내줍니다.
모은 공고 전체는 휴대폰으로 보기 좋은 **대시보드**에서 마감순으로 볼 수 있습니다.

- 대시보드: <https://chaeeunlover.github.io/customs-job-alert/>
- 공고를 누르면 그 공고가 올라온 사이트로 바로 이동합니다.

| 사이트 | 특징 |
|---|---|
| 사람인 · 잡코리아 · 인크루트 | 국내 대기업·중견기업, 관세법인 |
| 고용24 (워크넷) | 정부 운영 채용 사이트, 공공기관·중소기업 |
| 비즈니스피플 · 피플앤잡 · LinkedIn | 외국계·대기업 경력직, 헤드헌팅 (Trade Compliance, Customs) |
| 원티드 | 스타트업·IT 기업 |

> 잡플래닛·인디드는 자동 수집을 막아두었고, 리멤버·캐치는 공개 검색 페이지가 없어 제외했습니다.

## 어떤 공고를 모으나 (config.py에서 변경 가능)

- 공고 **제목**에 관세/FTA/원산지/수출통제/Customs/Trade Compliance 등이 있는 공고
- 근무지: **서울·경기(수도권)·인천·부산·익산** (근무지가 안 적힌 공고는 남겨둠)
- **제외**: 보세사 공고, 관세사를 뽑지 않는 단순 통관·사무 직원 공고, 교육·시험 안내 등
- **관세법인·관세사무소** 공고는 제목에 "관세사"를 뽑는다고 있을 때만
- 같은 공고가 여러 사이트에 올라오면 하나로 합치고, 다른 사이트 링크도 함께 보여줌

### ⭐ 추천 공고

**대기업 · 외국계 · Big4 관세법인 · 공공기관**이면서 근무지가 **서울·인천**인 공고는 ⭐ 추천으로 표시합니다.

- 대시보드에 **⭐ 추천** 탭이 따로 있고, 해당 공고는 노란 배경으로 보입니다.
- 월요일 카톡을 누르면 대시보드의 ⭐ 추천 탭이 바로 열립니다.
- 추천 회사 목록은 `config.py`의 `PICK_COMPANIES`, 지역은 `PICK_REGIONS`에서 고칠 수 있습니다.
  목록에 없는 좋은 회사가 보이면 이름만 추가하면 됩니다.

## 카톡 알림 규칙

- 카톡은 **매주 월요일 오전 9시에 1통만** 옵니다. 평일 중에는 연락이 오지 않습니다.
  ```
  📅 이번 주 새 ⭐ 추천 관세 공고 6건

  ⭐ 한국지엠(주) - 한국지엠(주) Customs Manage (D-7)
  ⭐ 안진회계법인 - [딜로이트관세법인] 관세사 신입/경력 (D-7)
  ⭐ 써모피셔사이언티픽 - Global Trade Complianc (D-10)
  외 ⭐ 3건
  그 외 새 관세 공고 3건
  [대시보드에서 보기]
  ```
- 그 주에 새 공고가 하나도 없으면 카톡을 보내지 않습니다.
- GitHub 자동 실행은 몇 분~수십 분 늦게 시작되기도 해서 9시 조금 넘어 올 수 있습니다.
  월요일 실행이 모두 실패하면 다음 주 월요일에 같이 보냅니다.
- 카톡을 처음 연결하면 "✅ 관세 채용 알림이 시작됐어요!" 메시지가 한 번 옵니다.
- `config.py`에서 바꿀 수 있는 것:
  - 요일·시각: `WEEKLY_WEEKDAY`(0=월요일), `WEEKLY_HOUR` (바꾸면 `collect.yml`의 실행 시각도 같이 바꿔야 함)
  - 새 공고가 올라올 때마다 바로 받기: `NOTIFY_MODE = "instant"`
  - 카톡에 ⭐ 아닌 공고도 목록으로 보기: `NOTIFY_ONLY_PICKS = False`
  - ⭐ 공고 마감 3일 전 리마인드: `REMIND_DAYS_BEFORE = 3`

---

## 남은 설정: 카톡 연결 (처음 한 번)

GitHub 저장소, 자동 실행, 대시보드는 이미 켜져 있습니다. **카톡 연결만 하면 끝**입니다.

### 1단계. 카카오 앱 만들기 (5분, 한 사람만)

1. <https://developers.kakao.com> 에 카카오 계정으로 로그인 → **내 애플리케이션 → 애플리케이션 추가하기**
   (앱 이름: `관세 공고 알림`, 회사명: 아무거나)
2. **앱 키**에서 **REST API 키**를 복사해 둡니다.
3. **카카오 로그인** 메뉴 → **활성화 ON** → **Redirect URI**에 `http://localhost:8765/callback` 등록
4. **카카오 로그인 → 동의항목** → **카카오톡 메시지 전송** → **선택 동의**로 설정
5. **플랫폼 → Web → 사이트 도메인**에 아래를 모두 등록 (카톡의 링크 버튼이 열리려면 필요)
   ```
   https://chaeeunlover.github.io
   https://www.saramin.co.kr
   https://www.jobkorea.co.kr
   https://job.incruit.com
   https://www.work24.go.kr
   https://www.bzpp.co.kr
   https://www.peoplenjob.com
   https://www.linkedin.com
   https://www.wanted.co.kr
   ```
6. 여자친구 계정으로 로그인할 때 오류가 나면 **앱 설정 → 팀 관리**에서 여자친구 카카오 계정을 팀원으로 초대하세요.

### 2단계. 두 사람 카톡 연결 (각자 1분)

이 폴더에서 아래 명령을 **사람마다 한 번씩** 실행합니다. 처음 실행하면 REST API 키를 묻고,
브라우저가 열리면 **그 사람의 카카오 계정**으로 로그인하면 됩니다.

```powershell
& "$env:LOCALAPPDATA\Python\bin\python.exe" kakao_setup.py
```

실행할 때마다 그 사람 카톡 "나와의 채팅"으로 테스트 메시지가 옵니다.
두 사람의 토큰은 `kakao_tokens.json`에 저장됩니다. 이 파일은 비밀번호처럼 다뤄 주세요.
GitHub에는 올라가지 않게 설정되어 있습니다.

### 3단계. GitHub에 비밀값 등록

저장소 **Settings → Secrets and variables → Actions → New repository secret** 에 등록합니다.
(Claude에게 "카톡 비밀값 등록해줘"라고 하면 대신 등록해 드립니다.)

| 이름 | 값 |
|---|---|
| `KAKAO_REST_API_KEY` | 1단계의 REST API 키 |
| `KAKAO_TOKENS` | `kakao_tokens.json` 파일 내용 전체 |
| `GH_PAT` | (권장) 카톡 토큰 자동 연장용. GitHub **Settings → Developer settings → Fine-grained tokens** 에서 이 저장소만 선택, **Secrets: Read and write** 권한으로 생성 |

등록 후 **Actions** 탭 → "관세 채용공고 수집" → **Run workflow** 를 누르면 바로 시작 알림이 옵니다. 그다음부터는 월요일 아침에만 옵니다.

> 카카오 토큰은 2개월마다 만료되는데, `GH_PAT`를 등록해 두면 자동으로 연장됩니다.
> 등록하지 않았다면 2개월마다 2단계를 다시 하고 `KAKAO_TOKENS`를 업데이트하세요.

---

## 파일 구성

| 파일 | 역할 |
|---|---|
| `config.py` | 검색어, 지역, 제외어, ⭐ 추천 회사, 알림 조건 (여기만 고치면 됨) |
| `sources.py` | 사이트별 수집기 |
| `main.py` | 수집 → 필터 → 중복 합치기 → 카톡 알림 → 대시보드 생성 |
| `kakao.py`, `kakao_setup.py` | 카카오톡 전송, 받을 사람 등록 |
| `dashboard_template.html` | 대시보드 화면 |
| `data/state.json` | 지금까지 본 공고 기록 (중복 알림 방지) |
| `docs/index.html` | 생성된 대시보드 |
| `.github/workflows/collect.yml` | 하루 3번 수집 + 월요일 9시 카톡 실행 설정 |

PC에서 직접 돌려보기 (알림 없이):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python.exe" main.py --no-notify
```

실행 후 `docs/index.html`을 열면 됩니다.
