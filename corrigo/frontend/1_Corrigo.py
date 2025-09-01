# -- coding: utf-8 --
import os, io, csv, time, base64, re
from pathlib import Path
from typing import List, Dict
from datetime import datetime, timedelta

import requests
import pandas as pd
import streamlit as st
from streamlit.components.v1 import html as st_html
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
# ======================= Identité visuelle =======================
PRIMARY = "#FF6F3C"   # orange
ACCENT  = "#4BA3C3"   # bleu secondaire
DARK    = "#2E2E2E"
LIGHT   = "#F7F7F7"

# المسار المطلق للملف ثم assets/logo.png (لا يعتمد على مكان التشغيل)
BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logo.png"




# set_page_config doit venir avant tout rendu UI
st.set_page_config(
    page_title="Corrigo",
    page_icon=str(LOGO_PATH),
    layout="wide",
)

# ======================= Styles =======================
st.markdown(f"""
<style>
:root {{ --primary:{PRIMARY}; --accent:{ACCENT}; --dark:{DARK}; --light:{LIGHT}; }}
.block-container {{ padding-top: 1rem; }}
h1, h2, h3 {{ color: var(--dark); }}
.stButton>button {{ background: var(--primary); color: #fff; border-radius: 10px; padding:.45rem .9rem; }}
.stDownloadButton>button {{ background: var(--accent); color:#fff; border-radius:10px; }}
.badge {{ display:inline-block; padding:.15rem .6rem; border-radius:999px; font-size:.78rem;
         background:var(--light); color:var(--dark); border:1px solid #ebebeb; margin-right:.3rem; }}
.kpi {{ display:flex; gap:.6rem; flex-wrap:wrap; margin:.2rem 0 .6rem 0; }}
.kpi .card {{ background:#fff; border:1px solid #eee; border-radius:12px; padding:.7rem .9rem;
              min-width:170px; box-shadow:0 1px 6px rgba(0,0,0,.05); }}
.kpi .value {{ font-weight:700; font-size:1.12rem; color:var(--dark); }}
.kpi .label {{ color:#666; font-size:.86rem; }}
.diff-title {{ margin-top:.4rem; font-weight:600; }}
.highlight-del {{ background:#ffe5e0; text-decoration: line-through; }}
.highlight-add {{ background:#d6ffe1; }}
hr.soft {{ border: none; height: 1px; background: #efefef; margin: .8rem 0; }}
.small {{ font-size:.86rem; color:#666; }}
</style>
""", unsafe_allow_html=True)

# ======================= Backend =======================
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
CORRECT_ENDPOINT = f"{BACKEND_URL}/correct"
HEALTH_ENDPOINT  = f"{BACKEND_URL}/health"

def service_available() -> bool:
    try:
        r = requests.get(HEALTH_ENDPOINT, timeout=4)
        return r.status_code == 200
    except Exception:
        return False

available = service_available()

# ======================= Header =======================
logo = Image.open(LOGO_PATH)
c1, c2 = st.columns([0.14, 0.86])
with c1:
    st.image(logo, width=72)
with c2:
    st.markdown(f"<h1 style='margin:0;color:{DARK}'>Corrigo</h1>", unsafe_allow_html=True)
    st.caption("Correcteur de français — simple, précis et élégant.")

if available:
    st.success("✅ Service en ligne")
else:
    st.warning("⚠ Service momentanément indisponible. Réessayez plus tard.")

# ======================= Helpers =======================
HISTORY_CSV = "corrigo_history.csv"

def load_history() -> List[Dict]:
    if os.path.exists(HISTORY_CSV):
        try:
            return pd.read_csv(HISTORY_CSV).to_dict(orient="records")
        except Exception:
            return []
    return []

def save_history(rows: List[Dict]):
    try:
        pd.DataFrame(rows).to_csv(HISTORY_CSV, index=False)
    except Exception:
        pass

def counters(text: str):
    return len(text.split()), len(text)

def copy_button_js(text: str, label="Copier le texte corrigé"):
    b64 = base64.b64encode(text.encode("utf-8")).decode()
    st_html(f"""
    <button onclick="(async()=>{{try{{await navigator.clipboard.writeText(atob('{b64}'));}}catch(e){{}}}})()"
            style="background:{PRIMARY};color:#fff;border:none;border-radius:10px;padding:.45rem .9rem;cursor:pointer;">
      {label}
    </button>
    """, height=42)

