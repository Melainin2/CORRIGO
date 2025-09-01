# Corrigo

Application éducative pour la correction grammaticale du français (Streamlit + FastAPI).
Identité visuelle: blanc + orange.

## Structure
```
corrigo/
├─ backend/
│  ├─ app.py
│  └─ requirements.txt
└─ frontend/
   ├─ streamlit_app.py
   ├─ requirements.txt
   └─ pages/
      ├─ 2_Exercices.py
      └─ 3_Grammaire.py
```

## Lancer en local (Windows)

### Backend
```powershell
cd corrigo\backend
python -m venv .venv
.\.venv\Scripts\Activate
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 9000 --reload
```

### Frontend
Dans une autre fenêtre:
```powershell
cd corrigo\frontend
python -m venv .venv
.\.venv\Scripts\Activate
pip install -r requirements.txt
$env:BACKEND_URL = "http://127.0.0.1:9000"
streamlit run streamlit_app.py
```

## Notes
- `/correct` est POST uniquement (normal si le navigateur affiche *Method Not Allowed*).
- L'API publique LanguageTool a des limites de débit (429). Attendre quelques secondes et réessayer.
