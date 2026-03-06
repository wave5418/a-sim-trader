@echo off
REM 推送到 GitHub
REM 使用前请配置 GITHUB_USER 和 GITHUB_REPO

cd /d "%~dp0"

echo ========================================
echo 推送到 GitHub
echo ========================================

REM 设置 GitHub 信息（请修改为你的）
set GITHUB_USER=你的 GitHub 用户名
set GITHUB_REPO=a-sim-trader
set GITHUB_URL=https://github.com/%GITHUB_USER%/%GITHUB_REPO%.git

echo.
echo 当前目录：%cd%
echo.

REM 初始化 Git（如果还没有）
if not exist ".git" (
    echo 初始化 Git 仓库...
    git init
)

REM 添加所有文件
echo 添加文件...
git add .

REM 提交
echo 提交更改...
git commit -m "Initial commit: A 股量化投资系统 v1.0"

REM 查看远程仓库
echo.
echo 当前远程仓库:
git remote -v

echo.
echo 推送前请确认:
echo 1. 已设置正确的 GitHub 用户名
echo 2. 已创建 GitHub 仓库
echo 3. 已配置 Git 凭证
echo.
echo 按任意键继续推送，或 Ctrl+C 取消...
pause

REM 添加远程仓库（如果还没有）
git remote remove origin 2>nul
git remote add origin %GITHUB_URL%

REM 推送
echo 推送到 GitHub...
git push -u origin main

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo 推送成功！
    echo 仓库地址：%GITHUB_URL%
    echo ========================================
) else (
    echo.
    echo ========================================
    echo 推送失败，请检查:
    echo 1. GitHub 用户名是否正确
    echo 2. 仓库是否存在
    echo 3. 是否已配置 Git 凭证
    echo ========================================
)

echo.
pause
