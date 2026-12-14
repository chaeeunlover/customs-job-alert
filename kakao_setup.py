"""카카오톡 알림 받을 사람 등록 도우미 (사람마다 한 번씩 실행).

  python kakao_setup.py

1) 브라우저에서 카카오 로그인 → '카카오톡 메시지 전송' 동의
2) 받은 토큰을 kakao_tokens.json 에 이름별로 저장
3) 본인 카톡으로 테스트 메시지 발송
"""
from __future__ import annotations

import http.server
import json
import os
import threading
import urllib.parse
import webbrowser
from pathlib import Path

import requests

import kakao

PORT = 8765
REDIRECT_URI = f"http://localhost:{PORT}/callback"
TOKENS_FILE = Path(__file__).parent / "kakao_tokens.json"
KEY_FILE = Path(__file__).parent / "kakao_key.txt"


def main() -> None:
    key = os.environ.get("KAKAO_REST_API_KEY") or (KEY_FILE.read_text().strip() if KEY_FILE.exists() else "")
    if not key:
        key = input("카카오 REST API 키를 붙여넣으세요: ").strip()
        KEY_FILE.write_text(key)
    os.environ["KAKAO_REST_API_KEY"] = key
    name = input("알림 받을 사람 이름 (예: 재영, 여자친구): ").strip() or "나"

    got: dict = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("<h2>카카오 연결 완료! 이 창은 닫아도 됩니다.</h2>".encode())

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("localhost", PORT), Handler)
    t = threading.Thread(target=server.handle_request)
    t.start()
    url = "https://kauth.kakao.com/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": key, "redirect_uri": REDIRECT_URI, "response_type": "code",
        "scope": "talk_message", "prompt": "login",  # 매번 로그인 창 → 다른 사람 계정으로도 등록 가능
    })
    print(f"\n브라우저가 열립니다. '{name}'의 카카오 계정으로 로그인하고 메시지 전송에 동의해 주세요.")
    webbrowser.open(url)
    t.join()
    server.server_close()

    if "code" not in got:
        raise SystemExit(f"로그인 실패: {got}")
    r = requests.post(kakao.TOKEN_URL, data={
        "grant_type": "authorization_code", "redirect_uri": REDIRECT_URI, "code": got["code"],
        **kakao._client_params(),
    }, timeout=20)
    if r.status_code != 200:
        raise SystemExit(f"토큰 발급 실패: {r.text}")
    tok = r.json()

    tokens = json.loads(TOKENS_FILE.read_text(encoding="utf-8")) if TOKENS_FILE.exists() else {}
    tokens[name] = tok["refresh_token"]
    TOKENS_FILE.write_text(json.dumps(tokens, ensure_ascii=False), encoding="utf-8")

    kakao.send_text(tok["access_token"],
                    f"✅ {name}님, 관세 채용 알림 연결 완료!\n앞으로 새 관세 공고가 올라오면 여기로 알려드릴게요.",
                    "https://www.saramin.co.kr", "확인")
    print(f"\n완료! {name}님 카톡 '나와의 채팅'에 테스트 메시지를 보냈습니다.")
    print(f"현재 등록된 사람: {', '.join(tokens)}  (저장 위치: {TOKENS_FILE.name})")


if __name__ == "__main__":
    main()
