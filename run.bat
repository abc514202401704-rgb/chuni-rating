@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 第一次執行會先安裝需要的套件，請稍等...
py -m pip install -q -r requirements.txt
py -m streamlit run app.py
pause