def inline_highlight(src: str, tgt: str) -> str:
    import difflib
    s, t = src.split(), tgt.split()
    out=[]
    for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(a=s,b=t).get_opcodes():
        if tag=="equal":
            out += [" " + " ".join(s[i1:i2])]
        elif tag=="replace":
            if i1!=i2: out += [" " + " ".join(f"<span class='highlight-del'>{w}</span>" for w in s[i1:i2])]
            if j1!=j2: out += [" " + " ".join(f"<span class='highlight-add'>{w}</span>" for w in t[j1:j2])]
        elif tag=="delete":
            out += [" " + " ".join(f"<span class='highlight-del'>{w}</span>" for w in s[i1:i2])]
        elif tag=="insert":
            out += [" " + " ".join(f"<span class='highlight-add'>{w}</span>" for w in t[j1:j2])]
    return "<div style='line-height:1.9'>" + " ".join(out) + "</div>"

def post_with_retry(payload: dict, tries=3, backoff=1.25):
    for k in range(tries):
        try:
            r = requests.post(CORRECT_ENDPOINT, json=payload, timeout=30)
            if r.status_code == 429 and k < tries-1:
                time.sleep((k+1)*backoff); continue
            r.raise_for_status(); return r
        except Exception:
            if k == tries-1: raise
            time.sleep((k+1)*backoff)

def nice_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

# ======================= State =======================
if "history" not in st.session_state:
    st.session_state.history = load_history()

# ======================= Tabs =======================
tab1, tab2 = st.tabs(["✍ Correction", "📂 Historique"])

