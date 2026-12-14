# 관세 채용공고 알림

7개 채용 사이트에서 관세·통관·FTA·Trade Compliance 공고를 **하루 3번(08시·12시·18시)** 자동으로 모으고,
새 공고가 올라오면 **카카오톡**으로 "띵동 🔔 + 공고 링크"를 보내줍니다.
모은 공고 전체는 휴대폰으로 보기 좋은 **대시보드 웹페이지**에서 마감 임박순으로 볼 수 있습니다.

| 사이트 | 특징 |
|---|---|
| 사람인 · 잡코리아 · 인크루트 | 국내 대기업·중견기업, 관세법인 |
| 고용24 (워크넷) | 정부 운영 채용 사이트, 공공기관·중소기업 |
| 피플앤잡 · LinkedIn | 외국계 기업 (Trade Compliance, Customs) |
| 원티드 | 스타트업·IT 기업 |

> 잡플래닛·인디드는 자동 수집을 막아두었고, 리멤버·캐치는 공개 검색 페이지가 없어 제외했습니다.

## 알림 규칙 (config.py에서 변경 가능)

- **카톡 알림**: 공고 **제목**에 관세/통관/FTA/원산지/보세/Customs/Trade Compliance 등이 있는 **기업** 공고
- **관세법인·관세사무소** 공고는 제목에 "관세사"가 있을 때만 알림 (사무원 공고는 대시보드에만 표시)
- 같은 공고가 여러 사이트에 올라오면 한 번만 알림
- 알림 받은 공고는 **마감 3일 전에 한 번 더** "⏰ 마감 임박" 알림
- 새 공고가 5건 넘게 한꺼번에 나오면 요약 1건 + "전체 보기" 링크로 보냄

---

## 설정 방법 (처음 한 번)

### 1단계. 카카오 앱 만들기 (5분)

1. <https://developers.kakao.com> 에 카카오 계정으로 로그인 → **내 애플리케이션 → 애플리케이션 추가하기**
   (앱 이름: `관세 공고 알림`, 회사명: 아무거나)
2. **앱 키**에서 **REST API 키**를 복사해 둡니다.
3. **카카오 로그인** 메뉴 → **활성화 ON** → **Redirect URI**에 `http://localhost:8765/callback` 등록
4. **카카오 로그인 → 동의항목** → **카카오톡 메시지 전송** → **선택 동의**로 설정
5. **플랫폼 → Web → 사이트 도메인**에 아래를 등록 (카톡 링크가 열리려면 필요)
   ```
   https://www.saramin.co.kr
   https://www.jobkorea.co.kr
   https://job.incruit.com
   https://www.work24.go.kr
   https://www.peoplenjob.com
   https://www.linkedin.com
   https://www.wanted.co.kr
   https://<GitHub아이디>.github.io
   ```
6. (여자친구 계정 로그인 시 오류가 나면) **앱 설정 → 팀 관리**에서 여자친구 카카오 계정을 팀원으로 초대하세요.

### 2단계. 두 사람 카톡 연결 (각자 1분)

이 폴더에서 아래 명령을 **사람마다 한 번씩** 실행합니다. 브라우저가 열리면 그 사람의 카카오 계정으로 로그인하세요.

```powershell
pip install -r requirements.txt
```
```powershell
python kakao_setup.py
```

실행할 때마다 카톡 "나와의 채팅"으로 테스트 메시지가 옵니다. 두 사람의 토큰은 `kakao_tokens.json`에 저장됩니다
(이 파일은 비밀번호처럼 다뤄 주세요. GitHub에는 올라가지 않도록 설정되어 있습니다).

### 3단계. GitHub에 올리고 자동 실행 켜기

1. GitHub에 **Public 저장소**를 만들고 이 폴더를 올립니다. (무료로 대시보드 페이지를 쓰려면 Public이어야 합니다.
   올라가는 건 프로그램 코드와 공고 목록뿐이고, 카톡 키는 아래 Secrets에 따로 암호화되어 저장됩니다.)
2. 저장소 **Settings → Secrets and variables → Actions → New repository secret** 에 등록:
   | 이름 | 값 |
   |---|---|
   | `KAKAO_REST_API_KEY` | 1단계의 REST API 키 |
   | `KAKAO_TOKENS` | `kakao_tokens.json` 파일 내용 전체 |
   | `GH_PAT` | (권장) 카톡 토큰 자동 연장용. GitHub **Settings → Developer settings → Fine-grained tokens** 에서 이 저장소만 선택, **Secrets: Read and write** 권한으로 생성 |
3. **Settings → Pages** → Source: **Deploy from a branch**, Branch: **main / docs** → Save
   → 대시보드 주소: `https://<GitHub아이디>.github.io/<저장소이름>/`
4. **Actions** 탭 → "관세 채용공고 수집" → **Run workflow** 로 첫 실행.
   첫 실행에는 "✅ 관세 채용 알림이 시작됐어요!" 메시지가 오고, 이후부터 새 공고마다 알림이 옵니다.

> 카카오 토큰은 2개월마다 만료되는데, `GH_PAT`를 등록해 두면 자동으로 연장됩니다.
> 등록하지 않았다면 2개월마다 2단계를 다시 하고 `KAKAO_TOKENS`를 업데이트하세요.

---

## 파일 구성

| 파일 | 역할 |
|---|---|
| `config.py` | 검색어, 알림 조건 (여기만 고치면 됨) |
| `sources.py` | 사이트별 수집기 |
| `main.py` | 수집 → 필터 → 중복 제거 → 카톡 알림 → 대시보드 생성 |
| `kakao.py`, `kakao_setup.py` | 카카오톡 전송, 수신자 등록 |
| `dashboard_template.html` | 대시보드 화면 |
| `data/state.json` | 지금까지 본 공고 기록 (중복 알림 방지) |
| `docs/index.html` | 생성된 대시보드 |
| `.github/workflows/collect.yml` | 하루 3번 자동 실행 설정 |

PC에서 직접 돌려보기 (알림 없이): `python main.py --no-notify` 후 `docs/index.html` 열기
