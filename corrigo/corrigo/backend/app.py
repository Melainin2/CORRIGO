from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import difflib

app = FastAPI(title="Corrigo Backend (Cloud API)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CorrectionRequest(BaseModel):
    text: str
    language: str = "fr"

@app.get("/health")
async def health():
    return {"status": "ok", "mode": "cloud-api", "tool": "LanguageTool public"}

@app.post("/correct")
async def correct_text(req: CorrectionRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Le texte ne peut pas être vide.")

    url = "https://api.languagetool.org/v2/check"
    payload = {"text": text, "language": req.language}

    try:
        r = requests.post(url, data=payload, timeout=15)
        r.raise_for_status()
        res = r.json()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erreur appel API: {e}")

    corrected = text
    for m in reversed(res.get("matches", [])):
        reps = m.get("replacements") or []
        if not reps:
            continue
        replacement = reps[0].get("value", "")
        offset = m.get("offset", 0)
        length = m.get("length", 0)
        try:
            corrected = corrected[:offset] + replacement + corrected[offset+length:]
        except Exception:
            pass

    diff_html = difflib.HtmlDiff().make_table(
        text.split(), corrected.split(),
        "Texte original", "Texte corrigé",
        context=True, numlines=1
    )

    return {
        "input_text": text,
        "corrected_text": corrected,
        "matches": res.get("matches", []),
        "nb_corrections": len(res.get("matches", [])),
        "diff_html": diff_html,
    }