# ----------------------- Correction -----------------------
with tab1:
    colL, colR = st.columns([0.62, 0.38])

    with colL:
        st.subheader("Votre texte")
        texte = st.text_area(
            "Texte à corriger",
            height=180,
            label_visibility="collapsed",
            placeholder="Saisissez votre phrase ici…"
        )
        w, c = counters(texte)
        st.markdown(f"<span class='badge'>Mots: {w}</span> <span class='badge'>Caractères: {c}</span>",
                    unsafe_allow_html=True)

        colA, colB = st.columns([0.5, 0.5])
        show_diff   = colA.checkbox("Afficher les différences", value=True)
        show_inline = colB.checkbox("Mise en évidence (in-line)", value=True)

        if st.button("Corriger", disabled=not available):
            if not texte.strip():
                st.info("Écrivez quelque chose pour commencer ✍")
            else:
                try:
                    t0 = time.perf_counter()
                    with st.spinner("Analyse en cours…"):
                        resp = post_with_retry({"text": texte, "language": "fr"})
                    ms = int((time.perf_counter()-t0)*1000)

                    data = resp.json()
                    corrected = nice_text(data.get("corrected_text",""))
                    matches   = data.get("matches",[])
                    diff_html = data.get("diff_html","")

                    st.subheader("Texte corrigé")
                    st.text_area(" ", value=corrected, height=180, label_visibility="collapsed")
                    copy_button_js(corrected)

                    st.markdown(f"""
                    <div class='kpi'>
                      <div class='card'><div class='value'>{len(matches)}</div><div class='label'>Erreurs corrigées</div></div>
                      <div class='card'><div class='value'>{len(texte.split())}</div><div class='label'>Mots (original)</div></div>
                      <div class='card'><div class='value'>{ms} ms</div><div class='label'>Temps de réponse</div></div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Historique
                    row = {
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "input": texte,
                        "corrected": corrected,
                        "matches": len(matches),
                    }
                    st.session_state.history.append(row)
                    save_history(st.session_state.history)

                    if show_diff:
                        st.markdown("<div class='diff-title'>Différences (tableau)</div>", unsafe_allow_html=True)
                        st_html(diff_html, height=240, scrolling=True)
                    if show_inline:
                        st.markdown("<div class='diff-title'>Mise en évidence</div>", unsafe_allow_html=True)
                        st.markdown(inline_highlight(texte, corrected), unsafe_allow_html=True)

                    st.download_button(
                        "Télécharger le texte corrigé (.txt)",
                        corrected.encode("utf-8"),
                        file_name="corrige.txt",
                        mime="text/plain"
                    )

                except requests.exceptions.Timeout:
                    st.warning("Le service met du temps à répondre. Réessayez dans un instant.")
                except requests.exceptions.ConnectionError:
                    st.warning("Impossible de se connecter au service. Vérifiez votre connexion.")
                except Exception:
                    st.warning("Le service n’a pas pu corriger votre texte pour le moment. Réessayez plus tard.")

    with colR:
        st.subheader("Correction en lot")
        st.caption("Ajoutez une phrase par ligne pour corriger rapidement plusieurs phrases.")
        multi = st.text_area("Une par ligne", height=180,
                             placeholder="Phrase 1…\nPhrase 2…\nPhrase 3…")
        if st.button("Corriger en lot", disabled=not available):
            lignes = [l.strip() for l in multi.splitlines() if l.strip()]
            if not lignes:
                st.info("Ajoutez au moins une ligne à corriger.")
            else:
                results = []
                with st.spinner(f"Analyse de {len(lignes)} phrase(s)…"):
                    for ln in lignes:
                        try:
                            r = post_with_retry({"text": ln, "language": "fr"})
                            if r.status_code == 200:
                                j = r.json()
                                corr = nice_text(j.get("corrected_text", ""))
                                nb   = len(j.get("matches", []))
                                results.append({"Entrée": ln, "Corrigé": corr, "Corrections": nb})
                                st.session_state.history.append({
                                    "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "input": ln, "corrected": corr, "matches": nb
                                })
                            else:
                                results.append({"Entrée": ln, "Corrigé": f"Erreur {r.status_code}", "Corrections": "—"})
                        except Exception:
                            results.append({"Entrée": ln, "Corrigé": "Indisponible", "Corrections": "—"})

                save_history(st.session_state.history)
                st.markdown("*Terminé.* Résultats :")
                for row in results[:120]:
                    st.markdown(f"- *Entrée: {row['Entrée']}  \n  **Corrigé: {row['Corrigé']}  \n  **Corrections*: {row['Corrections']}")
                out = io.StringIO()
                writer = csv.DictWriter(out, fieldnames=["Entrée", "Corrigé", "Corrections"])
                writer.writeheader()
                for r in results:
                    writer.writerow(r)
                st.download_button(
                    "Télécharger les résultats (CSV)",
                    out.getvalue().encode("utf-8"),
                    file_name="resultats_lot.csv",
                    mime="text/csv"
                )

# ----------------------- Historique -----------------------
with tab2:
    st.subheader("Historique")
    if not st.session_state.history:
        st.info("Aucune correction encore.")
    else:
        df = pd.DataFrame(st.session_state.history)

        filtre = st.selectbox("Filtrer par", ["Tout", "Aujourd’hui", "Cette semaine", "Ce mois-ci"])
        df["date"] = pd.to_datetime(df["date"])
        now = datetime.now()
        if filtre == "Aujourd’hui":
            df = df[df["date"].dt.date == now.date()]
        elif filtre == "Cette semaine":
            start = now - timedelta(days=now.weekday())
            df = df[df["date"] >= start]
        elif filtre == "Ce mois-ci":
            df = df[df["date"].dt.month == now.month]

        keyword = st.text_input("🔍 Rechercher")
        if keyword:
            df = df[
                df["input"].str.contains(keyword, case=False, na=False) |
                df["corrected"].str.contains(keyword, case=False, na=False)
            ]

        st.dataframe(df[["date","input","corrected","matches"]], use_container_width=True, height=420)

        st.markdown("<hr class='soft'/>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            st.download_button(
                "Télécharger l’archive (CSV)",
                df.to_csv(index=False).encode("utf-8"),
                file_name="archive_corrigo.csv",
                mime="text/csv"
            )
        with c2:
            if st.button("🧹 Vider l’historique (session)"):
                st.session_state.history = []
                try: st.rerun()
                except Exception: pass
        with c3:
            if st.button("🧽 Nettoyer le CSV (garder 100 dernières)"):
                st.session_state.history = st.session_state.history[-100:]
                save_history(st.session_state.history)
                st.success("Nettoyé.")