# SOOP 신청곡 자동재생 시스템

별풍선 10개 + 메시지(곡명/가수)로 들어온 신청곡을 내 Windows 컴퓨터에서
유튜브 원곡으로 자동 재생하는 로컬 시스템입니다.

**동작 요약**
- 시청자가 별풍선 **10개**를 쏘면서 메시지로 곡명을 보내면 → 신청곡으로 인식
- 재생 중인 곡이 없으면 바로 재생, 있으면 대기열에 누적 → 순서대로 자동 재생
- 유튜브 원곡으로 재생 (MR 아님)

**위플랩과의 관계 (중요)**
- 위플랩은 이 신청곡 시스템의 트리거가 **아닙니다**. 위플랩에는 신청곡 자동재생
  기능도, 외부 플레이어로 후원 정보를 넘겨주는 웹훅/API도 없습니다.
- 위플랩은 그대로 **후원 알림·채팅 오버레이 표시용**으로만 쓰고,
  신청 감지는 SOOP 자체(Chat SDK)에서 합니다. 이 폴더의 `listener.html`이 그 역할을 합니다.

---

## 1. 준비물

| 준비물 | 용도 |
|---|---|
| Windows PC | 방송용 컴퓨터 (이 시스템이 돌아갈 컴퓨터) |
| Python 3 | 서버 실행용 (`python server.py`) |
| yt-dlp | 유튜브 검색용 (API 키 없이 곡 찾기) |
| SOOP Developers 앱 | SOOP 채팅·후원 이벤트를 받기 위한 CLIENT_ID / CLIENT_SECRET / access_token |
| OBS Studio (또는 프리즘) | 화면에 오버레이 + 소리를 방송에 내보내기 |

---

## 2. Python 3 설치

1. https://www.python.org/downloads/ 에서 Python 3을 받아 설치합니다.
2. 설치할 때 **"Add python.exe to PATH" 체크박스를 꼭 체크**하세요.
3. 설치 확인: `Win + R` → `cmd` 입력 → 아래 명령이 버전 숫자를 보여야 합니다.

```cmd
python --version
```

## 3. yt-dlp 설치 (유튜브 검색용)

API 키 없이 곡명을 유튜브 영상으로 찾으려면 yt-dlp가 필요합니다.
아래 둘 중 하나를 선택하세요.

**방법 A — winget (Windows 10/11, 권장):**
```cmd
winget install yt-dlp
```

**방법 B — pip:**
```cmd
pip install yt-dlp
```

설치 확인:
```cmd
yt-dlp --version
```

> yt-dlp가 없으면 서버는 시작되지만 노래 검색이 안 됩니다.
> 그 경우 플레이어 대기열에 "유튜브에서 직접 찾기" 링크가 뜨니,
> 링크를 눌러 직접 영상을 골라야 합니다.
> 또는 `config.json`에 `youtube_api_key`를 넣으면 YouTube Data API v3로 검색합니다.

---

## 4. SOOP Developers 가입 + 앱 만들기

신청 감지는 SOOP Chat SDK로 합니다. 내 방송에만 연결됩니다.

1. https://developers.sooplive.com/ 에 접속해 로그인합니다.
2. **My Account**에서 애플리케이션을 만듭니다.
3. 발급받은 **CLIENT_ID / CLIENT_SECRET**을 받아둡니다.
4. **access_token**을 발급받습니다. (발급 절차는 SOOP Developers 문서 참고)
   - 참고 문서: https://developers.afreecatv.com/docs/api/getting-started
5. 스코프 주의: 공개(Public) 스코프는 바로 만들 수 있지만,
   **Consent 스코프는 별도 심사 신청**이 필요할 수 있습니다.
   연결이 안 되면 이 부분을 먼저 의심하세요.

🔒 **CLIENT_SECRET과 access_token은 절대 다른 사람과 공유하지 마세요.**
이 값들은 `listener.html` 브라우저 메모리에만 있고, 이 서버로 보내지 않습니다.

---

## 5. config.json 설정

`config.example.json`을 복사해 `config.json`으로 만든 뒤, 메모장으로 열어 내 채널 ID를 넣습니다. `config.json`은 개인 설정이라 공개 레포에 올리지 않습니다.

