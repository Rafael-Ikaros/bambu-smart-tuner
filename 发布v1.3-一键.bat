@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================================
echo   v1.3 发布助手
echo ============================================================
echo.
echo [1/3] 把发行说明复制到剪贴板 ...
powershell -NoProfile -Command "Get-Content -Raw -Encoding UTF8 'release\发行说明-v1.3.md' | Set-Clipboard"
echo       已复制，一会儿在网页的 Describe 框里 Ctrl+V 就行
echo.
echo [2/3] 打开 GitHub 新建 Release 页面 ...
start "" "https://github.com/kcn771105/bambu-smart-tuner/releases/new?tag=v1.3&title=v1.3"
echo.
echo [3/3] 打开安装包所在文件夹 ...
start "" explorer.exe /select,"%CD%\release\BambuSmartTuner-v1.3-win64.zip"
echo.
echo ------------------------------------------------------------
echo   剩下这几下：
echo   1. 标题填 v1.3（已带在网址里，通常自动填好）
echo   2. 描述框里按 Ctrl+V 粘贴
echo   3. 把选中的 zip 直接拖到页面下方的附件框
echo      （等它出现文件名和 44.3 MB 再继续）
echo   4. 勾上 Set as the latest release，点 Publish release
echo ------------------------------------------------------------
echo.
pause
