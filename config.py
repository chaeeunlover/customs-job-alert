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
}

# 공고 '제목'에 이 단어가 있으면 핵심 관세 공고 → 카톡 알림 대상
CORE_TERMS = [
    "관세", "통관", "원산지", "fta", "보세", "수출통제", "전략물자", "무역 컴플라이언스", "무역컴플라이언스",
    "customs", "trade compliance", "global trade", "export control", "foreign trade", "tariff",
    "import compliance", "trade operations",
]
# 제목이나 사이트 직무분류에 이 단어만 있으면 '관련' 공고 → 대시보드에만 표시
RELATED_TERMS = ["관세사", "관세사무원", "통관", "fta", "원산지", "보세사", "수출입"]

# 제목에 이 단어가 있으면 제외 (관련 없는 공고 걸러내기)
EXCLUDE_TERMS = [
    "면세점", "customer", "고객", "경비원", "미화", "필기시험", "합격자", "면접시험",
    "교육생", "실무교육", "국비", "교육원", "유지보수",
]

# 회사명/제목에 이 단어가 있으면 '관세법인' 태그
FIRM_TERMS = ["관세법인", "관세사무소", "관세사사무소", "합동관세", "관세 법인", "customs firm"]

# 외국계로 표시할 출처
FOREIGN_SOURCES = {"linkedin", "peoplenjob"}

# ---- 카톡 알림 조건 ----
# 일반 기업(대기업·외국계 등) 공고는 항상 알림
NOTIFY_COMPANY = True
# 관세법인/관세사무소 공고: 제목에 '관세사'가 있을 때만 알림 (사무원 공고는 대시보드에서만 표시)
NOTIFY_FIRM_ONLY_IF_LICENSED = True
# 제목에 이 단어가 있으면 알림 제외 (대시보드에는 표시)
NOTIFY_EXCLUDE_TERMS = ["사무원", "사무보조", "전산입력", "입력직", "경리"]

# 마감 며칠 전에 리마인드할지 (0이면 끔)
REMIND_DAYS_BEFORE = 3

# 한 번 실행에 개별 카톡으로 보낼 최대 공고 수. 넘으면 요약 1건으로 보냄
MAX_INDIVIDUAL_MESSAGES = 5

# 마감일이 지나고 이 일수만큼 지나면 대시보드에서 제거
DROP_AFTER_DEADLINE_DAYS = 1
# 마감일을 모르는 공고는 마지막으로 보인 뒤 이 일수가 지나면 제거
DROP_UNSEEN_DAYS = 14
