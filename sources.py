"""채용 사이트별 공고 수집기.

각 수집 함수는 아래 형태의 dict 리스트를 돌려줍니다.
  id, source, title, company, url, location, career, categories, deadline(YYYY-MM-DD|None), deadline_text, posted
"""
from __future__ import annotations

import datetime as dt
import re
import time
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
KST = dt.timezone(dt.timedelta(hours=9))

_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8"})


def _get(url: str, retries: int = 2) -> requests.Response:
    for attempt in range(retries + 1):
        r = _session.get(url, timeout=25)
        if r.status_code == 429 and attempt < retries:
            time.sleep(15 * (attempt + 1))  # 요청 제한이면 잠시 쉬었다가 재시도
            continue
        r.raise_for_status()
        time.sleep(1.2)  # 사이트에 부담 주지 않도록 요청 간격 유지
        return r
    r.raise_for_status()
    return r


def today() -> dt.date:
    return dt.datetime.now(KST).date()


def _month_day_to_date(month: int, day: int) -> str | None:
    """연도 없는 MM/DD를 가장 가까운 미래(또는 최근) 날짜로 변환."""
    t = today()
    try:
        d = dt.date(t.year, month, day)
    except ValueError:
        return None
    if (t - d).days > 60:  # 이미 한참 지난 날짜면 내년
        d = dt.date(t.year + 1, month, day)
    return d.isoformat()


def _clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


# --------------------------------------------------------------------------- 사람인
def saramin(keyword: str, pages: int = 2) -> list[dict]:
    out = []
    for page in range(1, pages + 1):
        url = (
            "https://www.saramin.co.kr/zf_user/search/recruit?searchword="
            f"{quote(keyword)}&recruitPage={page}&recruitPageCount=40&recruitSort=reg_dt"
        )
        soup = BeautifulSoup(_get(url).text, "html.parser")
        items = soup.select("div.item_recruit")
        for it in items:
            rec_idx = it.get("value")
            a = it.select_one("h2.job_tit a")
            if not rec_idx or not a:
                continue
            date_txt = _clean(it.select_one(".job_date .date").get_text() if it.select_one(".job_date .date") else "")
            deadline = None
            m = re.search(r"(\d{1,2})/(\d{1,2})", date_txt)
            if m:
                deadline = _month_day_to_date(int(m.group(1)), int(m.group(2)))
            elif "오늘마감" in date_txt:
                deadline = today().isoformat()
            elif "내일마감" in date_txt:
                deadline = (today() + dt.timedelta(days=1)).isoformat()
            cond = [_clean(s.get_text(" ")) for s in it.select(".job_condition > span")]
            sector = it.select_one(".job_sector")
            cats = [_clean(x.get_text()) for x in sector.select("a")] if sector else []
            posted = ""
            if sector and sector.select_one(".job_day"):
                posted = _clean(sector.select_one(".job_day").get_text()).replace("등록일", "").strip()
            company = it.select_one(".corp_name a")
            out.append({
                "id": f"saramin:{rec_idx}",
                "source": "saramin",
                "title": _clean(a.get("title") or a.get_text()),
                "company": _clean(company.get_text() if company else ""),
                "url": f"https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx={rec_idx}",
                "location": cond[0] if cond else "",
                "career": cond[1] if len(cond) > 1 else "",
                "categories": cats,
                "deadline": deadline,
                "deadline_text": date_txt.replace("~", "").strip(),
                "posted": posted,
            })
        if len(items) < 40:
            break
    return out


