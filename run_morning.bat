@echo off
REM A 股模拟交易器 - 早盘交易 (09:25)
cd /d "%~dp0"
python strategy.py morning
python journal.py
echo 早盘交易完成 %date% %time%
