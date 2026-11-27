@echo off
chcp 65001 >nul
cd /d %~dp0
git add -A
git commit -m "feat: 成都 15 分钟生活圈交互地图（单文件 Folium）"
git push -u origin main --force
pause
