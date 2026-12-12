@echo off
cd /d "%~dp0"
echo Instalando o Playwright (Node) do motor Stickman...
where node >nul 2>nul || (echo Node.js nao encontrado. Instale em nodejs.org & pause & exit /b)
call npm install --no-audit --no-fund
pause
