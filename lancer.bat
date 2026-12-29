@echo off
REM Lance ce tableau de bord en local (environnement conda dkc), puis ouvre le navigateur.
cd /d "%~dp0"
start "" "http://localhost:8503/"
"%USERPROFILE%\anaconda3\envs\dkc\python.exe" -m streamlit run app.py --server.port 8503
