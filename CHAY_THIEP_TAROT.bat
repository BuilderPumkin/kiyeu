@echo off
cd /d "%~dp0"
if not exist node_modules (
  echo Dang cai dat thu vien...
  call npm install
)
echo Dang khoi dong Thiep Tarot JoJo K28 tai http://localhost:5176 ...
start "" "http://localhost:5176"
call npm run dev
