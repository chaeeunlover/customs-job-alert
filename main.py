"""관세 채용공고 수집 → 새 공고 카톡 알림 → 대시보드(docs/index.html) 생성.

실행: python main.py            (수집 + 알림 + 대시보드)
      python main.py --no-notify (알림 없이 수집과 대시보드만)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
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


def level_of(job: dict) -> str | None:
    """'core'(제목에 핵심어) / 'related'(직무분류에만 관련어) / None(무관)"""
    if _has_term(job["title"], config.EXCLUDE_TERMS):
        return None
    if _has_term(job["title"], config.CORE_TERMS):
        return "core"
    if _has_term(job["title"] + " " + " ".join(job.get("categories", [])), config.RELATED_TERMS):
        return "related"
    return None


def tag_of(job: dict) -> str:
    return "관세법인" if _has_term(job["company"] + " " + job["title"], config.FIRM_TERMS) else "기업"


def wants_licensed(title: str) -> bool:
    t = re.sub(r"관세사무|관세사사무소", "", title)
    return "관세사" in t or "licensed customs" in t.lower()


def should_notify(job: dict) -> bool:
    if job.get("level") != "core":
        return False
    if _has_term(job["title"], config.NOTIFY_EXCLUDE_TERMS):
        return False
    if job.get("deadline") and job["deadline"] < sources.today().isoformat():
        return False
    if job["tag"] == "관세법인":
        return (not config.NOTIFY_FIRM_ONLY_IF_LICENSED) or wants_licensed(job["title"])
    return config.NOTIFY_COMPANY


def dup_keys(job: dict) -> list[str]:
    """같은 공고가 여러 사이트에 올라온 경우를 찾기 위한 키."""
    c = re.sub(r"\(주\)|㈜|주식회사|\(유\)|유한회사|[\s\W_]", "", job["company"].lower())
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
        line = f"• {j['company'][:12]} - {j['title'][:24]}"
        if len("\n".join(lines + [line])) > 170:
            break
        lines.append(line)
        shown += 1
    if shown < len(jobs):
        lines.append(f"외 {len(jobs) - shown}건")
    return "\n".join(lines)


def notify(kakao: KakaoNotifier, jobs: list[dict], header: str) -> None:
    if not jobs:
        return
    if len(jobs) <= config.MAX_INDIVIDUAL_MESSAGES:
        for j in jobs:
            kakao.send(job_message(j, header), j["url"])
    else:
        kakao.send(summary_message(jobs, header), DASHBOARD_URL or jobs[0]["url"], "전체 보기")


# ------------------------------------------------------------------ 대시보드
def render_dashboard(state: dict, report: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    now = dt.datetime.now(sources.KST)
    jobs = []
    for j in state["jobs"].values():
        jobs.append({k: j.get(k) for k in [
            "id", "source", "title", "company", "url", "location", "career", "deadline",
            "deadline_text", "tag", "level", "first_seen", "also", "notify"]})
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

    for job in state["jobs"].values():
        job["notify"] = should_notify(job)

    to_notify = [j for j in new_jobs if j["notify"]]
    to_notify.sort(key=lambda j: (j["tag"] != "기업", j.get("deadline") or "9999"))
    print(f"[신규] {len(new_jobs)}건 (알림 대상 {len(to_notify)}건)")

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
            active = [j for j in state["jobs"].values() if j["notify"]]
            kakao.send(
                "✅ 관세 채용 알림이 시작됐어요!\n\n"
                f"지금 진행 중인 관세 공고 {len(state['jobs'])}건을 모았고, "
                f"그중 알림 대상은 {len(active)}건이에요.\n앞으로 새 공고가 올라오면 바로 알려드릴게요.",
                DASHBOARD_URL or "https://www.saramin.co.kr", "전체 공고 보기")
        else:
            notify(kakao, to_notify, "🔔 새 관세 공고")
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
