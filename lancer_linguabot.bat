@echo off
cd /d "%~dp0"
call venv\Scripts\activate
set LLM_PROVIDER=gemini
set LLM_MODEL=gemini-3.8-flash
set /p GEMINI_API_KEY=Collez votre cle Gemini puis appuyez sur Entree : 
streamlit run app.py
pause
