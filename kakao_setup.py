"""카카오톡 알림 받을 사람 등록 도우미 (사람마다 한 번씩 실행).

  python kakao_setup.py 재영
  python kakao_setup.py 여자친구

1) 브라우저에서 카카오 로그인 → '카카오톡 메시지 전송' 동의
2) 받은 토큰을 암호화해서 data/kakao_tokens.enc 에 저장 (키는 이 PC의 kakao_enc_key.txt)
3) 본인 카톡으로 테스트 메시지 발송
4) GitHub 저장소 비밀값(KAKAO_REST_API_KEY, KAKAO_ENC_KEY 등) 자동 등록
"""
from __future__ import annotations

import http.server
import json
import os
import shutil
import subprocess
import time
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

import requests

import kakao

HERE = Path(__file__).parent
PORT = 8765
REDIRECT_URI = f"http://localhost:{PORT}/callback"
TOKENS_FILE = HERE / "kakao_tokens.json"     # 평문 백업 (GitHub에 안 올라감)
KEY_FILE = HERE / "kakao_key.txt"            # REST API 키 (GitHub에 안 올라감)
SECRET_FILE = HERE / "kakao_secret.txt"      # Client Secret (있을 때만, GitHub에 안 올라감)
ENC_KEY_FILE = HERE / "kakao_enc_key.txt"    # 토큰 암호화 키 (GitHub에 안 올라감)
DASHBOARD = "https://chaeeunlover.github.io/customs-job-alert/#pick"


def _clipboard() -> str:
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                           capture_output=True, text=True, encoding="utf-8", timeout=10)
        return r.stdout.strip()
    except Exception:
        return ""


def _is_rest_key(v: str) -> bool:
    return len(v) == 32 and all(c in "0123456789abcdef" for c in v)


def _is_secret(v: str) -> bool:
    return len(v) == 32 and v.isalnum() and not _is_rest_key(v)


def _collect_keys() -> tuple[str, str]:
    """크롬에서 두 복사 아이콘을 아무 순서로 눌러도 클립보드를 보고 알아서 구분."""
    key = KEY_FILE.read_text().strip() if KEY_FILE.exists() else ""
    secret = SECRET_FILE.read_text().strip() if SECRET_FILE.exists() else ""
    if not _is_rest_key(key):
        key = ""
    if not _is_secret(secret):
        secret = ""
    if key and secret:
        return key, secret
    print("크롬 카카오 화면에서 복사 아이콘 2개를 눌러 주세요 (순서 상관없음):")
    print("  ① 맨 위 'REST API 키' 옆   ② 아래 '클라이언트 시크릿 > 카카오 로그인' 코드 옆")
    print("(기다리는 중...)")
    while not (key and secret):
        v = _clipboard()
        if not key and _is_rest_key(v):
            key = v
            KEY_FILE.write_text(v)
            print("  ✔ REST API 키 확인" + ("" if secret else " — 이제 ② 시크릿 코드 복사 아이콘을 눌러 주세요"))
        elif not secret and _is_secret(v):
            secret = v
            SECRET_FILE.write_text(v)
            print("  ✔ 시크릿 코드 확인" + ("" if key else " — 이제 ① REST API 키 복사 아이콘을 눌러 주세요"))
        time.sleep(1)
    print()
    return key, secret


def _enc_key() -> str:
    if not ENC_KEY_FILE.exists():
        from cryptography.fernet import Fernet
        ENC_KEY_FILE.write_text(Fernet.generate_key().decode())
    return ENC_KEY_FILE.read_text().strip()


def _login(key: str, name: str) -> dict:
    got: dict = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" not in q and "error" not in q:  # favicon 등 다른 요청은 무시
                self.send_response(204)
                self.end_headers()
                return
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = "카카오 연결 완료! 이 창은 닫아도 됩니다." if "code" in got else "연결이 취소됐어요. 다시 실행해 주세요."
            self.wfile.write(f"<h2 style='font-family:sans-serif'>{msg}</h2>".encode())

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("localhost", PORT), Handler)
    url = "https://kauth.kakao.com/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": key, "redirect_uri": REDIRECT_URI, "response_type": "code",
        "scope": "talk_message", "prompt": "login",  # 매번 로그인 창 → 다른 사람 계정으로도 등록 가능
    })
    print(f"\n브라우저가 열립니다. '{name}'의 카카오 계정으로 로그인하고 [동의하고 계속하기]를 눌러 주세요.")
    print(f"(브라우저가 안 열리면 이 주소를 직접 여세요)\n{url}\n")
    webbrowser.open(url)
    while not got:
        server.handle_request()
    server.server_close()
    if "code" not in got:
        raise SystemExit(f"로그인 실패: {got}")
    r = requests.post(kakao.TOKEN_URL, data={
        "grant_type": "authorization_code", "redirect_uri": REDIRECT_URI, "code": got["code"],
        **kakao._client_params(),
    }, timeout=20)
    if r.status_code != 200:
        raise SystemExit(f"토큰 발급 실패: {r.text}")
    return r.json()


def _set_secret(name: str, value: str) -> bool:
    if not shutil.which("gh"):
        return False
    r = subprocess.run(["gh", "secret", "set", name], input=value, text=True, cwd=HERE,
                       capture_output=True)
    if r.returncode != 0:
        print(f"  {name} 등록 실패: {r.stderr.strip()}")
    return r.returncode == 0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    key, secret = _collect_keys()
    os.environ["KAKAO_REST_API_KEY"] = key
    if secret:
        os.environ["KAKAO_CLIENT_SECRET"] = secret
    first = not TOKENS_FILE.exists()
    default = "재영" if first else "여자친구"
    name = (sys.argv[1] if len(sys.argv) > 1 else input(f"알림 받을 사람 이름 (그냥 Enter면 '{default}'): ")).strip() or default

    tok = _login(key, name)

    enc_key = _enc_key()
    tokens = kakao.load_tokens(enc_key) if kakao.ENC_PATH.exists() else {}
    if TOKENS_FILE.exists():
        tokens = {**json.loads(TOKENS_FILE.read_text(encoding="utf-8")), **tokens}
    tokens[name] = tok["refresh_token"]
    TOKENS_FILE.write_text(json.dumps(tokens, ensure_ascii=False), encoding="utf-8")
    kakao.save_tokens(tokens, enc_key)

    kakao.send_text(tok["access_token"],
                    f"✅ {name}님, 관세 채용 알림 연결 완료!\n"
                    "매주 월요일 아침 9시에 새 ⭐ 추천 관세 공고를 모아서 보내드릴게요.",
                    DASHBOARD, "추천 공고 보기")
    print(f"\n완료! {name}님 카톡 '나와의 채팅'에 테스트 메시지를 보냈습니다.")
    print(f"현재 등록된 사람: {', '.join(tokens)}")

    print("\nGitHub 비밀값 등록 중...")
    ok = _set_secret("KAKAO_REST_API_KEY", key) and _set_secret("KAKAO_ENC_KEY", enc_key)
    if secret:
        ok = _set_secret("KAKAO_CLIENT_SECRET", secret) and ok
    print("GitHub 등록 완료." if ok else "GitHub 등록을 못 했어요. Claude에게 알려 주세요.")
    print("\n이 창은 닫아도 됩니다. Claude에게 '연결했어'라고 말해 주세요.")


if __name__ == "__main__":
    main()
