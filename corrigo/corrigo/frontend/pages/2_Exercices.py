# -- coding: utf-8 --
import json, os, io, random, textwrap
from pathlib import Path
from datetime import datetime

import streamlit as st
import pandas as pd

# شهادة PDF
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.lib.colors import Color

import streamlit as st

# Update page config with better styling
st.set_page_config(
    page_title="Exercices — Corrigo",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced styling with better colors and typography
PRIMARY = "#FF6F3C"
SECONDARY = "#2E2E2E"
BG_LIGHT = "#FFFFFF"

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
    
    .stApp {
        background-color: #FAFAFA;
    }
    
    .main {
        padding: 2rem;
    }
    
    h1, h2, h3, h4 {
        font-family: 'Inter', sans-serif;
        color: #1A1A1A;
        font-weight: 600;
    }
    
    .stSelectbox label {
        color: #4A4A4A;
        font-weight: 500;
    }
    
    .stButton>button {
        background: linear-gradient(90deg, #FF6F3C 0%, #FF8B3C 100%);
        color: white;
        border: none;
        padding: 0.5rem 1.5rem;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(255,111,60,0.2);
    }
    
    .level-badge {
        display: inline-flex;
        align-items: center;
        padding: 0.4rem 1rem;
        border-radius: 999px;
        font-size: 0.9rem;
        font-weight: 500;
        margin: 0.3rem;
    }
    
    .level-badge.unlocked {
        background-color: #FFF4EE;
        color: #FF6F3C;
        border: 1px solid #FFE4D6;
    }
    
    .level-badge.locked {
        background-color: #F5F5F5;
        color: #9E9E9E;
        border: 1px solid #EEEEEE;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("## 📚 Exercices de français")
st.markdown("### Choisissez votre niveau")

# --------------------- إعداد التخزين المحلي للتقدّم ---------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "exercises"  # مكان ملفات CSV الاختيارية
DATA_DIR.mkdir(exist_ok=True)
PROGRESS_FILE = BASE_DIR / "progress_exercises.json"

DEFAULT_LEVELS = ["A1","A2","A3","B1","B2","B3","C1","C2","C3"]
PASS_THRESHOLD = 80  # % للنجاح والفتح
QUESTIONS_PER_SESSION = 10  # عدد أسئلة الجلسة

def load_progress():
    if PROGRESS_FILE.exists():
        try:
            return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    # افتراضي: A1 فقط مفتوح
    return {"unlocked": ["A1"], "scores": {}}  # scores: {level: {"best":%, "date": "..."}}

def save_progress(p):
    try:
        PROGRESS_FILE.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

if "progress" not in st.session_state:
    st.session_state.progress = load_progress()

# --------------------- مصدر الأسئلة ---------------------
# يمكن وضع ملفات CSV لكل مستوى داخل exercises/{level}.csv بهيكل:
# type,question,options,answer,explanation
# type in ["mcq","gap"]; options مفصولة بـ " | " في حالة MCQ
# إذا لم توجد ملفات، نستعمل عينات مضمّنة:

SAMPLE_BANK = {
    "A1": [
        {"type":"mcq","question":"Choisissez l’article défini correct : ___ pomme est rouge.",
         "options":["Le","La","Les"],"answer":"La",
         "explanation":"« pomme » est féminin singulier → La pomme."},
        {"type":"gap","question":"Je ___ (être) étudiant.","answer":"suis",
         "explanation":"Je suis / Tu es / Il est…"}
    ],
    "A2": [
        {"type":"mcq","question":"Quelle phrase est correcte ?",
         "options":["Je vais au école.","Je vais à l'école.","Je vais à le école."],
         "answer":"Je vais à l'école.",
         "explanation":"Devant un mot commençant par voyelle, « à le » → « à l’ »."},
        {"type":"gap","question":"Nous ___ (avoir) un examen demain.","answer":"avons",
         "explanation":"Nous avons."}
    ],
    "A3": [
        {"type":"mcq","question":"Lequel est un adjectif ?",
         "options":["rapidement","rapide","rapidité"],"answer":"rapide",
         "explanation":"« rapide » adjectif ; « rapidement » adverbe ; « rapidité » nom."},
        {"type":"gap","question":"Ils ___ (aller) au cinéma hier.","answer":"sont allés",
         "explanation":"Passé composé avec « aller » (être) : Ils sont allés."}
    ],
    "B1": [
        {"type":"mcq","question":"Quel temps exprime l’habitude ?",
         "options":["Imparfait","Passé simple","Plus-que-parfait"],"answer":"Imparfait",
         "explanation":"L’imparfait sert souvent à décrire une habitude passée."},
        {"type":"gap","question":"Si j’___ (avoir) le temps, je viendrai.","answer":"ai",
         "explanation":"Si + présent → futur simple."}
    ],
    "B2": [
        {"type":"mcq","question":"Quel connecteur marque la concession ?",
         "options":["car","pour que","bien que"],"answer":"bien que",
         "explanation":"« bien que » introduit une concession (subjonctif)."},
        {"type":"gap","question":"Il est important que tu ___ (faire) attention.","answer":"fasses",
         "explanation":"Après « il est important que » → subjonctif présent."}
    ],
    "B3": [
        {"type":"mcq","question":"Laquelle est une voix passive correcte ?",
         "options":["On construit la maison par Paul.","La maison est construite par Paul.",
                    "La maison a construit par Paul."],
         "answer":"La maison est construite par Paul.",
         "explanation":"Sujet subit l’action + « être » + participe passé."},
        {"type":"gap","question":"Il a dit qu’il ___ (venir) le lendemain.","answer":"viendrait",
         "explanation":"Discours indirect → futur dans le passé (conditionnel présent)."}
    ],
    "C1": [
        {"type":"mcq","question":"Quel registre de langue ? « Je ne puis vous rejoindre. »",
         "options":["Familier","Soutenu","Courant"],"answer":"Soutenu",
         "explanation":"« puis » → registre soutenu."},
        {"type":"gap","question":"Quoiqu’il ___ (être) tard, il continua.","answer":"fût",
         "explanation":"Subjonctif imparfait après « quoique » dans un style soutenu."}
    ],
    "C2": [
        {"type":"mcq","question":"Lequel illustre une anaphore ?",
         "options":["Répetition d’un son","Répétition d’un mot en début de phrase",
                    "Opposition de deux idées"],"answer":"Répétition d’un mot en début de phrase",
         "explanation":"Anaphore = répétition en tête de phrases/vers."},
        {"type":"gap","question":"Il aurait fallu que vous ___ (venir) plus tôt.","answer":"soyiez" if False else "veniez",
         "explanation":"Subjonctif passé: « que vous veniez ». (forme attendue: veniez)."}
    ],
    "C3": [
        {"type":"mcq","question":"Quelle tournure est la plus élégante (style académique) ?",
         "options":["Ça a été décidé hier.","Il a été décidé hier que…","On a décidé hier."],
         "answer":"Il a été décidé hier que…",
         "explanation":"Tournure impersonnelle passive, registre soutenu."},
        {"type":"gap","question":"Il eût mieux valu qu’ils ___ (savoir) cela.","answer":"sussent" if False else "sachent",
         "explanation":"Selon registre : subjonctif imparfait « sussent » (littéraire) ; admis : « sachent »."}
    ],
}

def load_csv_for_level(level:str):
    csv_path = DATA_DIR / f"{level}.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        items = []
        for _,r in df.iterrows():
            t = str(r.get("type","mcq")).strip()
            q = str(r.get("question","")).strip()
            a = str(r.get("answer","")).strip()
            exp = str(r.get("explanation","")).strip()
            if t=="mcq":
                opts = [o.strip() for o in str(r.get("options","")).split("|") if str(o).strip()]
                items.append({"type":"mcq","question":q,"options":opts,"answer":a,"explanation":exp})
            else:
                items.append({"type":"gap","question":q,"answer":a,"explanation":exp})
        return items
    return SAMPLE_BANK.get(level, [])

# --------------------- واجهة اختيار المستوى ---------------------
progress = st.session_state.progress
unlocked = set(progress.get("unlocked", ["A1"]))

# عرض مستويات بشكل شارات
st.markdown("*Niveaux disponibles*")
row=""
for lv in DEFAULT_LEVELS:
    if lv in unlocked:
        row += f"<span class='level-pill unlocked'>🔓 {lv}</span>"
    else:
        row += f"<span class='level-pill locked lock'>🔒 {lv}</span>"
st.markdown(row, unsafe_allow_html=True)

# اختيار مستوى — نعرض الكل مع وسم المقفلة
level_labels = [f\"{lv} — {'débloqué' if lv in unlocked else 'verrouillé 🔒'}\" for lv in DEFAULT_LEVELS]
default_index = next((i for i,lv in enumerate(DEFAULT_LEVELS) if lv in unlocked), 0)
sel_label = st.selectbox("Choisir un niveau", level_labels, index=default_index, help="Vous pouvez prévisualiser les niveaux verrouillés.")
level = DEFAULT_LEVELS[level_labels.index(sel_label)]
is_locked = level not in unlocked
if is_locked:
    st.warning("Ce niveau est verrouillé. Vous pouvez prévisualiser les questions, mais les résultats ne seront pas enregistrés et la certification n'est pas disponible.")

name = st.text_input("Nom pour l'attestation (optionnel)", value="", placeholder="Nom et prénom")
st.markdown("<hr class='stDivider'/>", unsafe_allow_html=True)

# --------------------- تحميل الأسئلة وتوليد جلسة ---------------------
if "session_items" not in st.session_state or st.session_state.get("session_level") != level:
    items = load_csv_for_level(level)
    random.shuffle(items)
    st.session_state.session_items = items[:QUESTIONS_PER_SESSION] if len(items)>QUESTIONS_PER_SESSION else items
    st.session_state.session_level = level
    st.session_state.answers = {}  # index -> user answer

items = st.session_state.session_items

if not items:
    st.info("Aucun exercice pour ce niveau pour le moment. Ajoutez un ملف CSV dans ال