# --------------------------------------------------------------------------- 잡코리아
def jobkorea(keyword: str, pages: int = 2) -> list[dict]:
    out = []
    for page in range(1, pages + 1):
        url = f"https://www.jobkorea.co.kr/Search/?stext={quote(keyword)}&tabType=recruit&Page_No={page}"
        soup = BeautifulSoup(_get(url).text, "html.parser")
        cards = soup.select('[data-sentry-component="CardJob"]')
        for c in cards:
            title_a = c.select_one('a[data-sentry-component="Title"]')
            if not title_a:
                continue
            m = re.search(r"GI_Read/(\d+)", title_a["href"])
            if not m:
                continue
            gid = m.group(1)
            parts = [p for p in c.get_text("|", strip=True).split("|") if p.strip()]
            title = _clean(title_a.get_text())
            # 제목 다음 텍스트가 회사명, 그 다음 지역, 직무분류 순
            try:
                i = parts.index(title_a.get_text(strip=True))
            except ValueError:
                i = -1
            company = parts[i + 1] if i >= 0 and len(parts) > i + 1 else ""
            location = parts[i + 2] if i >= 0 and len(parts) > i + 2 else ""
            cats_txt = parts[i + 3] if i >= 0 and len(parts) > i + 3 else ""
            career = parts[-1] if parts else ""
            text = " ".join(parts)
            deadline, deadline_text = None, ""
            dm = re.search(r"~\s*(\d{1,2})/(\d{1,2})", text)
            if dm:
                deadline = _month_day_to_date(int(dm.group(1)), int(dm.group(2)))
                deadline_text = dm.group(0).replace("~", "").strip()
            elif "상시채용" in text:
                deadline_text = "상시채용"
            out.append({
                "id": f"jobkorea:{gid}",
                "source": "jobkorea",
                "title": title,
                "company": _clean(company),
                "url": f"https://www.jobkorea.co.kr/Recruit/GI_Read/{gid}",
                "location": _clean(location),
                "career": _clean(career),
                "categories": [_clean(x) for x in cats_txt.split(",") if x.strip()],
                "deadline": deadline,
                "deadline_text": deadline_text,
                "posted": "",
            })
        if len(cards) < 20:
            break
    return out


def jobkorea_deadline(job: dict) -> None:
    """잡코리아 목록에는 마감일이 없어 상세 페이지에서 채워 넣음."""
    h = _get(job["url"]).text
    m = re.search(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})', h)
    if m and (dt.date.fromisoformat(m.group(1)) - today()).days <= 120:
        job["deadline"] = m.group(1)
        job["deadline_text"] = m.group(1)[5:].replace("-", "/")
    elif m or "상시채용" in h:  # 마감일이 아주 먼 공고는 사실상 상시채용
        job["deadline_text"] = "상시채용"


# --------------------------------------------------------------------------- 피플앤잡 (외국계)
def peoplenjob(keyword: str) -> list[dict]:
    url = f"https://www.peoplenjob.com/jobs?field=all&q={quote(keyword)}"
    soup = BeautifulSoup(_get(url).text, "html.parser")
    out = []
    for card in soup.select("div.jd-card"):
        a = card.select_one(".jd-card-title a")
        if not a:
            continue
        m = re.search(r"/jobs/(\d+)", a["href"])
        if not m:
            continue
        jid = m.group(1)
        fin = card.select_one(".job-fin-date")
        deadline, deadline_text = None, ""
        if fin:
            deadline_text = _clean(fin.get_text())
            dm = re.match(r"(\d{1,2})\.(\d{1,2})", deadline_text)
            if dm:
                deadline = _month_day_to_date(int(dm.group(1)), int(dm.group(2)))
        loc = card.select_one(".jd-card-meta-location-text")
        career = card.select_one(".jd-card-meta-career-text")
        comp = card.select_one(".jd-card-company")
        out.append({
            "id": f"peoplenjob:{jid}",
            "source": "peoplenjob",
            "title": _clean(a.get_text()),
            "company": _clean(comp.get_text() if comp else ""),
            "url": f"https://www.peoplenjob.com/jobs/{jid}",
            "location": _clean(loc.get_text() if loc else ""),
            "career": _clean(career.get_text() if career else ""),
            "categories": [],
            "deadline": deadline,
            "deadline_text": deadline_text,
            "posted": "",
        })
    return out


# --------------------------------------------------------------------------- 원티드
def wanted(keyword: str) -> list[dict]:
    url = f"https://www.wanted.co.kr/api/chaos/search/v1/results?query={quote(keyword)}&tab=position&limit=50"
    data = _get(url).json()
    out = []
    for p in (data.get("positions") or {}).get("data", []):
        due = p.get("due_time")
        out.append({
            "id": f"wanted:{p['id']}",
            "source": "wanted",
            "title": _clean(p.get("position")),
            "company": _clean((p.get("company") or {}).get("name")),
            "url": f"https://www.wanted.co.kr/wd/{p['id']}",
            "location": _clean((p.get("address") or {}).get("location")),
            "career": "신입 가능" if p.get("is_newbie") else "",
            "categories": [],
            "deadline": due[:10] if due else None,
            "deadline_text": due[:10] if due else "상시",
            "posted": "",
        })
    return out


