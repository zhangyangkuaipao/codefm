@echo off
chcp 65001 >nul
echo ================================
echo 文件脱敏工具自动打包脚本
echo ================================
echo.

echo 正在检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误：未找到Python环境
    echo 请确保已安装Python并添加到PATH环境变量
    pause
    exit /b 1
)
echo ✅ Python环境检查通过

echo.
echo 正在检查PyInstaller...
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo ⚠️  未安装PyInstaller，正在安装...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo ❌ 安装PyInstaller失败
        pause
        exit /b 1
    )
    echo ✅ PyInstaller安装完成
) else (
    echo ✅ PyInstaller已安装
)

echo.
echo 开始打包...
echo ================

REM 清理之前的构建文件
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM 执行打包命令
python -m PyInstaller ^
    --onedir ^
    --windowed ^
    --noconfirm ^
    --clean ^
    --name "文件脱敏工具" ^
    --add-data "config.yaml;." ^
    --add-data "resources;resources" ^
    --hidden-import "PyQt5.QtCore" ^
    --hidden-import "PyQt5.QtGui" ^
    --hidden-import "PyQt5.QtWidgets" ^
    --hidden-import "yaml" ^
    --hidden-import "loguru" ^
    --exclude-module "matplotlib" ^
    --exclude-module "scipy" ^
    --exclude-module "sklearn" ^
    --exclude-module "tensorflow" ^
    --exclude-module "torch" ^
    main.py

if errorlevel 1 (
    echo.
    echo ❌ 打包失败
    echo 请检查错误信息并重试
    pause
    exit /b 1
)

echo.
echo ✅ 打包完成！
echo.
echo 输出目录: dist\文件脱敏工具\
echo 主程序: dist\文件脱敏工具\文件脱敏工具.exe
echo.

REM 检查输出文件
if exist "dist\文件脱敏工具\文件脱敏工具.exe" (
    echo 🎉 可执行文件生成成功！
    echo.
    echo 是否打开输出目录？(Y/N)
    set /p opendir=
    if /i "%opendir%"=="Y" (
        explorer "dist\文件脱敏工具"
    )
) else (
    echo ❌ 未找到可执行文件，打包可能失败
)

echo.
pause