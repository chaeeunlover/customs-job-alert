"""카카오톡 '나에게 보내기' 알림.

환경변수
  KAKAO_REST_API_KEY   카카오 개발자 앱의 REST API 키
  KAKAO_CLIENT_SECRET  (선택) 앱에서 Client Secret을 켠 경우
  KAKAO_TOKENS         {"이름": "refresh_token", ...} 형태의 JSON. 받는 사람마다 하나씩
  KAKAO_TOKENS_OUT     (선택) refresh token이 갱신되면 새 JSON을 이 경로에 저장
  KAKAO_ENC_KEY        data/kakao_tokens.enc(암호화된 토큰 파일)를 여는 키.
                       토큰이 갱신되면 이 파일에 다시 암호화해 저장 → 2개월 만료 걱정 없음
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

ENC_PATH = Path(__file__).parent / "data" / "kakao_tokens.enc"


def _fernet(key: str | None = None):
    from cryptography.fernet import Fernet
    return Fernet((key or os.environ["KAKAO_ENC_KEY"]).strip().encode())


def load_tokens(key: str | None = None) -> dict[str, str]:
    """KAKAO_TOKENS 환경변수 + 암호화 파일(있으면 우선)을 합쳐서 읽음."""
    raw = os.environ.get("KAKAO_TOKENS", "").strip()
    tokens = json.loads(raw) if raw else {}
    key = key or os.environ.get("KAKAO_ENC_KEY")
    if key and ENC_PATH.exists():
        tokens.update(json.loads(_fernet(key).decrypt(ENC_PATH.read_bytes())))
    return tokens


def save_tokens(tokens: dict[str, str], key: str | None = None) -> bool:
    key = key or os.environ.get("KAKAO_ENC_KEY")
    if not key:
        return False
    ENC_PATH.parent.mkdir(exist_ok=True)
    ENC_PATH.write_bytes(_fernet(key).encrypt(json.dumps(tokens, ensure_ascii=False).encode()))
    return True

TOKEN_URL = "https://kauth.kakao.com/oauth/token"
MEMO_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"


def _client_params() -> dict:
    p = {"client_id": os.environ["KAKAO_REST_API_KEY"]}
    if os.environ.get("KAKAO_CLIENT_SECRET"):
        p["client_secret"] = os.environ["KAKAO_CLIENT_SECRET"]
    return p


def refresh(refresh_token: str) -> tuple[str, str | None]:
    """access token 발급. refresh token이 갱신되면 두 번째 값으로 돌려줌."""
    r = requests.post(TOKEN_URL, data={
        "grant_type": "refresh_token", "refresh_token": refresh_token, **_client_params()
    }, timeout=20)
    r.raise_for_status()
    d = r.json()
    return d["access_token"], d.get("refresh_token")


def send_text(access_token: str, text: str, url: str, button: str = "공고 보기") -> None:
    template = {
        "object_type": "text",
        "text": text[:200],  # 카카오 텍스트 템플릿 최대 200자
        "link": {"web_url": url, "mobile_web_url": url},
        "button_title": button,
    }
    r = requests.post(MEMO_URL, headers={"Authorization": f"Bearer {access_token}"},
                      data={"template_object": json.dumps(template, ensure_ascii=False)}, timeout=20)
    if r.status_code != 200 or r.json().get("result_code") != 0:
        raise RuntimeError(f"카카오 전송 실패 {r.status_code}: {r.text}")


class KakaoNotifier:
    """등록된 모든 사람에게 같은 메시지를 보냄."""

    def __init__(self) -> None:
        try:
            tokens = load_tokens()
        except Exception as e:
            print(f"[카카오] 토큰 파일을 열 수 없음: {e}")
            tokens = {}
        self.enabled = bool(tokens and os.environ.get("KAKAO_REST_API_KEY"))
        self.tokens: dict[str, str] = tokens if self.enabled else {}
        self.access: dict[str, str] = {}
        self.rotated = False
        for name, rt in list(self.tokens.items()):
            try:
                at, new_rt = refresh(rt)
                self.access[name] = at
                if new_rt and new_rt != rt:
                    self.tokens[name] = new_rt
                    self.rotated = True
            except Exception as e:  # 한 사람이 실패해도 나머지는 계속
                print(f"[카카오] {name} 토큰 갱신 실패: {e}")
        if self.rotated and save_tokens(self.tokens):
            print("[카카오] refresh token 갱신됨 → 암호화 파일에 저장")
        if self.rotated and os.environ.get("KAKAO_TOKENS_OUT"):
            with open(os.environ["KAKAO_TOKENS_OUT"], "w", encoding="utf-8") as f:
                json.dump(self.tokens, f, ensure_ascii=False)
            print("[카카오] refresh token 갱신됨 → 시크릿 업데이트 예정")

    def send(self, text: str, url: str, button: str = "공고 보기") -> int:
        if not self.enabled:
            print("[카카오 미설정] " + text.replace("\n", " / "))
            return 0
        ok = 0
        for name, at in self.access.items():
            try:
                send_text(at, text, url, button)
                ok += 1
            except Exception as e:
                print(f"[카카오] {name} 전송 실패: {e}")
        return ok