# --------------------------------------------------------------------------- 링크드인 (외국계)
def linkedin(keyword: str, pages: int = 2) -> list[dict]:
    out = []
    for page in range(pages):
        url = (
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
            f"keywords={quote(keyword)}&location=South%20Korea&start={page * 25}"
        )
        soup = BeautifulSoup(_get(url).text, "html.parser")
        lis = soup.select("li")
        for li in lis:
            link = li.select_one("a.base-card__full-link") or li.select_one("a[href*='/jobs/view/']")
            title = li.select_one("h3")
            if not link or not title:
                continue
            m = re.search(r"-(\d{6,})(?:\?|$)", link["href"]) or re.search(r"/view/(\d+)", link["href"])
            urn = li.select_one("[data-entity-urn]")
            jid = m.group(1) if m else (urn["data-entity-urn"].split(":")[-1] if urn else None)
            if not jid:
                continue
            comp = li.select_one("h4")
            loc = li.select_one(".job-search-card__location")
            t = li.select_one("time")
            out.append({
                "id": f"linkedin:{jid}",
                "source": "linkedin",
                "title": _clean(title.get_text()),
                "company": _clean(comp.get_text() if comp else ""),
                "url": f"https://www.linkedin.com/jobs/view/{jid}",
                "location": _clean(loc.get_text() if loc else ""),
                "career": "",
                "categories": [],
                "deadline": None,
                "deadline_text": "",
                "posted": t.get("datetime", "") if t else "",
            })
        if len(lis) < 10:
            break
    return out


# --------------------------------------------------------------------------- 인크루트
def incruit(keyword: str, pages: int = 2) -> list[dict]:
    out = []
    kw = quote(keyword.encode("cp949"))  # 인크루트 검색은 EUC-KR 인코딩
    for page in range(pages):
        url = f"https://search.incruit.com/list/search.asp?col=job&kw={kw}&startno={page * 30}"
        r = _get(url)
        soup = BeautifulSoup(r.content.decode("cp949", "ignore"), "html.parser")
        rows = soup.select("ul.c_row")
        for row in rows:
            jobno = row.get("jobno")
            a = row.select_one(".cell_mid .cl_top a")
            if not jobno or not a:
                continue
            md = [_clean(x.get_text()) for x in row.select(".cell_mid .cl_md span")]
            cats = [_clean(x.get_text()) for x in row.select(".cell_mid .cl_btm span")]
            last = _clean(row.select_one(".cell_last").get_text(" ") if row.select_one(".cell_last") else "")
            deadline, deadline_text = None, ""
            m = re.search(r"~\s*(\d{1,2})[./](\d{1,2})", last)
            if m:
                deadline = _month_day_to_date(int(m.group(1)), int(m.group(2)))
                deadline_text = f"{int(m.group(1)):02d}/{int(m.group(2)):02d}"
            elif last:
                deadline_text = re.sub(r"\(.*?\)", "", last).strip()
            comp = row.select_one(".cpname")
            out.append({
                "id": f"incruit:{jobno}",
                "source": "incruit",
                "title": _clean(a.get_text()),
                "company": _clean(comp.get_text() if comp else ""),
                "url": f"https://job.incruit.com/jobdb_info/jobpost.asp?job={jobno}",
                "location": md[0] if md else "",
                "career": md[1] if len(md) > 1 else "",
                "categories": cats,
                "deadline": deadline,
                "deadline_text": deadline_text,
                "posted": "",
            })
        if len(rows) < 30:
            break
    return out


# --------------------------------------------------------------------------- 고용24 (워크넷)
def work24(keyword: str) -> list[dict]:
    url = (
        "https://www.work24.go.kr/wk/a/b/1200/retriveDtlEmpSrchList.do?srcKeyword="
        f"{quote(keyword)}&resultCnt=50&pageIndex=1&sortField=DATE&sortOrderBy=DESC"
    )
    soup = BeautifulSoup(_get(url).text, "html.parser")
    out = []
    for chk in soup.select("input[id^=chkboxWantedAuthNo]"):
        row = chk.find_parent("tr")
        a = row.select_one("a[data-emp-detail]") if row else None
        if not a:
            continue
        m = re.search(r"wantedAuthNo=([^&]+)&infoTypeCd=([^&]+)", a["href"])
        if not m:
            continue
        text = row.get_text("|", strip=True)
        dm = re.search(r"마감일\s*:\s*(\d{4}-\d{2}-\d{2})", text)
        parts = [p.strip() for p in text.split("|") if p.strip()]
        loc = next((p for p in parts if re.match(r"^(서울|경기|인천|부산|대구|광주|대전|울산|세종|강원|충북|충남|충청|전북|전남|전라|경북|경남|경상|제주)", p)), "")
        career = next((p for p in parts if re.search(r"신입|경력", p)), "")
        comp = row.select_one("a.cp_name")
        out.append({
            "id": f"work24:{m.group(1)}",
            "source": "work24",
            "title": _clean(a.get_text()),
            "company": _clean(comp.get_text() if comp else ""),
            "url": f"https://www.work24.go.kr/wk/a/b/1500/empDetailAuthView.do?wantedAuthNo={m.group(1)}"
                   f"&infoTypeCd={m.group(2)}&infoTypeGroup=tb_workinfogubun",
            "location": _clean(loc),
            "career": _clean(career),
            "categories": [],
            "deadline": dm.group(1) if dm else None,
            "deadline_text": dm.group(1)[5:].replace("-", "/") if dm else "",
            "posted": "",
        })
    return out


