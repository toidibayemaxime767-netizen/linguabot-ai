@echo off
cd /d "%~dp0"
call venv\Scripts\activate
set LLM_PROVIDER=gemini
set /p GEMINI_API_KEY=Collez votre cle Gemini puis appuyez sur Entree : 
set /p LLM_MODEL=Modele principal (Entree = gemini-3.8-flash) : 
if "%LLM_MODEL%"=="" set LLM_MODEL=gemini-3.8-flash
set /p LLM_FALLBACK_MODELS=Modele de secours (facultatif, Entree pour ignorer) : 
start "LinguaBot API" cmd /k "uvicorn api:app --port 8000"
timeout /t 10 /nobreak >nul
streamlit run frontend.py
pause
