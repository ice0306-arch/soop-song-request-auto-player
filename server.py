#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SOOP 신청곡 자동재생 서버 (Windows 로컬용)
Python 3 표준 라이브러리만 사용. 외부 의존성 없음.

실행:  python server.py
       또는 Windows에서 start.bat 더블클릭
접속:  http://localhost:8765/player.html  (재생용)
       http://localhost:8765/listener.html (SOOP 채팅 감지용)
       http://localhost:8765/overlay.html  (OBS 브라우저 소스용)

동작:
- 별풍선 10개 + 메시지 신청은 listener.html(SOUP Chat SDK)이 감지해
  /api/add 로 제목을 보냄.
- 이 서버는 제목을 받아 YouTube videoId를 찾고(yt-dlp 우선, 없으면
  YouTube Data API v3, 둘 다 안 되면 수동 검색 URL 반환) 큐에 넣음.
- 큐는 queue.json 파일에 저장돼 서버를 껐다 켜도 유지됨.
"""
import json
import os
import re
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
QUEUE_PATH = os.path.join(BASE_DIR, "queue.json")

# ---------- 설정 ----------
def load_config():
    defaults = {
        "channel_id": "",
        "balloon_count": 10,
        "port": 8765,
        "youtube_api_key": "",
        "yt_dlp_path": "yt-dlp",
    }
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            user = json.load(f)
        defaults.update(user)
    except FileNotFoundError:
        print("[경고] config.json이 없어 기본값을 사용합니다.")
    except Exception as e:
        print(f"[경고] config.json 읽기 실패: {e} — 기본값을 사용합니다.")
    return defaults

CONFIG = load_config()
PORT = int(CONFIG.get("port", 8765))

# ---------- 큐 (메모리 + queue.json 저장) ----------
_lock = threading.Lock()
_queue = []  # 각 항목: {"id": n, "title": str, "requester": str,
             #  "video_id": str|None, "youtube_url": str|None,
             #  "manual_url": str|None, "status": "queued"|"playing"|"failed",
             #  "error": str|None}
_next_id = 1

def load_queue():
    global _queue, _next_id
    try:
        with open(QUEUE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        _queue = data if isinstance(data, list) else []
        ids = [it.get("id", 0) for it in _queue if isinstance(it, dict)]
        _next_id = (max(ids) + 1) if ids else 1
        print(f"[큐] queue.json에서 {_queue.__len__()}개 불러옴")
    except FileNotFoundError:
        _queue = []
    except Exception as e:
        print(f"[경고] queue.json 읽기 실패: {e}")
        _queue = []

def save_queue():
    try:
        with open(QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump(_queue, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[경고] queue.json 저장 실패: {e}")

load_queue()

# ---------- YouTube 검색 ----------
def search_youtube(query):
    """제목/가수 문자열에서 YouTube videoId를 찾는다.
    반환: (video_id|None, title|None, error|None)
    1순위 yt-dlp (API 키 불필요), 2순위 YouTube Data API v3 (키 필요).
    둘 다 실패하면 video_id=None + manual_url을 호출자가 만든다.
    """
    # 1) yt-dlp
    yt_dlp = CONFIG.get("yt_dlp_path", "yt-dlp") or "yt-dlp"
    try:
        result = subprocess.run(
            [yt_dlp, f"ytsearch1:{query}", "--get-id", "--get-title",
             "--no-playlist", "--no-warnings"],
            capture_output=True, text=True, timeout=30,
        )
        lines = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
        if result.returncode == 0 and lines:
            # --get-id --get-title 출력: 첫 줄이 제목, 마지막 줄이 ID인 경우가 많음.
            # 안전하게: 11자 ID 패턴을 찾는다.
            video_id = None
            for ln in lines:
                if re.fullmatch(r"[A-Za-z0-9_-]{11}", ln):
                    video_id = ln
                    break
            title = lines[0] if lines else query
            if video_id:
                print(f"[검색] yt-dlp 성공: {query} -> {video_id} ({title})")
                return video_id, title, None
        print(f"[검색] yt-dlp 결과 없음/실패 (rc={result.returncode}): {result.stderr[:200]}")
    except FileNotFoundError:
        print("[검색] yt-dlp를 찾을 수 없습니다. README의 설치 방법을 보세요.")
    except subprocess.TimeoutExpired:
        print("[검색] yt-dlp 시간 초과 (30초)")
    except Exception as e:
        print(f"[검색] yt-dlp 실행 오류: {e}")

    # 2) YouTube Data API v3 (키가 있을 때만)
    api_key = (CONFIG.get("youtube_api_key") or "").strip()
    if api_key:
        try:
            params = urllib.parse.urlencode({
                "part": "snippet", "q": query, "type": "video",
                "maxResults": 1, "key": api_key,
            })
            url = f"https://www.googleapis.com/youtube/v3/search?{params}"
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.load(resp)
            items = data.get("items", [])
            if items:
                item = items[0]
                video_id = item["id"]["videoId"]
                title = item["snippet"]["title"]
                print(f"[검색] YouTube API 성공: {query} -> {video_id}")
                return video_id, title, None
            print("[검색] YouTube API 결과 없음")
        except Exception as e:
            print(f"[검색] YouTube API 오류: {e}")

    return None, None, "yt-dlp와 YouTube API 모두 검색에 실패했습니다."

def manual_search_url(query):
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)

# ---------- 큐 조작 ----------
def add_to_queue(title, requester=""):
    title = (title or "").strip()
    if not title:
        return None, "제목이 비어 있습니다."
    requester = (requester or "").strip()
    video_id, found_title, err = search_youtube(title)
    with _lock:
        global _next_id
        item = {
            "id": _next_id,
            "title": found_title or title,
            "query": title,
            "requester": requester,
            "video_id": video_id,
            "youtube_url": f"https://www.youtube.com/watch?v={video_id}" if video_id else None,
            "manual_url": manual_search_url(title),
            "status": "queued",
            "error": err if not video_id else None,
        }
        _next_id += 1
        _queue.append(item)
        save_queue()
    print(f"[추가] #{item['id']} '{item['title']}' 신청자={requester or '-'} "
          f"video_id={video_id or '(검색 실패)'}")
    return item, None

# ---------- HTTP 핸들러 ----------
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def log_message(self, fmt, *args):
        sys.stderr.write("[http] %s\n" % (fmt % args))

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/queue":
            with _lock:
                self._send_json({
                    "queue": list(_queue),
                    "config": {
                        "channel_id": CONFIG.get("channel_id", ""),
                        "balloon_count": CONFIG.get("balloon_count", 10),
                    },
                })
            return
        if parsed.path == "/api/health":
            self._send_json({"ok": True, "queue_len": len(_queue)})
            return
        # 그 외는 정적 파일 (player.html / overlay.html / listener.html 등)
        if parsed.path == "/":
            self.path = "/player.html"
        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/add":
            data = self._read_json()
            item, err = add_to_queue(data.get("title", ""), data.get("requester", ""))
            if err:
                self._send_json({"ok": False, "error": err}, status=400)
            else:
                self._send_json({"ok": True, "item": item})
            return
        if parsed.path == "/api/skip":
            # 현재 재생 중인(첫 번째) 항목을 큐에서 빼고 다음 곡으로
            with _lock:
                removed = _queue.pop(0) if _queue else None
                save_queue()
            print(f"[스킵] #{removed['id']} '{removed['title']}'" if removed else "[스킵] 큐가 비어 있음")
            self._send_json({"ok": True, "removed": removed})
            return
        if parsed.path == "/api/remove":
            data = self._read_json()
            target = data.get("id")
            with _lock:
                before = len(_queue)
                _queue[:] = [it for it in _queue if it.get("id") != target]
                save_queue()
            print(f"[삭제] id={target} ({before} -> {len(_queue)})")
            self._send_json({"ok": True})
            return
        if parsed.path == "/api/clear":
            with _lock:
                _queue.clear()
                save_queue()
            print("[초기화] 큐 전체 삭제")
            self._send_json({"ok": True})
            return
        if parsed.path == "/api/fail":
            # player.html이 임베드 금지 등으로 재생 실패했을 때 해당 곡을 실패 표시하고 넘김
            data = self._read_json()
            target = data.get("id")
            with _lock:
                for it in _queue:
                    if it.get("id") == target:
                        it["status"] = "failed"
                        it["error"] = data.get("error") or "재생 실패 (임베드 금지 등)"
                save_queue()
            print(f"[실패] id={target} 재생 실패로 표시")
            self._send_json({"ok": True})
            return
        self._send_json({"ok": False, "error": "알 수 없는 API 경로입니다."}, status=404)

def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("=" * 60)
    print(" SOOP 신청곡 자동재생 서버")
    print(f" 플레이어 : http://localhost:{PORT}/player.html")
    print(f" 리스너   : http://localhost:{PORT}/listener.html")
    print(f" 오버레이 : http://localhost:{PORT}/overlay.html  (OBS용)")
    print(f" 채널 ID  : {CONFIG.get('channel_id') or '(config.json에 입력 필요)'}")
    print(f" 별풍선   : {CONFIG.get('balloon_count', 10)}개")
    print(" 종료하려면 Ctrl+C")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
        server.shutdown()

if __name__ == "__main__":
    main()
