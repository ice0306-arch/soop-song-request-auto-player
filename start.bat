@echo off
chcp 65001 >nul
title SOOP 신청곡 자동재생 서버
echo ============================================================
echo  SOOP 신청곡 자동재생 서버를 시작합니다.
echo ============================================================
where python >nul 2>nul
if %errorlevel% neq 0 (
  echo [오류] Python이 설치되어 있지 않습니다.
  echo README.md의 "Python 3 설치" 부분을 먼저 확인해 주세요.
  pause
  exit /b 1
)
where yt-dlp >nul 2>nul
if %errorlevel% neq 0 (
  echo [경고] yt-dlp를 찾을 수 없습니다. 노래 검색이 안 될 수 있습니다.
  echo README.md의 "yt-dlp 설치" 부분을 확인해 주세요.
  echo (서버는 일단 시작합니다.)
  echo.
)
cd /d "%~dp0"
start "" "http://localhost:8765/player.html"
echo 플레이어: http://localhost:8765/player.html
echo 리스너  : http://localhost:8765/listener.html
echo 오버레이: http://localhost:8765/overlay.html  (OBS 브라우저 소스용)
echo 종료하려면 이 창에서 Ctrl+C를 누르세요.
python server.py
pause