# --------------------------------------------------------------------------- 비즈니스피플 (bzpp.co.kr)
# 검색 결과를 화면에서 그리는 사이트라, 실제 브라우저(Playwright)로 검색 페이지를 열어 읽음
_pw = {"playwright": None, "browser": None}


def _browser():
    if _pw["browser"] is None:
        import atexit

        from playwright.sync_api import sync_playwright
        _pw["playwright"] = sync_playwright().start()
        _pw["browser"] = _pw["playwright"].chromium.launch()

        def _close():
            _pw["browser"].close()
            _pw["playwright"].stop()
        atexit.register(_close)
    return _pw["browser"]


_BZPP_JS = """() => [...document.querySelectorAll('.section_rebox_item')].map(i => {
  const q = s => (i.querySelector(s)?.innerText || '').trim();
  return {href: i.querySelector('h4 a')?.getAttribute('href') || '', job: q('h4'), text: q('p.text'),
          company: q('.companyName'), career: q('.careers'), area: q('.area'),
          deadline: q('.deadline-date.date'), always: q('.deadline-date.success'),
          tags: [...i.querySelectorAll('.tag span')].map(s => s.innerText.trim())};
})"""


def bzpp(keyword: str, pages: int = 2) -> list[dict]:
    page = _browser().new_page(user_agent=UA, locale="ko-KR")
    out = []
    try:
        page.goto(f"https://www.bzpp.co.kr/recruit/recruit?srchRecruitEnterpriseList={quote(keyword)}",
                  wait_until="domcontentloaded", timeout=45000)
        for n in range(1, pages + 1):
            if n > 1:
                page.evaluate(f"goPage({n})")
                page.wait_for_timeout(1500)
            page.wait_for_selector(".section_rebox_item", timeout=20000)
            for r in page.evaluate(_BZPP_JS):
                m = re.search(r"businessDetailView/(\w+)", r["href"])
                if not m:
                    continue
                job, text = _clean(r["job"]), _clean(r["text"])
                title = text if job and job in text else (f"{job} · {text}" if text else job)
                deadline, deadline_text = None, _clean(r["always"]) or ""
                dm = re.search(r"(\d{1,2})\.(\d{1,2})", r["deadline"])
                if dm:
                    deadline = _month_day_to_date(int(dm.group(1)), int(dm.group(2)))
                    deadline_text = f"{int(dm.group(1)):02d}/{int(dm.group(2)):02d}"
                out.append({
                    "id": f"bzpp:{m.group(1)}",
                    "source": "bzpp",
                    "title": title,
                    "company": _clean(r["company"]) or "헤드헌팅(회사 비공개)",
                    "url": f"https://www.bzpp.co.kr/biz/businessDetailView/{m.group(1)}",
                    "location": _clean(r["area"]),
                    "career": _clean(r["career"]),
                    "categories": [t.lstrip("#") for t in r["tags"]],
                    "deadline": deadline,
                    "deadline_text": deadline_text or "채용 시 마감",
                    "posted": "",
                })
            time.sleep(1.2)
    finally:
        page.close()
    return out


# --------------------------------------------------------------------------- 한국관세사회 구인/구직 게시판
# 관세법인·관세사무소가 관세사를 직접 구하는 곳. 표에 '모집분야'가 있어서 '관세사' 공고만 가져옴.
KRCAA_LIST = "https://www.krcaa.or.kr/_Document/Notify/N20201L.aspx?MenuCode=N20201"


