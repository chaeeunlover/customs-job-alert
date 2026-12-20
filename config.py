"""관세 채용 알림 설정. 여기만 고치면 검색어·알림 조건을 바꿀 수 있습니다."""

# 사이트별 검색어
SEARCH_KEYWORDS = {
    "saramin": ["관세사", "관세", "통관", "원산지", "Trade Compliance"],
    "jobkorea": ["관세사", "관세", "통관", "원산지"],
    "peoplenjob": ["관세", "통관", "Trade Compliance", "Customs", "원산지"],
    "wanted": ["관세", "통관", "Trade Compliance"],
    "linkedin": ["customs", "trade compliance", "관세", "통관"],
    "incruit": ["관세사", "관세", "통관", "원산지"],
    "work24": ["관세사", "관세", "통관", "원산지"],
    "bzpp": ["관세", "원산지", "Trade Compliance", "Customs", "FTA"],
    "krcaa": [""],  # 한국관세사회 구인 게시판: 검색어 없이 최근 공고 중 '모집분야: 관세사'만
    "alio": ["관세사", "관세", "원산지", "FTA"],  # 공공기관 (진행 중인 공고만)
}

# 공고 '제목'에 이 단어가 있어야 수집 (단순 '통관' 직무는 제외하려고 '통관'은 넣지 않음)
CORE_TERMS = [
    "관세", "원산지", "fta", "수출통제", "전략물자", "무역 컴플라이언스", "무역컴플라이언스",
    "customs", "trade compliance", "global trade", "export control", "foreign trade", "tariff",
    "import compliance",
]
# True면 제목엔 없고 사이트 직무분류에만 관세가 붙은 공고도 수집 (무역·포워딩 공고가 많이 섞임)
INCLUDE_RELATED = False
RELATED_TERMS = ["관세사", "관세사무원", "통관", "fta", "원산지", "수출입"]

# 제목에 이 단어가 있으면 제외
EXCLUDE_TERMS = [
    # 보세사 공고
    "보세", "bonded",
    # 관세사가 아닌 단순 통관·사무 직원 공고
    "관세사무", "통관사무", "통관 사무", "사무원", "사무직", "사무보조", "전산", "입력", "경리",
    "통관직원", "통관 직원",
    # 관련 없는 공고
    "면세점", "customer", "고객", "경비원", "미화", "필기시험", "합격자", "면접시험",
    "교육생", "실무교육", "국비", "교육원", "유지보수",
]

# 근무지에 이 지역이 들어간 공고만 수집 (근무지 정보가 없는 공고는 남겨둠)
REGIONS = [
    "서울", "경기", "인천", "부산", "익산",
    "seoul", "gyeonggi", "incheon", "busan", "iksan",
    "성남", "판교", "수원", "용인", "화성", "평택", "안산", "고양", "파주", "김포", "seongnam", "suwon",
    "전국", "재택", "remote",
]

# 회사명/제목에 이 단어가 있으면 '관세법인' 태그
FIRM_TERMS = ["관세법인", "관세사무소", "관세사사무소", "합동관세", "관세 법인", "customs firm"]

