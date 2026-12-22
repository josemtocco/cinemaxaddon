@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo  Gerando a lista CineMax (canais ao vivo)...
echo  Fonte: addon Stremio CineMax
echo ============================================================

where python >nul 2>nul
if errorlevel 1 (
  where py >nul 2>nul
  if errorlevel 1 (
    echo [ERRO] Python nao encontrado. Instale em https://www.python.org/downloads/
    pause
    exit /b 1
  )
  set PY=py
) else (
  set PY=python
)

%PY% gerar_cinemax.py
if errorlevel 1 (
  echo.
  echo [ERRO] Falha ao gerar a lista. Veja as mensagens acima.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  Pronto! Lista gerada em:
echo    playlists\cinemax.m3u
echo ============================================================
echo.

set /p PUB="Deseja enviar a lista para o GitHub agora? (S/N): "
if /i "%PUB%"=="S" (
  where git >nul 2>nul || (echo [ERRO] Git nao encontrado. Instale em https://git-scm.com/download/win & pause & exit /b 1)
  if not exist playlists mkdir playlists
  git add playlists/cinemax.m3u
  git commit -m "Atualizacao da lista CineMax"
  git pull --rebase --autostash origin main
  git push origin HEAD:main
  echo.
  echo Enviado para o GitHub.
)

echo.
pause