def krcaa(keyword: str = "", pages: int = 4) -> list[dict]:
    def soup_of(r: requests.Response) -> BeautifulSoup:
        r.raise_for_status()
        r.encoding = r.apparent_encoding
        return BeautifulSoup(r.text, "html.parser")

    soup = soup_of(_session.get(KRCAA_LIST, timeout=25))
    out = []
    for n in range(1, pages + 1):
        if n > 1:  # 페이지 이동은 화면의 검색 폼을 다시 보내는 방식
            form = soup.select("form")[-1]
            data = {i["name"]: i.get("value", "") for i in form.select("input[name]")
                    if i["name"] not in ("btnSearch", "btnNew")}
            data["gotopage"] = str(n)
            time.sleep(1.2)
            soup = soup_of(_session.post(KRCAA_LIST, data=data, timeout=25))
        rows = soup.select("table.tableList tr")[1:]
        for tr in rows:
            tds = tr.select("td")
            m = re.search(r"fView\('(\d+)'\)", str(tr))
            if len(tds) < 6 or not m:
                continue
            title, company, area, field, career, due = (_clean(td.get_text(" ")) for td in tds[:6])
            if field != "관세사":  # 사무직원·보세사 등은 제외
                continue
            dm = re.match(r"\d{4}-\d{2}-\d{2}", due)
            out.append({
                "id": f"krcaa:{m.group(1)}",
                "source": "krcaa",
                "title": title,
                "company": company,
                "url": f"https://www.krcaa.or.kr/_Document/Notify/N20201V.aspx?MenuCode=N20201&SEQ={m.group(1)}",
                "location": area,
                "career": career,
                "categories": ["관세사"],
                "deadline": dm.group(0) if dm else None,
                "deadline_text": due[5:].replace("-", "/") if dm else due,
                "posted": "",
                "licensed": True,  # 관세사를 뽑는 공고임이 확실함 (제목에 '사무원'이 같이 있어도 남김)
            })
        if not rows:
            break
    return out


# --------------------------------------------------------------------------- 잡알리오 (공공기관 채용정보)
ALIO_URL = "https://job.alio.go.kr/recruit.do"
_ALIO_FIELDS = {"": "", "elig": "관세사 자격", "pref_con": "관세사 우대"}


def alio(keyword: str) -> list[dict]:
    """진행 중인 공공기관 공고 검색. '관세사'는 지원자격·우대조건에서도 찾아 제목 뒤에 표시."""
    _session.get(ALIO_URL, timeout=25)
    out = []
    for st, note in (_ALIO_FIELDS.items() if keyword == "관세사" else [("", "")]):
        r = _session.post(ALIO_URL, data={"pageNo": "1", "keyword": keyword, "search_type": st,
                                          "ing": "2", "pageSet": "50"}, timeout=25)
        r.raise_for_status()
        r.encoding = "utf-8"
        time.sleep(1.2)
        soup = BeautifulSoup(r.text, "html.parser")
        table = next((t for t in soup.select("table") if "채용제목" in t.get_text()), None)
        for tr in (table.select("tr")[1:] if table else []):
            a = tr.select_one("a[href*='recruitview.do']")
            tds = tr.select("td")
            m = re.search(r"idx=(\d+)", a["href"]) if a else None
            if not m or len(tds) < 7:
                continue
            title, org, area, kind, _, due = (_clean(td.get_text(" ")) for td in tds[1:7])
            dm = re.match(r"(\d{2})\.(\d{2})\.(\d{2})", due)
            deadline = f"20{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else None
            out.append({
                "id": f"alio:{m.group(1)}",
                "source": "alio",
                "title": f"{title} · {note}" if note and "관세" not in title else title,
                "company": org,
                "url": f"https://job.alio.go.kr/recruitview.do?idx={m.group(1)}",
                "location": area,
                "career": kind,
                "categories": ["공공기관"],
                "deadline": deadline,
                "deadline_text": deadline[5:].replace("-", "/") if deadline else due,
                "posted": "",
            })
    return out


COLLECTORS = {
    "saramin": saramin,
    "jobkorea": jobkorea,
    "peoplenjob": peoplenjob,
    "wanted": wanted,
    "linkedin": linkedin,
    "incruit": incruit,
    "work24": work24,
    "bzpp": bzpp,
    "krcaa": krcaa,
    "alio": alio,
}

SOURCE_LABELS = {
    "saramin": "사람인",
    "jobkorea": "잡코리아",
    "peoplenjob": "피플앤잡",
    "wanted": "원티드",
    "linkedin": "LinkedIn",
    "incruit": "인크루트",
    "work24": "고용24",
    "bzpp": "비즈니스피플",
    "krcaa": "관세사회",
    "alio": "잡알리오",
}