```json
{
  "channel_id": "내 SOOP 스테이션 ID",
  "balloon_count": 10,
  "port": 8765,
  "youtube_api_key": "",
  "yt_dlp_path": "yt-dlp"
}
```

- `channel_id`: 참고용 메모 — SDK는 access_token 소유자의 방송에 자동 연결하므로 연결에 쓰이지 않습니다. 비워둬도 됩니다.
- `balloon_count`: 신청으로 인정할 별풍선 개수 (기본 10)
- `youtube_api_key`: 비워두면 yt-dlp로 검색합니다. yt-dlp가 안 될 때만 넣으세요.
- `port`: 서버 포트 (기본 8765, 바꿀 필요 없음)

---

## 6. 실행

1. 이 폴더의 **`start.bat`을 더블클릭**합니다.
   (또는 cmd에서 `python server.py`)
2. 브라우저가 자동으로 열리면서 플레이어가 뜹니다.
   - 플레이어: http://localhost:8765/player.html
   - 리스너: http://localhost:8765/listener.html
   - 오버레이(OBS용): http://localhost:8765/overlay.html
3. **방송 시작 전, 플레이어의 "▶ 재생 시작" 버튼을 한 번 꼭 누르세요.**
   브라우저 자동재생 정책 때문에 이 클릭 한 번이 없으면 소리가 안 나올 수 있습니다.
   이후부터는 신청이 들어오면 자동으로 재생됩니다.

---

## 7. OBS 설정

**소리 (플레이어 오디오를 방송에 내보내기):**
1. OBS → 소스 `+` → **브라우저**
2. URL: `http://localhost:8765/player.html`
3. 너비 1280, 높이 720 (대략)
4. "브라우저 소스에 대한 오디오 제어" 체크가 켜져 있는지 확인
5. 이 소스의 화면은 가려도 됩니다. 소리만 필요합니다.
   (화면에도 플레이어를 보이고 싶으면 그대로 두세요)

**화면 오버레이 (지금 재생 중 / 다음 곡 표시):**
1. OBS → 소스 `+` → **브라우저**
2. URL: `http://localhost:8765/overlay.html`
3. 너비 1920, 높이 1080
4. 배경이 투명하게 표시됩니다. 원하는 위치에 배치하세요.

**위플랩 오버레이는 그대로 유지합니다.** 후원 알림·채팅 표시는 위플랩이 계속 담당합니다.

---

## 8. 리스너 연결 (신청 감지 시작)

1. http://localhost:8765/listener.html 을 엽니다.
2. CLIENT_ID / CLIENT_SECRET / access_token을 입력합니다. (채널 ID는 참고용 — SDK가 access_token 소유자의 방송에 자동 연결하므로 입력 안 해도 됩니다.)
3. **연결**을 누릅니다.
4. 상태가 "연결됨"이 되면 방송을 시작합니다.

**신청이 인식되는 과정:**
1. 시청자가 별풍선 10개를 쏩니다 → 리스너가 후원 이벤트를 감지해 노란색으로 표시
2. 그 사람이 **10초 안에** 채팅으로 곡명을 보냅니다 → 그 메시지가 신청곡이 됩니다
3. 제목이 서버로 보내지고 유튜브에서 찾아 대기열에 들어갑니다
4. 재생 중인 곡이 없으면 바로 재생, 있으면 대기열 뒤에 붙습니다

---

## 9. 첫 방송 전 테스트 절차 (꼭 순서대로)

1. `start.bat` 실행 → 플레이어에서 "▶ 재생 시작" 클릭
2. 플레이어의 **"10개 별풍선 신청 시뮬레이션"** 버튼 클릭
   → "아이유 - 밤편지"가 대기열에 추가되고 재생돼야 합니다.
3. **"일반 채팅 시뮬레이션"** 버튼 클릭
   → 대기열에 아무것도 추가되면 안 됩니다.
4. 리스너 페이지에서 **수동 테스트**로 곡 하나를 직접 보내봅니다.
5. (가능하면) 실제 방송에서 지인에게 별풍선 10개 + 곡명 테스트를 부탁합니다.
   → 리스너 **디버그 로그**에 후원 이벤트가 찍히는지 확인합니다.
6. OBS에서 오버레이가 보이는지, 소리가 방송에 나가는지 확인합니다.

---

## 10. 안 될 때

