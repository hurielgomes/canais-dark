@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo Stickman Ricksclips - dependencias do Browser
echo ================================================
where npm >nul 2>nul
if errorlevel 1 (
  echo ERRO: npm nao encontrado. Instale Node.js LTS e tente novamente.
  pause
  exit /b 1
)
echo.
echo [1/2] Instalando Playwright localmente neste renderizador...
npm install
if errorlevel 1 (
  echo ERRO ao instalar Playwright.
  pause
  exit /b 1
)
echo.
echo [2/2] Instalando Chromium para o Playwright...
npx playwright install chromium
if errorlevel 1 (
  echo AVISO: Chromium nao foi instalado. O renderizador ainda tentara usar Microsoft Edge instalado no Windows.
  echo Se o Edge nao estiver disponivel, execute: npx playwright install chromium
  pause
  exit /b 1
)
echo.
echo Instalacao concluida. Pode executar o teste Browser novamente.
pause
