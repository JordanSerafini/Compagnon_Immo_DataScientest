import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import joblib
import os
import warnings
warnings.filterwarnings("ignore")


# CONFIGURATION
st.set_page_config(
  page_title="Compagnon Immo - Prediction Prix/m2",
  page_icon="🏠",
  layout="wide",
  initial_sidebar_state="expanded"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data", "annonces_france")
MODELS_DIR = os.path.join(PROJECT_DIR, "models")
CLEAN_DIR = os.path.join(PROJECT_DIR, "annexes_jordan", "Economie_Demographie", "data", "clean")

SAMPLE_SIZE = 100_000
RANDOM_STATE = 42



# CHARGEMENT DES DONNEES (CACHE)
@st.cache_data(show_spinner="Chargement des donnees...")
def load_data(sample_size=SAMPLE_SIZE):
  path = os.path.join(DATA_DIR, "df_france_ventes_cleaned.csv")
  df = pd.read_csv(path, sep=";", low_memory=False)
  total_rows = len(df)
  df_sample = df.sample(n=min(sample_size, len(df)), random_state=RANDOM_STATE)
  return df_sample, total_rows


@st.cache_resource(show_spinner="Chargement du modele...")
def load_model():
  # Priorite : enrichi > optimise > baseline
  for name in ["best_model_enriched.pkl", "best_model_optimized.pkl", "rf_france.pkl"]:
    path = os.path.join(MODELS_DIR, name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
      return joblib.load(path), name
  return None, None


@st.cache_data(show_spinner=False)
def load_external_data():
  data = {}
  try:
    data["revenus_communes"] = pd.read_csv(os.path.join(CLEAN_DIR, "revenus_communes_2021_clean.csv"))
  except Exception:
    pass
  try:
    data["pauvrete_communes"] = pd.read_csv(os.path.join(CLEAN_DIR, "pauvrete_communes_2021_clean.csv"))
  except Exception:
    pass
  try:
    data["chomage_dept"] = pd.read_csv(os.path.join(CLEAN_DIR, "chomage_departements_clean.csv"))
  except Exception:
    pass
  try:
    data["revenus_dept"] = pd.read_csv(os.path.join(CLEAN_DIR, "revenus_departements_clean.csv"))
  except Exception:
    pass
  return data



# THEME
if "theme" not in st.session_state:
  st.session_state.theme = "light"

def toggle_theme():
  st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"

dark = st.session_state.theme == "dark"

# Couleurs dynamiques
COLORS = {
  "bg": "#0e1117" if dark else "#ffffff",
  "bg_secondary": "#1a1d23" if dark else "#f8f9fa",
  "text": "#e6e6e6" if dark else "#1B3A5C",
  "text_secondary": "#a0aec0" if dark else "#5A7D9A",
  "accent": "#6c8cff" if dark else "#4361ee",
  "accent2": "#9b6dff" if dark else "#7209b7",
  "card_bg": "linear-gradient(135deg, #3a4a8a 0%, #5a3d7a 100%)" if dark else "linear-gradient(135deg, #4361ee 0%, #7209b7 100%)",
  "highlight_bg": "#1e2130" if dark else "#f0f4ff",
  "highlight_border": "#6c8cff" if dark else "#4361ee",
  "border": "#2d3748" if dark else "#e2e8f0",
  "plotly_template": "plotly_dark" if dark else "plotly_white",
  "bar1": "#6c8cff" if dark else "#4361ee",
  "bar2": "#9b6dff" if dark else "#7209b7",
}

# STYLE CSS
_bg = COLORS["bg"]
_bg2 = COLORS["bg_secondary"]
_txt = "#e6e6e6" if dark else "#262730"
_txt2 = COLORS["text_secondary"]
_accent = COLORS["accent"]
_card = COLORS["card_bg"]
_hlbg = COLORS["highlight_bg"]
_hlbr = COLORS["highlight_border"]
_shadow = "0.3" if dark else "0.08"

st.markdown(f"""
<style>
  /* === FORCE THEME (override Streamlit dark auto-detect) === */
  .stApp, .main, [data-testid="stAppViewContainer"],
  [data-testid="stAppViewBlockContainer"],
  .block-container, [data-testid="stMain"] {{
    background-color: {_bg} !important;
    color: {_txt} !important;
  }}
  section[data-testid="stSidebar"],
  section[data-testid="stSidebar"] > div {{
    background-color: {_bg2} !important;
  }}
  section[data-testid="stSidebar"] * {{
    color: {_txt} !important;
  }}
  header[data-testid="stHeader"] {{
    background-color: {_bg} !important;
  }}
  /* Markdown text */
  .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span,
  [data-testid="stText"], .element-container {{
    color: {_txt} !important;
  }}
  /* Headings */
  h1, h2, h3, h4, h5, h6 {{
    color: {COLORS["text"]} !important;
    font-weight: 700;
    letter-spacing: -0.3px;
  }}

  /* === TITRES CUSTOM === */
  .main-title {{
    text-align: center;
    color: {COLORS["text"]} !important;
    font-size: 2.5em;
    font-weight: bold;
    margin-bottom: 0.2em;
  }}
  .subtitle {{
    text-align: center;
    color: {_txt2} !important;
    font-size: 1.2em;
    margin-bottom: 2em;
  }}

  /* === METRIC CARDS === */
  .metric-card {{
    background: {_card};
    padding: 1.2em;
    border-radius: 12px;
    color: white !important;
    text-align: center;
    margin: 0.5em 0;
    box-shadow: 0 4px 15px rgba(0,0,0,{_shadow});
  }}
  .metric-card h3 {{ margin: 0; font-size: 1.8em; color: white !important; }}
  .metric-card p {{ margin: 0.3em 0 0 0; opacity: 0.9; color: white !important; }}

  /* === SPACING MODERNE === */
  .block-container {{
    padding-top: 2rem !important;
    padding-bottom: 2rem !important;
  }}

  /* === SECTIONS === */
  .section-header {{
    border-left: 4px solid {_accent};
    padding-left: 15px;
    margin: 1.5em 0 1em 0;
  }}
  .highlight-box {{
    background: {_hlbg};
    border: 1px solid {_hlbr};
    border-radius: 8px;
    padding: 1em;
    margin: 1em 0;
  }}

  /* === TABS === */
  .stTabs [data-baseweb="tab-list"] {{ gap: 8px; }}
  .stTabs [data-baseweb="tab"] {{
    padding: 8px 20px;
    border-radius: 8px 8px 0 0;
  }}

  /* === WIDGETS === */
  .stSelectbox, .stSlider, .stNumberInput {{
    background-color: {_bg2} !important;
    border-radius: 8px;
  }}

  /* === EXPANDERS === */
  details {{
    background-color: {_bg2} !important;
    border-radius: 8px;
  }}
</style>
""", unsafe_allow_html=True)



# NAVIGATION SIDEBAR
PAGES = [
  "Accueil",
  "Contexte & Enjeux",
  "Donnees & Exploration",
  "Preprocessing",
  "Modelisation",
  "Meilleur Modele",
  "Enrichissement Externe",
  "Conclusion & Perspectives",
  "Demo - Estimation de Prix",
]

with st.sidebar:
  st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/1/18/Flag_of_France.svg/250px-Flag_of_France.svg.png", width=60)
  st.markdown("## Navigation")
  page = st.radio("Navigation", PAGES, label_visibility="collapsed")
  st.markdown("---")
  theme_label = "🌙 Mode sombre" if st.session_state.theme == "light" else "☀️ Mode clair"
  st.button(theme_label, on_click=toggle_theme, use_container_width=True)
  st.markdown("---")
  st.markdown("**Equipe Compagnon Immo**")
  st.markdown("*Formation ML Engineer*")
  st.markdown("*DataScientest - 2025/2026*")



# PAGE: ACCUEIL
if page == PAGES[0]:
  st.markdown('<div class="main-title">Compagnon Immo</div>', unsafe_allow_html=True)
  st.markdown('<div class="subtitle">Prediction du Prix au m² Immobilier en France par Machine Learning</div>', unsafe_allow_html=True)

  st.markdown("---")

  col1, col2, col3, col4 = st.columns(4)
  with col1:
    st.markdown("""<div class="metric-card"><h3>5.9M</h3><p>Annonces immobilieres</p></div>""", unsafe_allow_html=True)
  with col2:
    st.markdown("""<div class="metric-card"><h3>101</h3><p>Departements couverts</p></div>""", unsafe_allow_html=True)
  with col3:
    st.markdown("""<div class="metric-card"><h3>0.958</h3><p>R² meilleur modele</p></div>""", unsafe_allow_html=True)
  with col4:
    st.markdown("""<div class="metric-card"><h3>402</h3><p>RMSE (€/m²)</p></div>""", unsafe_allow_html=True)
  st.markdown("---")

  col_a, col_b = st.columns(2)
  with col_a:
    st.markdown("### Objectif du projet")
    st.markdown("""
    Construire un modele de Machine Learning capable de **predire le prix au metre carre**
    d'un bien immobilier en France, a partir de ses caracteristiques descriptives et de sa localisation.

    **Variable cible** : `prix_m2_vente` (€/m²)
    """)

  with col_b:
    st.markdown("### Pipeline du projet")
    st.markdown("""
    1. **Collecte** : 5.9M annonces depuis 101 departements
    2. **Exploration** : Analyse statistique et geographique
    3. **Preprocessing** : Nettoyage, imputation, traitement des outliers
    4. **Modelisation** : 6 modeles testes + optimisation GridSearchCV
    5. **Interpretation** : Analyse SHAP des predictions
    6. **Enrichissement** : Donnees socio-economiques INSEE (revenus, pauvrete)
    """)

  st.markdown("---")
  st.markdown("### Equipe")
  st.info("Projet realise dans le cadre de la formation **ML Engineer** chez DataScientest. "
      "Periode couverte par les donnees : **fevrier 2019 - janvier 2026**.")



# PAGE: CONTEXTE & ENJEUX
elif page == PAGES[1]:
  st.markdown("# Contexte & Enjeux")
  st.markdown("---")

  st.markdown("### Le marche immobilier francais")
  st.markdown("""
  Le marche immobilier francais genere des centaines de milliards d'euros de transactions par an.
  L'estimation d'un bien repose encore largement sur l'expertise humaine, avec plusieurs limites :
  - **Subjectif** : le resultat depend de l'evaluateur
  - **Peu scalable** : difficilement reproductible a grande echelle
  - **Localise** : limite a la connaissance du marche local
  """)

  col1, col2 = st.columns(2)

  with col1:
    st.markdown("### Problematique")
    st.markdown("""
    > *Comment construire un outil d'aide a l'estimation immobiliere fiable,
    > base sur les donnees et le Machine Learning, capable de couvrir l'ensemble
    > du territoire francais ?*

    **Notre approche** : exploiter un jeu de donnees massif (5.9M annonces)
    couvrant 101 departements pour entrainer des modeles predictifs.
    """)

  with col2:
    st.markdown("### Applications metier")
    st.markdown("""
    - **Particuliers** : aide a la decision achat/vente
    - **Agences immobilieres** : outil de pricing automatise
    - **Banques** : evaluation pour octroi de credits
    - **Investisseurs** : analyse de marche
    - **Collectivites** : fiscalite locale et urbanisme
    - **Compliance** : detection d'anomalies (lutte anti-blanchiment)
    """)

  st.markdown("---")
  st.markdown("### Defis scientifiques")

  c1, c2, c3 = st.columns(3)
  with c1:
    st.warning("**Heterogeneite geographique**\n\nParis a 11 195 €/m² vs Creuse a 900 €/m² -facteur x12")
  with c2:
    st.warning("**Multifactoriel**\n\nSurface, localisation, DPE, economie locale, saisonnalite...")
  with c3:
    st.warning("**Volumetrie**\n\n5.9M lignes, 60 colonnes, 1.3 Go -contraintes de calcul")



# PAGE: DONNEES & EXPLORATION
elif page == PAGES[2]:
  st.markdown("# Donnees & Exploration")
  st.markdown("---")

  df, total_rows = load_data()

  # --- Description du dataset ---
  st.markdown("### Presentation du jeu de donnees")

  col1, col2, col3, col4 = st.columns(4)
  col1.metric("Lignes totales", f"{total_rows:,}")
  col2.metric("Colonnes initiales", "60")
  col3.metric("Taille brute", "1.3 Go")
  col4.metric("Periode", "2019-2026")

  st.markdown("""
  **Source** : Annonces immobilieres francaises (repository GitHub `klopstock-dviz/immo_vis`).
  Donnees telechargees departement par departement, couvrant l'ensemble du territoire.
  """)

  with st.expander("Apercu des donnees (echantillon 100k lignes)"):
    st.dataframe(df.head(20), use_container_width=True)

  st.markdown("---")

  # --- Onglets de visualisation ---
  tab1, tab2, tab3, tab4 = st.tabs([
    "Distributions",
    "Geographie",
    "Evolution temporelle",
    "Correlations"
  ])

  # -- Tab 1: Distributions --
  with tab1:
    st.markdown("### Distribution des variables cles")

    col_a, col_b = st.columns(2)

    with col_a:
      prix_max = df["prix_m2_vente"].max()
      df_prix_display = df[df["prix_m2_vente"] < prix_max]
      fig = px.histogram(
        df_prix_display, x="prix_m2_vente", nbins=100,
        title="Distribution du prix au m² (variable cible)",
        labels={"prix_m2_vente": "Prix au m² (€)"},
        color_discrete_sequence=[COLORS["bar1"]]
      )
      fig.add_vline(x=df["prix_m2_vente"].median(), line_dash="dash", line_color="red",
             annotation_text=f"Mediane: {df['prix_m2_vente'].median():,.0f} €/m²")
      fig.update_layout(height=400)
      st.plotly_chart(fig, width="stretch")

    with col_b:
      surface_max = df["surface"].max()
      df_surface_display = df[df["surface"] < surface_max]
      fig = px.histogram(
        df_surface_display, x="surface", nbins=100,
        title="Distribution de la surface",
        labels={"surface": "Surface (m²)"},
        color_discrete_sequence=[COLORS["bar2"]]
      )
      fig.add_vline(x=df["surface"].median(), line_dash="dash", line_color="red",
             annotation_text=f"Mediane: {df['surface'].median():,.0f} m²")
      fig.update_layout(height=400)
      st.plotly_chart(fig, width="stretch")

    col_c, col_d = st.columns(2)

    with col_c:
      if "typedebien" in df.columns:
        type_counts = df["typedebien"].value_counts().head(6)
        type_labels = {"m": "Maison", "a": "Appartement", "an": "Appart. neuf", "mn": "Maison neuve", "l": "Loft", "t": "Terrain"}
        type_counts.index = [type_labels.get(x, x) for x in type_counts.index]
        fig = px.pie(values=type_counts.values, names=type_counts.index,
              title="Repartition par type de bien",
              color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_layout(height=400)
        st.plotly_chart(fig, width="stretch")

    with col_d:
      if "dpeL" in df.columns:
        dpe_order = ["A", "B", "C", "D", "E", "F", "G"]
        dpe_counts = df[df["dpeL"].isin(dpe_order)]["dpeL"].value_counts().reindex(dpe_order).dropna()
        dpe_colors = {"A": "#319834", "B": "#33cc66", "C": "#cbfc43", "D": "#fbec02",
               "E": "#fccc05", "F": "#f58221", "G": "#ef1c25"}
        fig = go.Figure(data=[go.Bar(
          x=dpe_counts.index, y=dpe_counts.values,
          marker_color=[dpe_colors.get(d, "#999") for d in dpe_counts.index]
        )])
        fig.update_layout(title="Repartition par classe DPE", xaxis_title="Classe DPE",
                 yaxis_title="Nombre d'annonces", height=400)
        st.plotly_chart(fig, width="stretch")

    # Prix par type de bien
    if "typedebien" in df.columns:
      df_type = df[df["typedebien"].isin(["m", "a", "an", "mn"])].copy()
      df_type["Type"] = df_type["typedebien"].map({"m": "Maison", "a": "Appartement", "an": "Appart. neuf", "mn": "Maison neuve"})
      fig = px.box(df_type, x="Type", y="prix_m2_vente",
            title="Prix au m² par type de bien",
            labels={"prix_m2_vente": "Prix au m² (€)"},
            color="Type", color_discrete_sequence=px.colors.qualitative.Set2)
      fig.update_layout(height=450, showlegend=False)
      st.plotly_chart(fig, width="stretch")

  # -- Tab 2: Geographie --
  with tab2:
    st.markdown("### Analyse geographique des prix")

    if "mapCoordonneesLatitude" in df.columns and "mapCoordonneesLongitude" in df.columns:
      # Carte scatter
      map_sample = df.dropna(subset=["mapCoordonneesLatitude", "mapCoordonneesLongitude", "prix_m2_vente"])
      map_sample = map_sample[
        (map_sample["mapCoordonneesLatitude"].between(41, 52)) &
        (map_sample["mapCoordonneesLongitude"].between(-6, 10))
      ].sample(n=min(20000, len(map_sample)), random_state=42)

      fig = px.scatter_mapbox(
        map_sample,
        lat="mapCoordonneesLatitude",
        lon="mapCoordonneesLongitude",
        color="prix_m2_vente",
        color_continuous_scale="RdYlGn_r",
        range_color=[1000, 8000],
        size_max=8,
        zoom=5,
        center={"lat": 46.5, "lon": 2.5},
        mapbox_style="carto-positron",
        title="Carte des prix au m² en France",
        labels={"prix_m2_vente": "Prix/m² (€)"},
        opacity=0.5,
        height=900,
      )
      st.plotly_chart(fig, width="stretch")

    # Top / Bottom departements
    if "DEP" in df.columns:
      dept_names = {
        "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence",
        "05": "Hautes-Alpes", "06": "Alpes-Maritimes", "07": "Ardeche", "08": "Ardennes",
        "09": "Ariege", "10": "Aube", "11": "Aude", "12": "Aveyron",
        "13": "Bouches-du-Rhone", "14": "Calvados", "15": "Cantal", "16": "Charente",
        "17": "Charente-Maritime", "18": "Cher", "19": "Correze", "2A": "Corse-du-Sud",
        "2B": "Haute-Corse", "21": "Cote-d'Or", "22": "Cotes-d'Armor", "23": "Creuse",
        "24": "Dordogne", "25": "Doubs", "26": "Drome", "27": "Eure",
        "28": "Eure-et-Loir", "29": "Finistere", "30": "Gard", "31": "Haute-Garonne",
        "32": "Gers", "33": "Gironde", "34": "Herault", "35": "Ille-et-Vilaine",
        "36": "Indre", "37": "Indre-et-Loire", "38": "Isere", "39": "Jura",
        "40": "Landes", "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire",
        "44": "Loire-Atlantique", "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne",
        "48": "Lozere", "49": "Maine-et-Loire", "50": "Manche", "51": "Marne",
        "52": "Haute-Marne", "53": "Mayenne", "54": "Meurthe-et-Moselle", "55": "Meuse",
        "56": "Morbihan", "57": "Moselle", "58": "Nievre", "59": "Nord",
        "60": "Oise", "61": "Orne", "62": "Pas-de-Calais", "63": "Puy-de-Dome",
        "64": "Pyrenees-Atlantiques", "65": "Hautes-Pyrenees", "66": "Pyrenees-Orientales",
        "67": "Bas-Rhin", "68": "Haut-Rhin", "69": "Rhone", "70": "Haute-Saone",
        "71": "Saone-et-Loire", "72": "Sarthe", "73": "Savoie", "74": "Haute-Savoie",
        "75": "Paris", "76": "Seine-Maritime", "77": "Seine-et-Marne", "78": "Yvelines",
        "79": "Deux-Sevres", "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne",
        "83": "Var", "84": "Vaucluse", "85": "Vendee", "86": "Vienne",
        "87": "Haute-Vienne", "88": "Vosges", "89": "Yonne", "90": "Territoire de Belfort",
        "91": "Essonne", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis",
        "94": "Val-de-Marne", "95": "Val-d'Oise",
        "971": "Guadeloupe", "972": "Martinique", "973": "Guyane",
        "974": "La Reunion", "976": "Mayotte",
      }

      dept_median = df.groupby("DEP")["prix_m2_vente"].median().sort_values(ascending=False)

      col_top, col_bot = st.columns(2)
      with col_top:
        st.markdown("#### Top 10 departements (les plus chers)")
        top10 = dept_median.head(10).reset_index()
        top10.columns = ["Code", "Prix median (€/m²)"]
        top10["_code_str"] = top10["Code"].astype(str).str.strip()
        top10["Departement"] = top10["_code_str"].map(dept_names).fillna(
          top10["_code_str"].str.zfill(2).map(dept_names)
        ).fillna(top10["_code_str"])
        top10["Departement"] = top10["_code_str"] + " - " + top10["Departement"]
        top10["Prix median (€/m²)"] = top10["Prix median (€/m²)"].apply(lambda x: f"{x:,.0f}")
        st.dataframe(top10[["Departement", "Prix median (€/m²)"]], use_container_width=True, hide_index=True)

      with col_bot:
        st.markdown("#### Top 10 departements (les moins chers)")
        bot10 = dept_median.tail(10).sort_values().reset_index()
        bot10.columns = ["Code", "Prix median (€/m²)"]
        bot10["_code_str"] = bot10["Code"].astype(str).str.strip()
        bot10["Departement"] = bot10["_code_str"].map(dept_names).fillna(
          bot10["_code_str"].str.zfill(2).map(dept_names)
        ).fillna(bot10["_code_str"])
        bot10["Departement"] = bot10["_code_str"] + " - " + bot10["Departement"]
        bot10["Prix median (€/m²)"] = bot10["Prix median (€/m²)"].apply(lambda x: f"{x:,.0f}")
        st.dataframe(bot10[["Departement", "Prix median (€/m²)"]], use_container_width=True, hide_index=True)

      st.info(f"**Ecart max** : facteur x{dept_median.max()/dept_median.min():.0f} entre le departement "
          f"le plus cher ({dept_median.idxmax()}) et le moins cher ({dept_median.idxmin()})")

  # -- Tab 3: Evolution temporelle --
  with tab3:
    st.markdown("### Evolution des prix dans le temps")

    if "date" in df.columns:
      df_time = df.copy()
      df_time["date"] = pd.to_datetime(df_time["date"], errors="coerce")
      df_time = df_time.dropna(subset=["date"])
      df_time["mois"] = df_time["date"].dt.to_period("M").dt.to_timestamp()

      monthly = df_time.groupby("mois").agg(
        prix_median=("prix_m2_vente", "median"),
        nb_annonces=("prix_m2_vente", "count")
      ).reset_index().sort_values("mois")

      fig = make_subplots(specs=[[{"secondary_y": True}]])

      fig.add_trace(
        go.Scatter(x=monthly["mois"], y=monthly["prix_median"],
              mode="lines+markers", name="Prix median (€/m²)",
              line=dict(color=COLORS["bar1"], width=2)),
        secondary_y=False
      )
      fig.add_trace(
        go.Bar(x=monthly["mois"], y=monthly["nb_annonces"],
            name="Nb annonces", opacity=0.3, marker_color=COLORS["bar2"]),
        secondary_y=True
      )

      # Confinements
      confinements = [
        ("2020-03-01", "2020-05-01", "1er confinement"),
        ("2020-10-01", "2020-12-01", "2eme confinement"),
        ("2021-04-01", "2021-05-01", "3eme confinement"),
      ]
      for start, end, label in confinements:
        fig.add_vrect(x0=start, x1=end, fillcolor="red", opacity=0.1,
               annotation_text=label, annotation_position="top left",
               annotation_font_size=9)

      fig.update_layout(
        title="Evolution du prix median au m² et volume d'annonces",
        height=500,
        xaxis_title="",
        xaxis=dict(
          tickformat="%b %Y",
          dtick="M6",
          tickangle=-45,
        ),
      )
      fig.update_yaxes(title_text="Prix median (€/m²)", secondary_y=False)
      fig.update_yaxes(title_text="Nombre d'annonces", secondary_y=True)
      st.plotly_chart(fig, width="stretch")

      st.markdown("""
      **Observations** :
      - **Chute apparente en debut de serie** : artefact lie au faible volume d'annonces sur les premiers mois. La mediane n'est fiable qu'a partir du moment ou le volume est representatif du territoire national (effet de composition geographique).
      - Tendance globalement **haussiere** sur 2019-2026
      - La crise COVID n'a **pas fait baisser les prix** -au contraire, reprise avec vigueur
      - Facteurs : taux bas, epargne forcee, desir de changement de cadre de vie
      - Signes de ralentissement recents (remontee des taux, inflation)
      """)
    else:
      st.warning("La colonne 'date' n'est pas disponible dans l'echantillon nettoye. "
            "L'analyse temporelle est basee sur les donnees brutes (voir notebooks).")
      st.markdown("""
      **Resultats de l'analyse temporelle (notebooks)** :
      - Tendance haussiere continue de 2019 a 2026
      - Resilience pendant les confinements COVID
      - Les 3 confinements ont ete materialises sur le graphique original
      - Pas de rupture nette liee aux evenements geopolitiques
      """)

  # -- Tab 4: Correlations --
  with tab4:
    st.markdown("### Analyse des correlations")

    num_cols = ["surface", "nb_pieces", "prix_m2_vente", "dpeC",
          "mapCoordonneesLatitude", "mapCoordonneesLongitude",
          "loyer_m2_median_n7", "taux_rendement_n7"]
    num_cols = [c for c in num_cols if c in df.columns]

    if len(num_cols) > 2:
      corr_matrix = df[num_cols].corr(method="spearman")
      fig = px.imshow(
        corr_matrix, text_auto=".2f",
        color_continuous_scale="RdBu_r",
        title="Matrice de correlation (Spearman)",
        aspect="auto"
      )
      fig.update_layout(height=550)
      st.plotly_chart(fig, width="stretch")

    st.markdown("""
    **Correlations cles avec le prix au m²** :
    - `loyer_m2_median` : correlation positive (loyers chers = prix chers)
    - `latitude` : correlation positive moderee (effet Paris / Ile-de-France)
    - `surface` : correlation negative faible (petites surfaces = prix/m² plus eleve)
    - `taux_rendement` : correlation negative (faible rendement = zone chere)
    """)

    # Scatter : loyer vs prix
    if "loyer_m2_median_n7" in df.columns:
      scatter_sample = df.dropna(subset=["loyer_m2_median_n7", "prix_m2_vente"]).sample(
        n=min(5000, len(df)), random_state=42
      )
      fig = px.scatter(
        scatter_sample, x="loyer_m2_median_n7", y="prix_m2_vente",
        opacity=0.3,
        title="Loyer median local vs Prix au m²",
        labels={"loyer_m2_median_n7": "Loyer median (€/m²)", "prix_m2_vente": "Prix de vente (€/m²)"},
        color_discrete_sequence=[COLORS["bar1"]]
      )
      fig.update_layout(height=450)
      st.plotly_chart(fig, width="stretch")



# PAGE: PREPROCESSING


elif page == PAGES[3]:
  st.markdown("# Preprocessing & Feature Engineering")
  st.markdown("---")

  st.markdown("### Pipeline de preprocessing")

  # Etapes du preprocessing
  steps = {
    "1. Suppression colonnes (>40% NA)": "19 colonnes supprimees (parking 99.8%, annee_construction 58.8%, cave 58.8%...)",
    "2. Suppression colonnes non pertinentes": "idannonce, DEP_SOURCE, prix_bien, mensualiteFinance (data leakage)",
    "3. Verification des doublons": "0 doublon detecte sur 5.9M lignes",
    "4. Imputation des NA restants": "Numeriques → mediane | Categorielles → mode ou valeur par defaut",
    "5. Traitement des outliers (IQR)": "Winsorisation (Q1-1.5*IQR, Q3+1.5*IQR) sur 17 variables",
    "6. Encodage": "StandardScaler (num) + OneHotEncoder (cat)",
  }

  for step, desc in steps.items():
    with st.expander(step):
      st.markdown(desc)

  st.markdown("---")

  # Data Leakage
  st.markdown("### Detection du Data Leakage")
  st.info("""
  **Data leakage detecte** : `prix_m2_vente = prix_bien / surface`

  La variable `prix_bien` etait dans les features, permettant au modele de "tricher"
  (R² > 0.98, trop beau pour etre vrai). L'analyse VIF (VIF = 346 pour `prix_bien`) a mis la puce a l'oreille.

  **Correction** : suppression de `prix_bien`, `mensualiteFinance` et `DEP_SOURCE` des features.
  R² corrige : ~0.94 (plus honnete).
  """)

  st.markdown("---")

  # Colonnes supprimees
  st.markdown("### Colonnes supprimees (>40% NA)")
  na_data = {
    "Colonne": ["parking", "videophone", "prix_terrain", "prix_maison", "surface_balcon",
           "nb_terraces", "charges_copro", "nb_logements_copro", "porte_digicode",
           "ascenseur", "chauffage_systeme", "places_parking", "annee_construction",
           "cave", "chauffage_mode", "chauffage_energie", "surface_terrain",
           "nb_toilettes", "nb_etages"],
    "% NA": [99.75, 99.06, 98.90, 98.90, 97.62, 80.32, 72.77, 72.26, 71.67,
         70.97, 70.13, 62.76, 58.82, 58.78, 50.61, 50.27, 49.66, 48.84, 48.16]
  }
  df_na = pd.DataFrame(na_data)

  fig = px.bar(df_na, x="% NA", y="Colonne", orientation="h",
         title="Taux de valeurs manquantes des colonnes supprimees",
         color="% NA", color_continuous_scale="Reds")
  fig.update_layout(height=550, yaxis={"categoryorder": "total ascending"})
  st.plotly_chart(fig, width="stretch")

  st.markdown("---")

  # Traitement des outliers
  st.markdown("### Traitement des outliers (methode IQR)")
  outlier_data = {
    "Variable": ["duree_int", "balcon", "nb_log_n7", "etage", "nb_log_n6",
           "prix_bien", "prix_m2_vente", "surface", "loyer_m2_median_n7",
           "loyer_m2_median_n6", "taux_rendement_n7", "nb_pieces"],
    "Outliers traites": [931987, 755473, 704884, 652208, 422794,
               398051, 351970, 273430, 239382, 233242, 223558, 209288]
  }
  df_outliers = pd.DataFrame(outlier_data).sort_values("Outliers traites", ascending=True)

  fig = px.bar(df_outliers, x="Outliers traites", y="Variable", orientation="h",
         title="Nombre d'outliers traites par variable (winsorisation IQR)",
         color_discrete_sequence=[COLORS["bar2"]])
  fig.update_layout(height=450)
  st.plotly_chart(fig, width="stretch")

  st.info("**Winsorisation** plutot que suppression : on conserve un maximum d'observations "
      "en cappant les valeurs hors bornes (Q1-1.5*IQR, Q3+1.5*IQR).")

  st.markdown("---")

  # VIF - Data Leakage
  st.markdown("### Analyse VIF (detection du data leakage)")

  vif_data = {
    "Variable": ["prix_bien", "mensualiteFinance", "taux_rendement_n7",
           "taux_rendement_n6", "loyer_m2_median_n7", "nb_pieces"],
    "VIF": [346.0, 345.9, 147.8, 147.8, 2.7, 1.5],
    "Action": ["SUPPRIME (leakage)", "SUPPRIME (leakage)", "Conserve (info locale)",
          "Conserve (info locale)", "Conserve (predicteur cle)", "Conserve"]
  }
  df_vif = pd.DataFrame(vif_data)

  fig = px.bar(df_vif, x="VIF", y="Variable", orientation="h",
         color="Action",
         title="Variance Inflation Factor (VIF) - Detection du data leakage",
         color_discrete_map={
           "SUPPRIME (leakage)": "#ef4444",
           "Conserve (info locale)": "#f59e0b",
           "Conserve (predicteur cle)": "#22c55e",
           "Conserve": "#22c55e"
         })
  fig.add_vline(x=10, line_dash="dash", line_color="red",
         annotation_text="Seuil VIF=10")
  fig.update_layout(height=350, yaxis={"categoryorder": "total ascending"})
  st.plotly_chart(fig, width="stretch")

  st.info("**prix_bien** (VIF=346) et **mensualiteFinance** (VIF=346) retires : "
      "`prix_m2_vente = prix_bien / surface` → le modele pouvait 'tricher'. "
      "R² est passe de 0.98 (faux) a 0.83 (reel) apres correction.")

  st.markdown("---")

  # Tests statistiques
  st.markdown("### Tests statistiques (Rendu 1)")

  tests = {
    "Test": ["Kruskal-Wallis", "Spearman", "Mann-Whitney", "Chi²", "Spearman"],
    "Hypothese testee": [
      "Prix differe selon type de bien",
      "Correlation prix / loyer local",
      "Neuf plus cher qu'ancien",
      "Lien DPE / tranche de prix",
      "Correlation surface / prix au m²"
    ],
    "Resultat": ["Significatif (p<0.001)", "Correlation positive (p<0.001)",
           "Significatif (p<0.001)", "Significatif (p<0.001)",
           "Correlation negative (p<0.001)"],
    "Interpretation": [
      "Les maisons et appartements n'ont pas les memes prix",
      "Loyers chers = prix de vente chers",
      "Les logements neufs se vendent plus cher au m²",
      "La performance energetique impacte le prix",
      "Les petites surfaces ont un prix au m² plus eleve (effet studio)"
    ]
  }
  st.dataframe(pd.DataFrame(tests), use_container_width=True, hide_index=True)

  st.markdown("---")
  st.markdown("### Resultat du preprocessing")

  col1, col2, col3, col4 = st.columns(4)
  col1.metric("Colonnes initiales", "60", delta="-23 supprimees")
  col2.metric("Colonnes finales", "37", delta="18 num + 19 cat")
  col3.metric("Valeurs manquantes", "0", delta="Toutes imputees")
  col4.metric("Doublons", "0", delta="Aucun detecte")



# PAGE: MODELISATION


elif page == PAGES[4]:
  st.markdown("# Modelisation")
  st.markdown("---")

  st.markdown("### Configuration")
  col1, col2, col3 = st.columns(3)
  col1.metric("Echantillon d'entrainement", "80 000 lignes")
  col2.metric("Echantillon de test", "20 000 lignes")
  col3.metric("Features", "31 (18 num + 13 cat)")

  st.markdown("""
  **Echantillonnage** : 100k lignes sur 5.9M (compromis temps de calcul vs representativite).
  Split 80/20 avec `random_state=42`.
  """)

  st.markdown("---")

  # Resultats des modeles
  st.markdown("### Comparaison des modeles")


  results_data = {
    "Modele": ["Reg. Lineaire", "Ridge", "Lasso", "CatBoost", "MLP (Deep Learning)",
          "Random Forest", "XGBoost (optimise)", "RF (optimise)", "RF optimise + INSEE"],
    "RMSE (€/m²)": [809, 807, 807, 493, 478, 458, 437, 432, 402],
    "MAE (€/m²)": [583, 583, 582, 248, 257, 189, 214, 189, 159],
    "R²": [0.828, 0.832, 0.832, 0.937, 0.941, 0.946, 0.951, 0.947, 0.958],
    "Type": ["Lineaire", "Lineaire", "Lineaire", "Ensemble", "Deep Learning",
         "Ensemble", "Ensemble", "Ensemble", "Ensemble + INSEE"],
  }
  df_res = pd.DataFrame(results_data)

  # Tableau
  st.dataframe(
    df_res.sort_values("RMSE (€/m²)").style.highlight_min(subset=["RMSE (€/m²)"], color="#d4edda")
    .highlight_max(subset=["R²"], color="#d4edda"),
    use_container_width=True, hide_index=True
  )

  # Graphiques
  col_a, col_b = st.columns(2)

  with col_a:
    fig = px.bar(
      df_res.sort_values("RMSE (€/m²)"), x="Modele", y="RMSE (€/m²)",
      color="Type", title="RMSE par modele (plus bas = meilleur)",
      color_discrete_map={"Lineaire": "#ff6b6b", "Ensemble": "#51cf66", "Deep Learning": "#ffd43b", "Ensemble + INSEE": "#228be6"}
    )
    fig.update_layout(height=450, xaxis_tickangle=45)
    st.plotly_chart(fig, width="stretch")

  with col_b:
    fig = px.bar(
      df_res.sort_values("R²", ascending=False), x="Modele", y="R²",
      color="Type", title="R² par modele (plus haut = meilleur)",
      color_discrete_map={"Lineaire": "#ff6b6b", "Ensemble": "#51cf66", "Deep Learning": "#ffd43b", "Ensemble + INSEE": "#228be6"}
    )
    fig.update_layout(height=450, xaxis_tickangle=45)
    st.plotly_chart(fig, width="stretch")

  st.markdown("---")

  # Progression des modeles (waterfall)
  st.markdown("### Progression des performances")

  prog_models = ["Reg. Lineaire", "Random Forest", "RF (GridSearch)", "XGBoost (opt.)", "RF + INSEE"]
  prog_rmse = [809, 458, 432, 437, 402]
  prog_r2 = [0.828, 0.946, 0.947, 0.951, 0.958]
  prog_gains = ["Baseline", "-43% RMSE", "-5.4% RMSE", "~idem RF", "-8.5% RMSE"]

  fig = make_subplots(rows=1, cols=2, subplot_titles=("RMSE (€/m²) - Plus bas = meilleur",
                              "R² - Plus haut = meilleur"))

  fig.add_trace(go.Bar(x=prog_models, y=prog_rmse, name="RMSE",
    marker_color=[COLORS["bar2"], COLORS["bar1"], COLORS["bar1"], COLORS["bar1"], "#22c55e"],
    text=prog_gains, textposition="outside"), row=1, col=1)

  fig.add_trace(go.Bar(x=prog_models, y=prog_r2, name="R²",
    marker_color=[COLORS["bar2"], COLORS["bar1"], COLORS["bar1"], COLORS["bar1"], "#22c55e"],
    text=[f"{v:.3f}" for v in prog_r2], textposition="outside"), row=1, col=2)

  fig.update_layout(height=450, showlegend=False,
    title_text="Evolution des performances : du lineaire au modele enrichi")
  fig.update_yaxes(range=[0, 900], row=1, col=1)
  fig.update_yaxes(range=[0.7, 1.0], row=1, col=2)
  st.plotly_chart(fig, width="stretch")

  st.success("**+14 pts de R²** en passant du lineaire aux arbres. "
        "**+1.3 pts supplementaires** grace a l'optimisation et l'enrichissement INSEE.")

  st.markdown("---")

  # Radar chart multi-criteres

  # Enseignements
  st.markdown("### Enseignements cles")
  col1, col2 = st.columns(2)

  with col1:
    st.success("""
    **Ce qui a marche** :
    - Passage lineaire → arbres : **+14 points de R²** (0.83 → 0.94)
    - GridSearchCV : **+0.5 points** supplementaires
    - Inclusion du departement (DEP) comme feature
    """)

  with col2:
    st.warning("""
    **Ce qui n'a pas marche** :
    - Regularisation (Ridge, Lasso) : aucun gain
    - Deep Learning (MLP) : inferieur aux arbres sur donnees tabulaires
    - Variables haute cardinalite (INSEE_COM, CODE_IRIS) : exclues
    """)

  st.markdown("---")

  # Validation croisee
  st.markdown("### Validation croisee (5-fold)")


  cv_data = {
    "Modele": ["Random Forest", "XGBoost", "Ridge", "Lasso", "Reg. Lineaire"],
    "RMSE Moyenne": [456.75, 470.52, 808.44, 808.19, 808.15],
    "Ecart-type": [12.33, 15.35, 11.34, 11.21, 11.09],
    "R² Moyen": [0.945, 0.941, 0.827, 0.827, 0.827],
  }
  st.dataframe(pd.DataFrame(cv_data), use_container_width=True, hide_index=True)
  st.info("Le faible ecart-type du RF (12.3) montre que le modele est **stable** d'un fold a l'autre.")



# PAGE: MEILLEUR MODELE


elif page == PAGES[5]:
  st.markdown("# Analyse du meilleur modele")
  st.markdown("---")

  st.markdown("### Random Forest Optimise + Donnees INSEE")


  col1, col2, col3, col4 = st.columns(4)
  col1.metric("RMSE", "402 €/m²")
  col2.metric("MAE", "159 €/m²")
  col3.metric("R²", "0.958")
  col4.metric("Amelioration vs baseline", "+1.0%")

  st.markdown("""
  **Hyperparametres optimises (GridSearchCV 3-fold)** :
  - `n_estimators` = 200 | `max_depth` = None | `min_samples_leaf` = 1
  - Enrichi avec 4 variables INSEE (revenus, pauvrete, menages, revenus departementaux)
  """)

  st.markdown("---")

  # Analyse des erreurs
  st.markdown("### Analyse des erreurs")

  col_a, col_b = st.columns(2)

  with col_a:
    st.markdown("#### Statistiques des erreurs")
    err_stats = {
      "Metrique": ["Erreur moyenne", "Erreur mediane", "Ecart-type", "Predictions a ±100 €/m²",
             "Predictions a ±200 €/m²", "Predictions a ±500 €/m²"],
      "Valeur": ["-4.6 €/m²", "-0.4 €/m²", "402 €/m²", "73.5%", "81.2%", "90.9%"]    }
    st.dataframe(pd.DataFrame(err_stats), use_container_width=True, hide_index=True)

  with col_b:
    st.markdown("#### Erreur par type de bien")
    err_type = {
      "Type": ["Appartement", "Annexe", "Maison neuve", "Maison"],
      "MAE (€/m²)": [61, 66, 121, 233],
      "Observations": [8197, 269, 315, 11216]
    }
    df_err = pd.DataFrame(err_type)
    fig = px.bar(df_err, x="Type", y="MAE (€/m²)", color="Type",
           title="MAE par type de bien",
           color_discrete_sequence=px.colors.qualitative.Set2)
    fig.update_layout(height=350, showlegend=False)
    st.plotly_chart(fig, width="stretch")

  st.info("Le modele est **3.8x plus precis** sur les appartements (MAE=61) que sur les maisons (MAE=233). "
      "Les maisons sont plus heterogenes (terrain, etat, renovations...).")

  st.markdown("---")

  # Predictions vs Realite (simule a partir des donnees reelles)
  st.markdown("### Predictions vs Realite")

  try:
    df_pred, _ = load_data(sample_size=20000)
    model_best, _ = load_model()
    if model_best is not None:
      cols_drop_pred = ["Unnamed: 0", "index", "idannonce", "date",
               "prix_bien", "mensualiteFinance", "DEP_SOURCE", "prix_m2_vente"]
      cols_drop_pred = [c for c in cols_drop_pred if c in df_pred.columns]
      df_X = df_pred.drop(columns=cols_drop_pred, errors="ignore")

      var_num_pred = df_X.select_dtypes(include=["int64", "float64"]).columns.tolist()
      var_cat_pred = [c for c in df_X.select_dtypes(include=["object", "category"]).columns
              if df_X[c].nunique() <= 110]
      feats = var_num_pred + var_cat_pred

      try:
        y_true = df_pred["prix_m2_vente"].values
        y_pred = model_best.predict(df_X[feats])
        errors = y_pred - y_true

        col_pred1, col_pred2 = st.columns(2)

        with col_pred1:
          # Scatter pred vs actual
          scatter_df = pd.DataFrame({"Reel": y_true[:5000], "Predit": y_pred[:5000]})
          fig = px.scatter(scatter_df, x="Reel", y="Predit", opacity=0.2,
                   title="Predictions vs Valeurs reelles",
                   labels={"Reel": "Prix reel (€/m²)", "Predit": "Prix predit (€/m²)"},
                   color_discrete_sequence=[COLORS["bar1"]])
          # Diagonale parfaite
          max_val = max(y_true[:5000].max(), y_pred[:5000].max())
          fig.add_trace(go.Scatter(x=[0, max_val], y=[0, max_val],
            mode="lines", name="Prediction parfaite",
            line=dict(color="red", dash="dash")))
          fig.update_layout(height=450)
          st.plotly_chart(fig, width="stretch")

        with col_pred2:
          # Distribution des erreurs
          fig = px.histogram(pd.DataFrame({"Erreur": errors[:5000]}), x="Erreur", nbins=100,
                    title="Distribution des erreurs de prediction",
                    labels={"Erreur": "Erreur (€/m²)"},
                    color_discrete_sequence=[COLORS["bar2"]])
          fig.add_vline(x=0, line_dash="dash", line_color="red",
                 annotation_text="Erreur = 0")
          fig.update_layout(height=450)
          st.plotly_chart(fig, width="stretch")

        # Erreur par tranche de prix
        st.markdown("#### Erreur par tranche de prix")

        price_bins = [0, 2000, 3000, 4000, 5000, 8000, 50000]
        price_labels = ["<2000", "2000-3000", "3000-4000", "4000-5000", "5000-8000", ">8000"]
        df_err_range = pd.DataFrame({"prix_reel": y_true, "erreur_abs": np.abs(errors)})
        df_err_range["tranche"] = pd.cut(df_err_range["prix_reel"], bins=price_bins, labels=price_labels)
        err_by_range = df_err_range.groupby("tranche", observed=True).agg(
          mae=("erreur_abs", "mean"), count=("erreur_abs", "count")
        ).reset_index()

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=err_by_range["tranche"].astype(str), y=err_by_range["mae"],
          name="MAE (€/m²)", marker_color=COLORS["bar1"]), secondary_y=False)
        fig.add_trace(go.Scatter(x=err_by_range["tranche"].astype(str), y=err_by_range["count"],
          name="Nb observations", mode="lines+markers",
          line=dict(color=COLORS["bar2"], width=2)), secondary_y=True)
        fig.update_layout(height=400, title="MAE par tranche de prix et volume d'observations")
        fig.update_yaxes(title_text="MAE (€/m²)", secondary_y=False)
        fig.update_yaxes(title_text="Nombre d'observations", secondary_y=True)
        st.plotly_chart(fig, width="stretch")

        st.info("L'erreur augmente avec le prix : le modele est plus fiable sur les biens "
            "'standards' (<5000 €/m²) que sur les biens de luxe, moins representes dans le dataset.")

      except Exception:
        st.warning("Impossible de generer les graphiques de prediction (colonnes incompatibles avec le modele).")
  except Exception:
    st.warning("Donnees ou modele non disponibles pour les graphiques de prediction.")

  st.markdown("---")

  # Marge de precision
  st.markdown("### Precision des predictions")

  precision_data = {
    "Marge d'erreur": ["±100 €/m²", "±200 €/m²", "±500 €/m²", "±1000 €/m²"],
    "% predictions dans la marge": [72.7, 80.2, 89.8, 96.1]
  }
  df_prec = pd.DataFrame(precision_data)
  fig = px.bar(df_prec, x="Marge d'erreur", y="% predictions dans la marge",
         text="% predictions dans la marge",
         title="Pourcentage de predictions dans une marge d'erreur donnee",
         color_discrete_sequence=["#22c55e"])
  fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
  fig.update_layout(height=350, yaxis_range=[0, 105])
  st.plotly_chart(fig, width="stretch")

  st.success("**3 predictions sur 4** sont a moins de 100 €/m² du vrai prix. "
        "Pour un bien a 3 000 €/m², l'erreur typique est de ~3.3%.")

  st.markdown("---")

  # SHAP
  st.markdown("### Interpretabilite (SHAP)")
  st.markdown("""
  L'analyse SHAP (SHapley Additive exPlanations) montre quelles variables pesent le plus :
  """)

  shap_data = {
    "Variable": ["loyer_m2_median_n7", "taux_rendement_n7", "longitude", "latitude",
           "DEP (departement)", "surface", "dpeC", "nb_pieces"],
    "Importance SHAP": [0.556, 0.361, 0.009, 0.006, 0.015, 0.004, 0.002, 0.001],
    "Interpretation": [
      "Loyer median local = meilleur predicteur (loyers chers → prix chers)",
      "Faible rendement = zone chere (Paris), fort rendement = zone moins chere",
      "Effet Cote d'Azur / Alpes : l'est/sud-est plus cher",
      "Effet Paris / Ile-de-France au nord",
      "Certains departements (75, 92, 74) fortement impactants",
      "Petites surfaces = prix/m² plus eleve (effet studio)",
      "Performance energetique influence le prix",
      "Configuration du logement"
    ]
  }
  df_shap = pd.DataFrame(shap_data)

  fig = px.bar(df_shap, x="Importance SHAP", y="Variable", orientation="h",
         title="Importance SHAP des variables (Top 8)",
         color="Importance SHAP", color_continuous_scale="Viridis")
  fig.update_layout(height=400, yaxis={"categoryorder": "total ascending"})
  st.plotly_chart(fig, width="stretch")

  with st.expander("Details des interpretations SHAP"):
    st.dataframe(df_shap[["Variable", "Interpretation"]], use_container_width=True, hide_index=True)

  st.markdown("""
  **Conclusion** : Le modele a bien "appris" la geographie des prix immobiliers francais.
  Les deux variables dominantes (loyer local et taux de rendement) representent a elles seules
  plus de **90% de l'importance**. Le contexte locatif local est de loin le meilleur predicteur du prix de vente.
  """)



# PAGE: ENRICHISSEMENT EXTERNE


elif page == PAGES[6]:
  st.markdown("# Enrichissement avec donnees externes")
  st.markdown("---")

  st.markdown("""
  En parallele de la modelisation, nous avons collecte des donnees economiques et demographiques
  issues de l'**INSEE** et d'autres sources publiques pour tester si elles amelioreraient notre modele.
  """)

  # Donnees testees
  st.markdown("### Donnees externes integrees")

  ext_data = {
    "Source": ["INSEE FILO 2021", "INSEE FILO 2021", "INSEE FILO 2021", "INSEE"],
    "Variable": ["Revenu median par commune", "Nombre de menages par commune",
           "Taux de pauvrete par commune", "Revenu par departement"],
    "Cle de jointure": ["INSEE_COM", "INSEE_COM", "INSEE_COM", "DEP"],
    "Taux de remplissage": ["99.4%", "99.4%", "75.6%", "99.7%"],
    "Correlation (Spearman)": [0.466, 0.473, -0.222, 0.527]
  }
  st.dataframe(pd.DataFrame(ext_data), use_container_width=True, hide_index=True)

  st.markdown("---")

  # Impact
  st.markdown("### Impact sur le modele")

  col1, col2 = st.columns(2)
  with col1:
    fig = go.Figure(data=[

      go.Bar(name="Sans externes", x=["RMSE", "R²"], y=[406.03, 0.9575],
          marker_color=COLORS["bar1"]),
      go.Bar(name="Avec externes", x=["RMSE", "R²"], y=[401.95, 0.9584],
          marker_color="#51cf66"),
    ])
    fig.update_layout(barmode="group", title="Comparaison avec/sans donnees externes", height=400)
    st.plotly_chart(fig, width="stretch")

  with col2:
    st.markdown("#### Resultats")
    comp_data = {
      "Configuration": ["Sans externes", "Avec externes", "Gain"],
      "RMSE (€/m²)": ["406.03", "401.95", "+4.08 (+1.0%)"],      "R²": ["0.9575", "0.9584", "+0.0009"],    }
    st.dataframe(pd.DataFrame(comp_data), use_container_width=True, hide_index=True)

    st.success("Les donnees externes **ameliorent** le modele, avec un gain confirme sur les 3 folds de la cross-validation (gain moyen CV : 2.5%).")

  st.markdown("---")

  # Feature importance
  st.markdown("### Position dans le feature importance")

  fi_data = {
    "Rang": [1, 2, 3, 4, 5, 6],
    "Variable": ["loyer_m2_median_n7", "taux_rendement_n7", "revenu_median (commune)",
           "revenu_dept", "longitude", "nb_menages"],
    "Importance": [0.545, 0.348, 0.019, 0.013, 0.011, 0.009],
    "Nouvelle": ["Non", "Non", "OUI", "OUI", "Non", "OUI"]
  }
  df_fi = pd.DataFrame(fi_data)
  fig = px.bar(df_fi, x="Importance", y="Variable", orientation="h",
         color="Nouvelle",
         title="Top 6 Feature Importance (avec donnees externes)",
         color_discrete_map={"Non": COLORS["bar1"], "OUI": "#ff6b6b"})
  fig.update_layout(height=350, yaxis={"categoryorder": "total ascending"})
  st.plotly_chart(fig, width="stretch")

  st.info("3 des 4 nouvelles variables se placent dans le **Top 6** des feature importance, "
      "ce qui valide l'apport du contexte socio-economique local.")

  st.markdown("---")

  st.markdown("---")

  # Correlations des variables externes
  st.markdown("### Correlations des variables externes avec le prix")

  corr_ext = {
    "Variable": ["revenu_dept", "nb_menages", "revenu_median", "taux_pauvrete"],
    "Correlation Spearman": [0.527, 0.473, 0.466, -0.222],
    "Sens": ["Positif", "Positif", "Positif", "Negatif"]
  }
  df_corr_ext = pd.DataFrame(corr_ext)
  fig = px.bar(df_corr_ext, x="Correlation Spearman", y="Variable", orientation="h",
         color="Sens", title="Correlation (Spearman) des variables INSEE avec prix_m2_vente",
         color_discrete_map={"Positif": "#22c55e", "Negatif": "#ef4444"})
  fig.add_vline(x=0, line_color="gray")
  fig.update_layout(height=300, yaxis={"categoryorder": "total ascending"})
  st.plotly_chart(fig, width="stretch")

  st.markdown("""
  **Interpretation** : le revenu departemental est le meilleur predicteur parmi les nouvelles variables (r=0.527).
  Le taux de pauvrete a une correlation negative attendue : les communes pauvres ont des prix plus bas.
  """)



# PAGE: CONCLUSION & PERSPECTIVES


elif page == PAGES[7]:
  st.markdown("# Conclusion & Perspectives")
  st.markdown("---")

  st.markdown("### Ce que nous avons accompli")

  col1, col2 = st.columns(2)

  with col1:
    st.markdown("""
    **Resultats techniques** :
    - Modele Random Forest optimise + INSEE : **R² = 0.958**, RMSE = 402 €/m²
    - **72.7%** des predictions a moins de 100 €/m² du vrai prix
    - Analyse SHAP : le modele a bien appris la geographie des prix
    - Enrichissement INSEE : **+9.8%** d'amelioration RMSE
    """)

  with col2:
    st.markdown("""
    **Resultats metier** :
    - Pour un bien a 3 000 €/m² → erreur typique de ~100 €/m² (3.3%)
    - Fiable surtout sur les **appartements** (MAE = 67 €/m²)
    - Le loyer local et la localisation sont les facteurs cles
    - Les donnees socio-economiques (revenus, pauvrete) apportent un complement utile
    """)

  st.markdown("---")

  # Recapitulatif visuel de tous les modeles
  st.markdown("### Recapitulatif de tous les modeles testes")

  all_models = {
    "Modele": ["Reg. Lineaire", "Ridge", "Lasso", "CatBoost", "MLP (DL)",
          "RF Baseline", "XGBoost (opt.)", "RF (opt.)", "RF + INSEE"],
    "RMSE": [809, 809, 809, 499, 500, 459, 438, 434, 402],
    "R²": [0.828, 0.828, 0.828, 0.934, 0.934, 0.945, 0.950, 0.950, 0.958],
    "Famille": ["Lineaire", "Lineaire", "Lineaire", "Boosting", "Deep Learning",
          "Foret", "Boosting", "Foret", "Foret + INSEE"]
  }
  df_all = pd.DataFrame(all_models)

  fig = px.scatter(df_all, x="RMSE", y="R²", size=[30]*9, text="Modele",
           color="Famille", title="Carte des performances : RMSE vs R²",
           color_discrete_map={
             "Lineaire": "#ef4444", "Boosting": "#f59e0b",
             "Deep Learning": "#8b5cf6", "Foret": COLORS["bar1"],
             "Foret + INSEE": "#22c55e"
           })
  fig.update_traces(textposition="top center", textfont_size=10)
  fig.update_layout(height=450, xaxis_title="RMSE (€/m²) - Plus bas = meilleur",
    yaxis_title="R² - Plus haut = meilleur")
  # Zone ideale
  fig.add_annotation(x=402, y=0.958, text="Meilleur modele", showarrow=True,
    arrowhead=2, arrowcolor="#22c55e", font=dict(color="#22c55e", size=12))
  st.plotly_chart(fig, width="stretch")

  st.markdown("---")

  # Limites et auto-critique
  st.markdown("### Limites et auto-critique")

  limits = {
    "Echantillonnage": "Entrainement sur 100k/5.9M lignes (1.7%) -compromis impose par le temps de calcul",
    "Variables exclues": "INSEE_COM et CODE_IRIS (haute cardinalite) potentiellement tres informatives",
    "Donnees d'annonces": "Prix affiches vs prix de vente reels (biais potentiel apres negociation)",
    "Desequilibre geographique": "Gironde (216k annonces) vs Lozere (2k) -biais vers les marches urbains",
    "Maisons sous-performantes": "MAE = 252 €/m² pour les maisons vs 67 pour les appartements",
    "Interpretabilite": "SHAP calcule sur 500 obs. seulement (contrainte de temps)",
  }

  for title, desc in limits.items():
    st.warning(f"**{title}** : {desc}")

  st.markdown("---")

  # Perspectives
  st.markdown("### Perspectives d'amelioration")

  perspectives = [
    ("Target Encoding", "Exploiter INSEE_COM et CODE_IRIS sans explosion dimensionnelle"),
    ("Plus de donnees", "Entrainer sur 1M+ lignes avec plus de puissance de calcul (GPU, cloud)"),
    ("Donnees externes", "Transport, ecoles, commerces, espaces verts, criminalite..."),
    ("Stacking / Blending", "Combiner RF + XGBoost + CatBoost pour un gain supplementaire"),
    ("Modeles regionaux", "Modeles specialises par region pour capturer les specificites locales"),
    ("Dimension temporelle", "Integrer l'evolution des prix et les tendances macro-economiques"),
  ]

  cols = st.columns(2)
  for i, (icon_title, desc) in enumerate(perspectives):
    with cols[i % 2]:
      st.info(f"**{icon_title}**\n\n{desc}")

  st.markdown("---")
  st.markdown("### Mot de fin")
  st.success("""
  Ce projet aboutit a un modele capable de predire le prix au m² avec un R² de 0.958
  (95.8% de variance expliquee), en combinant un Random Forest optimise avec des donnees
  socio-economiques INSEE.
  Le loyer local et la localisation geographique sont les variables les plus influentes,
  ce qui est coherent avec l'adage immobilier : **"l'emplacement, l'emplacement, l'emplacement"**.

  L'ajout de donnees externes (revenus, pauvrete, menages) a permis d'ameliorer les performances,
  et plusieurs pistes restent a explorer pour aller plus loin.
  """)



# PAGE: DEMO (PoC)


elif page == PAGES[8]:
  st.markdown("# Demo - Estimation du prix au m²")
  st.markdown("---")
  st.markdown("### Proof of Concept : estimez le prix d'un bien immobilier")

  model, model_name = load_model()

  if model is None:
    st.error("Aucun modele sauvegarde trouve dans `models/`. "
         "Veuillez executer les notebooks de modelisation d'abord.")
    st.stop()

  model_labels = {
    "best_model_enriched.pkl": "RF Optimise + INSEE",
    "best_model_optimized.pkl": "RF Optimise (GridSearchCV)",
    "rf_france.pkl": "Random Forest Baseline",
  }
  st.success(f"Modele charge : **{model_labels.get(model_name, model_name)}**")

  # Charger les features attendues par le modele
  df_sample, _ = load_data()

  # Recuperer les features directement depuis le modele
  if hasattr(model, "feature_names_in_"):
    features_to_use = list(model.feature_names_in_)
  else:
    feature_info_path = os.path.join(MODELS_DIR, "feature_info_enriched.pkl")
    if os.path.exists(feature_info_path):
      feature_info = joblib.load(feature_info_path)
      features_to_use = feature_info.get("var_num", []) + feature_info.get("var_cat", [])
    else:
      cols_drop = ["Unnamed: 0", "index", "idannonce", "date",
             "prix_bien", "mensualiteFinance", "DEP_SOURCE", "prix_m2_vente"]
      cols_drop = [c for c in cols_drop if c in df_sample.columns]
      df_features = df_sample.drop(columns=cols_drop, errors="ignore")
      var_num_list = df_features.select_dtypes(include=["int64", "float64"]).columns.tolist()
      var_cat_all = df_features.select_dtypes(include=["object", "category"]).columns.tolist()
      var_cat_list = [c for c in var_cat_all if df_features[c].nunique() <= 110]
      features_to_use = var_num_list + var_cat_list

  st.markdown("---")

  # Formulaire de saisie
  col_form1, col_form2, col_form3 = st.columns(3)

  with col_form1:
    st.markdown("#### Caracteristiques du bien")
    type_bien = st.selectbox("Type de bien", ["m", "a", "an", "mn"],
                 format_func=lambda x: {"m": "Maison", "a": "Appartement",
                             "an": "Appartement neuf", "mn": "Maison neuve"}[x])
    surface = st.slider("Surface (m²)", min_value=10, max_value=500, value=80, step=5)
    nb_pieces = st.slider("Nombre de pieces", min_value=1, max_value=12, value=3)
    etage = st.slider("Etage", min_value=0, max_value=20, value=0)
    logement_neuf = "o" if type_bien in ["an", "mn"] else st.selectbox("Logement neuf ?", ["n", "o"],
                                         format_func=lambda x: {"n": "Non", "o": "Oui"}[x])

  with col_form2:
    st.markdown("#### Performance energetique")
    dpe_class = st.selectbox("Classe DPE", ["A", "B", "C", "D", "E", "F", "G"], index=3)
    dpe_c = st.slider("Consommation energetique (kWh/m²/an)", 0, 500, 200)
    ges_class = st.selectbox("Classe GES", ["A", "B", "C", "D", "E", "F", "G"], index=3)

  with col_form3:
    st.markdown("#### Localisation")
    # Liste des departements
    deps_available = sorted(df_sample["DEP"].dropna().unique().astype(str))
    dep = st.selectbox("Departement", deps_available, index=deps_available.index("75") if "75" in deps_available else 0)

    # Coordonnees approximatives par departement (simplifie)
    dept_coords = {
      "75": (48.86, 2.35), "92": (48.84, 2.25), "93": (48.91, 2.48),
      "94": (48.78, 2.47), "06": (43.70, 7.25), "13": (43.30, 5.37),
      "69": (45.76, 4.84), "33": (44.84, -0.58), "31": (43.60, 1.44),
      "34": (43.61, 3.87), "59": (50.63, 3.06), "44": (47.22, -1.55),
      "67": (48.58, 7.75), "74": (46.07, 6.41), "2A": (41.92, 8.74),
    }
    default_lat, default_lon = dept_coords.get(dep, (46.5, 2.5))
    latitude = st.number_input("Latitude", value=default_lat, format="%.5f")
    longitude = st.number_input("Longitude", value=default_lon, format="%.5f")

    # Pre-remplir le loyer avec la mediane du departement selectionne
    dept_loyer_default = df_sample.loc[df_sample["DEP"].astype(str) == str(dep), "loyer_m2_median_n7"]
    default_loyer = round(float(dept_loyer_default.median()), 1) if len(dept_loyer_default) > 0 else 12.0
    loyer_m2 = st.slider("Loyer median local (€/m²/mois)", 5.0, 35.0, default_loyer, 0.5)

  st.markdown("---")

  # Prediction
  if st.button("Estimer le prix au m²", type="primary", use_container_width=True):
    try:
      # Construire le DataFrame d'input avec les valeurs medianes comme base
      # Colonnes categoriques attendues par le OHE du pipeline
      cat_cols_model = ['type_annonceur', 'typedebien', 'typedetransaction', 'dpeL',
               'annonce_exclusive', 'exposition', 'ges_class', 'categorie_annonceur',
               'logement_neuf', 'typedebien_lite', 'TYP_IRIS_x', 'TYP_IRIS_y', 'DEP']
      input_data = {}

      for col in features_to_use:
        if col in cat_cols_model:
          # Toujours traiter comme categorique (mode + string)
          if col in df_sample.columns:
            mode_vals = df_sample[col].astype(str).mode()
            input_data[col] = [mode_vals.iloc[0] if len(mode_vals) > 0 else ""]
          else:
            input_data[col] = [""]
        elif col in df_sample.columns:
          if df_sample[col].dtype in ["int64", "float64"]:
            input_data[col] = [df_sample[col].median()]
          else:
            mode_vals = df_sample[col].mode()
            input_data[col] = [mode_vals.iloc[0] if len(mode_vals) > 0 else ""]
        else:
          input_data[col] = [0]

      df_input = pd.DataFrame(input_data)

      # Remplir les valeurs saisies par l'utilisateur
      if "surface" in df_input.columns:
        df_input["surface"] = surface
      if "nb_pieces" in df_input.columns:
        df_input["nb_pieces"] = nb_pieces
      if "etage" in df_input.columns:
        df_input["etage"] = etage
      if "typedebien" in df_input.columns:
        df_input["typedebien"] = type_bien
      if "typedebien_lite" in df_input.columns:
        df_input["typedebien_lite"] = type_bien[0]  # m ou a
      if "logement_neuf" in df_input.columns:
        df_input["logement_neuf"] = logement_neuf
      if "dpeL" in df_input.columns:
        df_input["dpeL"] = dpe_class
      if "dpeC" in df_input.columns:
        df_input["dpeC"] = dpe_c
      if "ges_class" in df_input.columns:
        df_input["ges_class"] = ges_class
      if "DEP" in df_input.columns:
        df_input["DEP"] = dep
      if "mapCoordonneesLatitude" in df_input.columns:
        df_input["mapCoordonneesLatitude"] = latitude
      if "mapCoordonneesLongitude" in df_input.columns:
        df_input["mapCoordonneesLongitude"] = longitude
      if "loyer_m2_median_n7" in df_input.columns:
        df_input["loyer_m2_median_n7"] = loyer_m2
      if "loyer_m2_median_n6" in df_input.columns:
        df_input["loyer_m2_median_n6"] = loyer_m2
      # Variables locales : utiliser les medianes du departement selectionne
      dept_mask = df_sample["DEP"].astype(str) == str(dep)
      local_vars = ["taux_rendement_n7", "taux_rendement_n6", "nb_log_n7", "nb_log_n6",
             "loyer_m2_median_n7", "loyer_m2_median_n6", "IRIS"]
      for lv in local_vars:
        if lv in df_input.columns:
          dept_vals = df_sample.loc[dept_mask, lv]
          if len(dept_vals) > 0:
            df_input[lv] = dept_vals.median()
      # Ecraser loyer si l'utilisateur l'a saisi
      if "loyer_m2_median_n7" in df_input.columns:
        df_input["loyer_m2_median_n7"] = loyer_m2
      if "loyer_m2_median_n6" in df_input.columns:
        df_input["loyer_m2_median_n6"] = loyer_m2
      if "REG" in df_input.columns:
        reg_map = {
          "75": 11, "92": 11, "93": 11, "94": 11, "77": 11, "78": 11, "91": 11, "95": 11,
          "06": 93, "13": 93, "83": 93, "84": 93, "04": 93, "05": 93,
          "69": 84, "01": 84, "07": 84, "26": 84, "38": 84, "42": 84, "43": 84, "63": 84, "73": 84, "74": 84,
          "33": 75, "24": 75, "40": 75, "47": 75, "64": 75,
          "31": 76, "09": 76, "12": 76, "32": 76, "46": 76, "65": 76, "81": 76, "82": 76,
          "34": 76, "11": 76, "30": 76, "48": 76, "66": 76,
          "44": 52, "49": 52, "53": 52, "72": 52, "85": 52,
          "59": 32, "62": 32,
        }
        df_input["REG"] = reg_map.get(dep, 0)

      # Colonnes INSEE externes - approximation par departement
      ext_data = load_external_data()
      dep_str = str(dep).zfill(2)

      if "revenu_median" in features_to_use or "nb_menages" in features_to_use:
        rev_com = ext_data.get("revenus_communes")
        if rev_com is not None:
          dept_rev = rev_com[rev_com["code_dept"].astype(str).str.zfill(2) == dep_str]
          if len(dept_rev) > 0:
            if "revenu_median" in features_to_use:
              df_input["revenu_median"] = dept_rev["revenu_median"].median()
            if "nb_menages" in features_to_use:
              df_input["nb_menages"] = dept_rev["nb_menages"].median()

      if "taux_pauvrete" in features_to_use:
        pauv = ext_data.get("pauvrete_communes")
        if pauv is not None:
          dept_pauv = pauv[pauv["code_dept"].astype(str).str.zfill(2) == dep_str]
          if len(dept_pauv) > 0:
            df_input["taux_pauvrete"] = dept_pauv["taux_pauvrete"].median()

      if "revenu_dept" in features_to_use:
        rev_dept = ext_data.get("revenus_dept")
        if rev_dept is not None:
          dept_r = rev_dept[rev_dept["code_dept"].astype(str).str.zfill(2) == dep_str]
          if len(dept_r) > 0:
            df_input["revenu_dept"] = dept_r["revenu"].median()

      # Forcer les types corrects avant prediction
      for col in cat_cols_model:
        if col in df_input.columns:
          df_input[col] = df_input[col].astype(str)

      # Prediction
      prediction = model.predict(df_input[features_to_use])[0]

      # Affichage
      st.markdown("---")
      st.markdown("### Resultat de l'estimation")

      col_r1, col_r2, col_r3 = st.columns(3)
      with col_r1:
        st.metric("Prix estime au m²", f"{prediction:,.0f} €/m²")
      with col_r2:
        prix_total = prediction * surface
        st.metric("Prix total estime", f"{prix_total:,.0f} €")
      with col_r3:
        marge = "± 402 €/m²" if "enriched" in (model_name or "") else "± 432 €/m²"
        st.metric("Marge d'erreur typique", marge)

      # Barre de contexte
      st.markdown("#### Positionnement par rapport au marche")

      df_compare, _ = load_data(sample_size=50000)
      dept_data = df_compare[df_compare["DEP"].astype(str) == str(dep)]["prix_m2_vente"]
      # Exclure les valeurs plafonnees (clipping IQR)
      dept_data = dept_data[dept_data < dept_data.max()]

      if len(dept_data) > 10:
        percentile = (dept_data < prediction).mean() * 100

        fig = go.Figure()
        fig.add_trace(go.Histogram(x=dept_data, nbinsx=50, name=f"Dep. {dep}",
                      marker_color=COLORS["bar1"], opacity=0.7))
        fig.add_vline(x=prediction, line_dash="dash", line_color="red",
               annotation_text=f"Votre estimation: {prediction:,.0f} €/m²",
               annotation_position="top right")
        fig.add_vline(x=dept_data.median(), line_dash="dot", line_color="green",
               annotation_text=f"Mediane dept: {dept_data.median():,.0f} €/m²")
        fig.update_layout(
          title=f"Distribution des prix dans le departement {dep}",
          xaxis_title="Prix au m² (€)",
          yaxis_title="Nombre d'annonces",
          height=400
        )
        st.plotly_chart(fig, width="stretch")

        st.info(f"Votre estimation se situe au **{percentile:.0f}e percentile** "
            f"des prix du departement {dep}.")
      else:
        st.warning(f"Pas assez de donnees pour le departement {dep} dans l'echantillon.")

    except Exception as e:
      st.error(f"Erreur lors de la prediction : {str(e)}")
      st.info("Le modele attend des features specifiques. Verifiez que le modele sauvegarde "
          "est compatible avec les features actuelles.")



# FOOTER


st.markdown("---")
st.markdown(
  "<div style='text-align: center; color: #999; font-size: 0.9em;'>"
  "Compagnon Immo -Projet fil rouge ML Engineer -DataScientest 2025/2026"
  "</div>",
  unsafe_allow_html=True
)
