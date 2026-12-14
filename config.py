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

# 외국계로 표시할 출처
FOREIGN_SOURCES = {"linkedin", "peoplenjob"}

# ---- 카톡 알림 조건 ----
# 일반 기업(대기업·외국계 등) 공고는 항상 알림
NOTIFY_COMPANY = True
# 관세법인/관세사무소 공고는 제목에 '관세사'를 뽑는다고 있을 때만 수집
FIRM_ONLY_IF_LICENSED = True

# 마감 며칠 전에 리마인드할지 (0이면 끔)
REMIND_DAYS_BEFORE = 3

# 한 번 실행에 개별 카톡으로 보낼 최대 공고 수. 넘으면 요약 1건으로 보냄
MAX_INDIVIDUAL_MESSAGES = 5

# 마감일이 지나고 이 일수만큼 지나면 대시보드에서 제거
DROP_AFTER_DEADLINE_DAYS = 1
# 마감일을 모르는 공고는 마지막으로 보인 뒤 이 일수가 지나면 제거
DROP_UNSEEN_DAYS = 14
