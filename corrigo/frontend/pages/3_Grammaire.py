import streamlit as st
st.set_page_config(page_title="Corrigo - Grammaire", page_icon="📖", layout="wide")

st.title("📖 Grammaire — Lectures")

with st.expander("Les temps du passé (passé composé vs imparfait)"):
    st.markdown("""
**Passé composé**: action terminée, ponctuelle.  
**Imparfait**: description, habitude, contexte.  
**Exemples:**  
- *Hier, j'ai mangé au restaurant.* (PC)  
- *Quand j'étais petit, je jouais au foot tous les jours.* (Imp)
""")

with st.expander("Accord du participe passé"):
    st.markdown("""
Avec **être**, le participe s'accorde avec le sujet: *Elles sont parties.*  
Avec **avoir**, s'accorde avec le **COD** si placé avant: *Les lettres que j'ai écrites.*
""")

with st.expander("Prépositions fréquentes"):
    st.markdown("""
**à** (direction, lieu), **de** (possession, origine), **en** (pays fém., moyen), **chez** (chez Paul).  
**Exemples:** *Je vais **à** Paris.* — *Je viens **de** Tunis.* — *Je voyage **en** train.*
""")

st.info("Lecture uniquement. Aucun téléchargement n’est proposé.")