# ---- ⭐ 추천 공고 ----
# 아래 회사(회사명 기준)이면서 근무지가 PICK_REGIONS 안이면 ⭐ 추천으로 표시하고 먼저 알려줌.
# 목록에 없는 좋은 회사가 보이면 여기에 이름만 추가하면 됩니다.
PICK_REGIONS = ["서울", "인천", "seoul", "incheon"]
PICK_COMPANIES = {
    "대기업": [
        "삼성", "현대", "기아", "lg", "엘지", "sk", "에스케이", "롯데", "포스코", "posco", "한화", "cj", "씨제이",
        "gs", "두산", "hd한국조선", "hd현대", "효성", "신세계", "이마트", "아모레", "대한항공", "한진", "아시아나",
        "쿠팡", "coupang", "네이버", "naver", "카카오", "셀트리온", "삼양", "농심", "오리온", "ls", "코오롱",
        "한국지엠", "르노코리아", "kt", "hl", "한국타이어", "하이브", "무신사", "컬리", "올리브영",
        "고려아연", "영풍", "대상", "오뚜기", "동원", "하림", "빙그레", "한샘", "현대글로비스", "판토스",
    ],
    "외국계": [
        "amazon", "아마존", "apple", "애플", "google", "구글", "microsoft", "마이크로소프트", "bose", "thermo",
        "써모피셔", "asml", "에이에스엠엘", "keysight", "키사이트", "hitachi", "히타치", "merck", "머크", "bms",
        "pfizer", "화이자", "dhl", "디에이치엘", "fedex", "페덱스", "ups", "johnson", "존슨", "alibaba",
        "general motors", "gm", "bmw", "mercedes", "벤츠", "tesla", "테슬라", "nike", "나이키", "intel", "인텔",
        "applied materials", "어플라이드", "lam research", "램리서치", "kla", "tokyo electron", "도쿄일렉트론",
        "siemens", "지멘스", "abb", "bosch", "보쉬", "basf", "바스프", "3m", "honeywell", "허니웰", "ge",
        "philips", "필립스", "sony", "소니", "lvmh", "loreal", "로레알", "unilever", "유니레버", "p&g",
        "nestle", "네슬레", "ikea", "이케아", "costco", "코스트코", "starbucks", "novartis", "노바티스",
        "roche", "로슈", "sanofi", "사노피", "astrazeneca", "아스트라제네카", "gsk", "abbott", "애보트",
        "medtronic", "메드트로닉", "volvo", "볼보", "maersk", "머스크", "kuehne", "퀴네", "expeditors",
        "db schenker", "쉥커", "nvidia", "엔비디아", "qualcomm", "퀄컴", "micron", "마이크론", "dell", "hp",
        "외국계",
    ],
    "Big4 관세법인": [
        "딜로이트", "deloitte", "안진", "삼일", "pwc", "삼정", "kpmg", "한영", "ey", "ernst",
    ],
    "공공기관": [
        "관세청", "관세정보원", "무역협회", "kita", "kotra", "코트라", "무역보험", "관세평가분류원", "관세무역개발원",
        "공사", "공단", "진흥원",
    ],
}

# 외국계로 표시할 출처
FOREIGN_SOURCES = {"linkedin", "peoplenjob"}

# ---- 카톡 알림 조건 ----
# 일반 기업(대기업·외국계 등) 공고는 항상 알림
NOTIFY_COMPANY = True
# True면 카톡에 ⭐ 추천 공고만 목록으로 보여줌 (나머지는 '그 외 N건'으로 개수만)
NOTIFY_ONLY_PICKS = True
# 카톡 알림 방식
#   "weekly":  매주 한 번(아래 요일·시각)에 지난 한 주 새 공고를 1통으로
#   "instant": 새 공고가 올라온 그날 바로 (08·12·18시 수집 때)
NOTIFY_MODE = "instant"
WEEKLY_WEEKDAY = 0  # 0=월요일 … 6=일요일
WEEKLY_HOUR = 9     # 한국시간. .github/workflows/collect.yml 에 이 시각 실행이 있어야 함
# 관세법인/관세사무소 공고는 제목에 '관세사'를 뽑는다고 있을 때만 수집
FIRM_ONLY_IF_LICENSED = True

# 마감 며칠 전에 리마인드할지 (0이면 끔)
REMIND_DAYS_BEFORE = 0

# 한 번 실행에 개별 카톡으로 보낼 최대 공고 수. 넘으면 요약 1건으로 보냄
MAX_INDIVIDUAL_MESSAGES = 3

# 마감일이 지나고 이 일수만큼 지나면 대시보드에서 제거
DROP_AFTER_DEADLINE_DAYS = 1
# 마감일을 모르는 공고는 마지막으로 보인 뒤 이 일수가 지나면 제거
DROP_UNSEEN_DAYS = 14