### 디버그 로그에 아무것도 안 찍혀요
- 리스너 연결 상태가 "연결됨"인지 확인하세요.
- CLIENT_ID / CLIENT_SECRET / access_token이 맞는지 확인하세요.
- Consent 스코프 심사가 필요한 기능일 수 있습니다. SOOP Developers 문서를 확인하세요.
- SDK 스크립트(https://static.sooplive.com/build/chat-sdk/sooplive-chat-sdk.js) 로드에
  인터넷이 필요합니다.

### 로그에는 찍히는데 신청으로 안 잡혀요
- **검증됨 (2026-12-07, SDK 소스 직접 확인):** 리스너는 이제 SDK의 실제 API를 씁니다.
  `handleMessageReceived((action, message) => ...)` 하나로 모든 이벤트가 오고,
  일반 채팅은 action `"MESSAGE"`, 광고 별풍선은 `"ADBALLOON_GIFTED"`입니다.
  일반 별풍선(SVC_SENDBALLOON, 코드 18)은 message 핸들러가 없어서
  `bindDebuggingChannel`로 오는 원시 패킷(code 18)으로만 잡힙니다.
- 별풍선 패킷이 찍히는데 개수가 다르게 읽히면, 로그에 찍힌 실제 패킷 배열을 보고
  `listener.html` 안의 **EVENT_CONFIG.balloonPacketCountIndex**를 고치세요.
  (SDK 안의 샘플 패킷 기준으로는 인덱스 4가 개수입니다.)
- `on` / `addEventListener` / `subscribe` / `onMessage` / `init` / `setChannel`
  메서드는 SDK에 없습니다. 예전 버전의 리스너가 이 방식들을 시도했다면 이미 고쳐져 있습니다.

### 노래 검색이 안 돼요 ("검색 실패" 표시)
- cmd에서 `yt-dlp --version`이 되는지 확인하세요. 안 되면 3번 설치를 다시 하세요.
- 또는 `config.json`에 `youtube_api_key`를 넣으면 YouTube Data API v3로 검색합니다.
- 대기열의 "유튜브에서 직접 찾기" 링크로 직접 영상을 열어 확인할 수 있습니다.

### 영상이 재생되다 다음 곡으로 넘어가요
- 그 영상은 임베드(퍼가기)가 금지된 영상일 가능성이 큽니다.
  플레이어는 자동으로 다음 곡으로 넘기고 실패로 표시합니다.
- 같은 곡의 다른 영상(공식 채널 업로드 등)이 재생되는지 확인하세요.

### 소리가 안 나요
- 플레이어에서 "▶ 재생 시작" 버튼을 눌렀는지 확인하세요.
- 볼륨 슬라이더가 0이 아닌지, OBS 브라우저 소스의 오디오가 켜져 있는지 확인하세요.
- OBS 오디오 믹서에서 해당 브라우저 소스의 볼륨이 올라가 있는지 확인하세요.

### 큐가 서버를 껐다 켜도 남아 있어요
- 의도된 동작입니다. 큐는 `queue.json`에 저장됩니다.
  비우려면 플레이어의 "대기열 비우기"를 누르거나 `queue.json`을 지우고 서버를 재시작하세요.

---

## 파일 목록

| 파일 | 설명 |
|---|---|
| `server.py` | 서버 (Python 표준 라이브러리만 사용). 큐 관리 + 유튜브 검색 |
| `player.html` | 메인 플레이어 (유튜브 재생 + 대기열 관리 + 테스트 버튼) |
| `listener.html` | SOOP Chat SDK 리스너 (별풍선 10개 + 메시지 감지) |
| `overlay.html` | OBS용 오버레이 (지금 재생 중 / 다음 곡) |
| `config.json` | 설정 (채널 ID, 별풍선 개수, 포트, API 키) |
| `start.bat` | Windows 실행 파일 (더블클릭) |
| `queue.json` | 대기열 저장 파일 (자동 생성) |
| `README.md` | 이 문서 |

## 참고 링크

- SOOP Developers: https://developers.sooplive.com/
- SOOP Developers 문서 (시작하기): https://developers.afreecatv.com/docs/api/getting-started
- SOOP Chat SDK: https://static.sooplive.com/build/chat-sdk/sooplive-chat-sdk.js
