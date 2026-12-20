"""관세 채용공고 수집 → 새 공고 카톡 알림 → 대시보드(docs/index.html) 생성.

실행: python main.py            (수집 + 알림 + 대시보드)
      python main.py --no-notify (알림 없이 수집과 대시보드만)
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

import config
import sources
from kakao import KakaoNotifier

ROOT = Path(__file__).parent
STATE_PATH = ROOT / "data" / "state.json"
DOCS = ROOT / "docs"
TEMPLATE = ROOT / "dashboard_template.html"
DASHBOARD_URL = os.environ.get("DASHBOARD_URL", "").strip()


# ------------------------------------------------------------------ 판별 로직
def _has_term(text: str, terms: list[str]) -> bool:
    low = text.lower()
    for t in terms:
        t = t.lower()
        if re.fullmatch(r"[a-z ]+", t):
            if re.search(rf"\b{re.escape(t)}\b", low):
                return True
        elif t in low:
            return True
    return False


def in_region(job: dict) -> bool:
    loc = (job.get("location") or "").strip()
    if loc.lower() in ("", "south korea", "korea", "대한민국", "한국"):
        return True  # 근무지를 알 수 없으면 일단 남겨둠
    return _has_term(loc + " " + job["title"], config.REGIONS)


def tag_of(job: dict) -> str:
    return "관세법인" if _has_term(job["company"] + " " + job["title"], config.FIRM_TERMS) else "기업"


def wants_licensed(title: str) -> bool:
    t = re.sub(r"관세사무|관세사사무소", "", title)
    return "관세사" in t or "licensed customs" in t.lower()


def level_of(job: dict) -> str | None:
    """조건에 맞으면 'core'/'related', 아니면 None."""
    if job.get("licensed"):  # 관세사회 게시판의 '모집분야: 관세사' 공고는 제목과 상관없이 수집
        return "core" if in_region(job) else None
    title_wo_office = re.sub(r"관세사?사무소", "", job["title"])  # '○○관세사무소'는 제외어로 보지 않음
    if _has_term(title_wo_office, config.EXCLUDE_TERMS):
        return None
    if not in_region(job):
        return None
    if config.FIRM_ONLY_IF_LICENSED and tag_of(job) == "관세법인" and not wants_licensed(job["title"]):
        return None
    if _has_term(job["title"], config.CORE_TERMS):
        return "core"
    if config.INCLUDE_RELATED and _has_term(
            job["title"] + " " + " ".join(job.get("categories", [])), config.RELATED_TERMS):
        return "related"
    return None


def _has_name(text: str, terms: list[str]) -> bool:
    """회사명 매칭. 'sk', 'lg' 같은 영문 약어는 앞뒤가 영문자가 아닐 때만 (SK하이닉스 O, Desk X)."""
    low = text.lower()
    for t in terms:
        t = t.lower()
        if re.fullmatch(r"[a-z0-9&. ]+", t):
            if re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", low):
                return True
        elif t in low:
            return True
    return False


def pick_of(job: dict) -> str | None:
    """⭐ 추천 사유(대기업/외국계/Big4 관세법인/공공기관). 근무지가 서울·인천이 아니면 None."""
    loc = job.get("location") or ""
    if not _has_term(loc, config.PICK_REGIONS):
        return None
    company = "" if (job.get("company") or "").startswith("헤드헌팅") else job.get("company") or ""
    for reason, names in config.PICK_COMPANIES.items():
        if company and _has_name(company, names):
            return reason
    if "외국계" in job["title"]:  # 헤드헌팅 공고는 회사명이 없어서 제목으로 판단
        return "외국계"
    return None


def should_notify(job: dict) -> bool:
    if job.get("level") != "core":
        return False
    if job.get("deadline") and job["deadline"] < sources.today().isoformat():
        return False
    if config.NOTIFY_ONLY_PICKS and not job.get("pick"):
        return False
    return job["tag"] == "관세법인" or config.NOTIFY_COMPANY


def _norm_company(name: str) -> str:
    return re.sub(r"\(주\)?|㈜|주식회사|\(유\)?|유한회사|[\s\W_]", "", name.lower())


def is_same_posting(a: dict, b: dict) -> bool:
    """회사 이름 앞부분이 같고 제목이 충분히 비슷하면 같은 공고로 봄 (사이트마다 제목이 조금씩 다름)."""
    ca, cb = _norm_company(a["company"]), _norm_company(b["company"])
    # '관세법인○○' / '○○관세사무소'처럼 흔한 말은 빼고 진짜 이름끼리 비교 (관세법인율림 ≠ 관세법인조양)
    na, nb = (re.sub(r"관세법인|합동관세사무소|관세사사무소|관세사무소|회계법인|customs", "", c) for c in (ca, cb))
    if not na or not nb or na[:4] != nb[:4]:
        return False
    ta = re.sub(r"[\s\W_]|\.\.\.", "", a["title"].lower()).replace(ca, "")
    tb = re.sub(r"[\s\W_]|\.\.\.", "", b["title"].lower()).replace(cb, "")
    short, long_ = sorted([ta, tb], key=len)
    if len(short) >= 8 and long_.startswith(short):  # 고용24처럼 제목이 잘린 경우
        return True
    return difflib.SequenceMatcher(None, ta, tb).ratio() >= 0.6


def merge_into(other: dict, job: dict) -> None:
    also = other.setdefault("also", [])
    if job["url"] != other["url"] and not any(a["url"] == job["url"] for a in also):
        also.append({"source": job["source"], "url": job["url"]})


def dup_keys(job: dict) -> list[str]:
    """같은 공고가 여러 사이트에 올라온 경우를 찾기 위한 키."""
    c = _norm_company(job["company"])
    t = re.sub(r"[\s\W_]", "", job["title"].lower())
    keys = [f"{c}|{t}"]
    if len(t) >= 12:  # 제목이 충분히 구체적이면 회사 표기가 달라도 같은 공고로 봄
        keys.append(f"*|{t}")
    return keys


def d_day(deadline: str | None) -> int | None:
    if not deadline:
        return None
    return (dt.date.fromisoformat(deadline) - sources.today()).days


# ------------------------------------------------------------------ 상태 저장
def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"initialized": False, "jobs": {}, "archived": []}


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(exist_ok=True)
    state["archived"] = state["archived"][-5000:]
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ 수집
def collect() -> tuple[list[dict], dict]:
    found: dict[str, dict] = {}
    report = {}
    for src, keywords in config.SEARCH_KEYWORDS.items():
        fn = sources.COLLECTORS[src]
        n, errors = 0, []
        for kw in keywords:
            try:
                for job in fn(kw):
                    if job["id"] not in found:
                        found[job["id"]] = job
                        n += 1
            except Exception as e:
                errors.append(f"{kw}: {e.__class__.__name__} {str(e)[:120]}")
        report[src] = {"count": n, "errors": errors}
        print(f"[수집] {sources.SOURCE_LABELS[src]}: {n}건" + (f" (오류 {len(errors)}: {errors[0]})" if errors else ""))
    return list(found.values()), report


# ------------------------------------------------------------------ 알림 문구
def job_message(job: dict, header: str) -> str:
    dd = d_day(job.get("deadline"))
    if dd is not None:
        due = f"⏰ 마감 {job['deadline'][5:].replace('-', '/')} (D-{dd})" if dd > 0 else "⏰ 오늘 마감"
    else:
        due = f"⏰ {job.get('deadline_text') or '마감일 공고 확인'}"
    meta = " · ".join(x for x in [job.get("location"), job.get("career")] if x)
    if job.get("pick"):
        header = f"⭐ {header.lstrip('🔔⏰ ')} · 추천({job['pick']})"
    lines = [
        f"{header} [{sources.SOURCE_LABELS[job['source']]}]",
        "",
        f"🏢 {job['company']}",
        f"📌 {job['title']}",
    ]
    if meta:
        lines.append(f"📍 {meta}")
    lines.append(due)
    return "\n".join(lines)


def summary_message(jobs: list[dict], header: str) -> str:
    lines = [f"{header} {len(jobs)}건", ""]
    shown = 0
    for j in jobs:
        line = f"{'⭐' if j.get('pick') else '•'} {j['company'][:12]} - {j['title'][:24]}"
        if len("\n".join(lines + [line])) > 170:
            break
        lines.append(line)
        shown += 1
    if shown < len(jobs):
        lines.append(f"외 {len(jobs) - shown}건")
    return "\n".join(lines)


def job_link(job: dict) -> str:
    """카톡 링크는 등록된 도메인(대시보드)으로만 열려서, 대시보드에서 그 공고를 띄우는 주소로 보냄.
    (사람인 등 다른 사이트 주소를 넣으면 카카오가 기본 도메인 첫 화면으로 바꿔 버림)"""
    if not DASHBOARD_URL:
        return job["url"]
    return DASHBOARD_URL + "#job=" + urllib.parse.quote(job["id"], safe="")


def notify(kakao: KakaoNotifier, jobs: list[dict], header: str) -> None:
    if not jobs:
        return
    if len(jobs) <= config.MAX_INDIVIDUAL_MESSAGES:
        for j in jobs:
            kakao.send(job_message(j, header), job_link(j))
    else:
        if all(j.get("pick") for j in jobs):
            header = "⭐ 새 추천 관세 공고"
        kakao.send(summary_message(jobs, header), (DASHBOARD_URL + "#pick") if DASHBOARD_URL else jobs[0]["url"],
                   "대시보드에서 보기")


def weekly_message(picks: list[dict], others: int) -> str:
    lines = [f"📅 이번 주 새 ⭐ 추천 관세 공고 {len(picks)}건" if picks else "📅 이번 주 새 ⭐ 추천 관세 공고는 없어요", ""]
    shown = 0
    for j in picks:
        dd = d_day(j.get("deadline"))
        due = f" (D-{dd})" if dd is not None and dd > 0 else ""
        line = f"⭐ {j['company'][:10]} - {j['title'][:22]}{due}"
        if len("\n".join(lines + [line])) > 175:
            break
        lines.append(line)
        shown += 1
    if shown < len(picks):
        lines.append(f"외 ⭐ {len(picks) - shown}건")
    if others:
        lines.append(f"그 외 새 관세 공고 {others}건")
    return "\n".join(lines)


def send_weekly(kakao: KakaoNotifier, state: dict) -> None:
    """매주 정해진 요일·시각 이후 첫 실행에서, 그동안 쌓인 새 공고를 카톡 1통으로 보냄."""
    now = dt.datetime.now(sources.KST)
    year, week, _ = now.isocalendar()
    week_key = f"{year}-W{week:02d}"
    # 정해진 요일에만 보냄. 그날 실행이 모두 실패하면 다음 주에 같이 보냄
    if state.get("weekly_sent") == week_key or now.weekday() != config.WEEKLY_WEEKDAY \
            or now.hour < config.WEEKLY_HOUR:
        return
    today_s = now.date().isoformat()
    jobs = [state["jobs"][i] for i in state.get("weekly_pending", []) if i in state["jobs"]]
    jobs = [j for j in jobs if not (j.get("deadline") and j["deadline"] < today_s)]
    picks = sorted([j for j in jobs if j.get("pick")], key=lambda j: j.get("deadline") or "9999")
    others = len(jobs) - len(picks)
    if not config.NOTIFY_ONLY_PICKS:
        picks, others = sorted(jobs, key=lambda j: (not j.get("pick"), j.get("deadline") or "9999")), 0
    if picks or others:
        url = (DASHBOARD_URL + "#pick") if DASHBOARD_URL else (picks or jobs)[0]["url"]
        kakao.send(weekly_message(picks, others), url, "대시보드에서 보기")
    if kakao.enabled:
        state["weekly_pending"] = []
        state["weekly_sent"] = week_key


# ------------------------------------------------------------------ 대시보드
def render_dashboard(state: dict, report: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    now = dt.datetime.now(sources.KST)
    jobs = []
    for j in state["jobs"].values():
        jobs.append({k: j.get(k) for k in [
            "id", "source", "title", "company", "url", "location", "career", "deadline",
            "deadline_text", "tag", "level", "first_seen", "also", "notify", "categories", "pick"]})
    payload = {
        "updated": now.strftime("%Y-%m-%d %H:%M"),
        "today": now.date().isoformat(),
        "sources": sources.SOURCE_LABELS,
        "report": report,
        "jobs": jobs,
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", data)
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    (DOCS / "jobs.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ 메인
def main() -> None:
    no_notify = "--no-notify" in sys.argv
    state = load_state()
    today = sources.today()
    today_s = today.isoformat()

    raw, report = collect()
    relevant = []
    for j in raw:
        j["level"] = level_of(j)
        if j["level"]:
            relevant.append(j)
    print(f"[필터] 전체 {len(raw)}건 중 관세 관련 {len(relevant)}건 "
          f"(핵심 {sum(j['level'] == 'core' for j in relevant)}건)")

    by_key = {k: jid for jid, j in state["jobs"].items() for k in dup_keys(j)}
    archived = set(state["archived"])
    new_jobs = []
    for job in relevant:
        jid = job["id"]
        if jid in state["jobs"]:
            cur = state["jobs"][jid]
            cur["last_seen"] = today_s
            for k in ("title", "company", "location", "career", "categories", "level"):
                if job.get(k):
                    cur[k] = job[k]
            if job.get("deadline"):
                cur["deadline"], cur["deadline_text"] = job["deadline"], job["deadline_text"]
            continue
        keys = dup_keys(job)
        hit = next((by_key[k] for k in keys if k in by_key and by_key[k] in state["jobs"]), None)
        if not hit:
            hit = next((oid for oid, o in state["jobs"].items() if is_same_posting(o, job)), None)
        if hit:  # 다른 사이트에 같은 공고가 이미 있음
            other = state["jobs"][hit]
            also = other.setdefault("also", [])
            if not any(a["url"] == job["url"] for a in also):
                also.append({"source": job["source"], "url": job["url"]})
            other["last_seen"] = today_s
            continue
        if jid in archived:
            continue
        job["tag"] = tag_of(job)
        job["first_seen"] = today_s
        job["last_seen"] = today_s
        job["also"] = []
        state["jobs"][jid] = job
        for k in keys:
            by_key[k] = jid
        new_jobs.append(job)

    # 잡코리아는 상세 페이지에서 마감일 보완
    for job in [j for j in new_jobs if j["source"] == "jobkorea" and not j.get("deadline")][:60]:
        try:
            sources.jobkorea_deadline(job)
        except Exception as e:
            print(f"[잡코리아 마감일] {job['url']} 실패: {e}")

    # 저장된 공고끼리 중복이면 먼저 본 공고로 합침
    kept: list[dict] = []
    for jid, job in sorted(state["jobs"].items(), key=lambda kv: kv[1].get("first_seen", "")):
        twin = next((k for k in kept if is_same_posting(k, job)), None)
        if twin:
            merge_into(twin, job)
            for a in job.get("also", []):
                merge_into(twin, a)
            del state["jobs"][jid]
        else:
            kept.append(job)
    new_jobs = [j for j in new_jobs if j["id"] in state["jobs"]]

    # 기준이 바뀌었을 수 있으니 저장된 공고도 다시 검사해서 안 맞으면 제거
    for jid, job in list(state["jobs"].items()):
        job["level"] = level_of(job)
        if not job["level"]:
            del state["jobs"][jid]
    new_jobs = [j for j in new_jobs if j["id"] in state["jobs"]]
    for job in state["jobs"].values():
        job["pick"] = pick_of(job)
        job["notify"] = should_notify(job)

    to_notify = [j for j in new_jobs if j["notify"]]
    # 주간 알림용으로 이번 주 새 공고를 모아 둠
    pending = state.setdefault("weekly_pending", [])
    for j in new_jobs:
        if j["level"] == "core" and j["id"] not in pending:
            pending.append(j["id"])
    to_notify.sort(key=lambda j: (not j["pick"], j["tag"] != "기업", j.get("deadline") or "9999"))
    print(f"[신규] {len(new_jobs)}건 (알림 대상 {len(to_notify)}건, ⭐ 추천 {sum(bool(j['pick']) for j in to_notify)}건)")

    # 마감 임박 리마인드
    reminders = []
    if config.REMIND_DAYS_BEFORE:
        for j in state["jobs"].values():
            dd = d_day(j.get("deadline"))
            if j.get("notify") and dd is not None and 0 <= dd <= config.REMIND_DAYS_BEFORE \
                    and not j.get("reminded") and j["first_seen"] != today_s:
                reminders.append(j)

    if not no_notify:
        kakao = KakaoNotifier()
        if not state["initialized"]:
            picks = [j for j in state["jobs"].values() if j.get("pick")]
            kakao.send(
                "✅ 관세 채용 알림이 시작됐어요!\n\n"
                f"지금 진행 중인 관세 공고 {len(state['jobs'])}건, 그중 ⭐ 추천 {len(picks)}건이에요.\n"
                + ("앞으로 매주 월요일 아침에 한 주 동안 새로 올라온 ⭐ 추천 공고를 모아서 알려드릴게요."
                   if config.NOTIFY_MODE == "weekly" else "앞으로 새 ⭐ 추천 공고가 올라오면 바로 알려드릴게요."),
                (DASHBOARD_URL + "#pick") if DASHBOARD_URL else "https://www.saramin.co.kr", "추천 공고 보기")
            state["weekly_pending"] = []  # 연결 전에 쌓인 공고는 첫 주간 알림에서 뺌 (대시보드에는 있음)
            y, w, _ = dt.datetime.now(sources.KST).isocalendar()
            state["weekly_sent"] = f"{y}-W{w:02d}"  # 시작한 주에는 주간 알림을 또 보내지 않음
        elif config.NOTIFY_MODE == "instant":
            notify(kakao, to_notify, "🔔 새 관세 공고")
            notify(kakao, reminders, "⏰ 마감 임박")
            state["weekly_pending"] = []
        else:
            send_weekly(kakao, state)
            notify(kakao, reminders, "⏰ 마감 임박")
        for j in reminders:
            j["reminded"] = True
        if kakao.enabled:  # 카톡 연결 전에는 '시작 알림'을 아껴둠
            state["initialized"] = True

    # 오래된 공고 정리
    for jid, j in list(state["jobs"].items()):
        dd = d_day(j.get("deadline"))
        last = dt.date.fromisoformat(j.get("last_seen", today_s))
        if (dd is not None and dd < -config.DROP_AFTER_DEADLINE_DAYS) or \
                (dd is None and (today - last).days > config.DROP_UNSEEN_DAYS):
            state["archived"].append(jid)
            del state["jobs"][jid]

    save_state(state)
    render_dashboard(state, report)
    print(f"[완료] 대시보드 공고 {len(state['jobs'])}건")


if __name__ == "__main__":
    main()
