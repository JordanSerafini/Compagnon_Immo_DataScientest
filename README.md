# Compagnon Immo - Prediction du Prix au m2 Immobilier en France

Projet de Machine Learning pour estimer le prix au metre carre d'un bien immobilier en France, a partir de 5.9 millions d'annonces couvrant 101 departements (2019-2026).

Realise dans le cadre de la formation **Machine Learning Engineer** (RNCP niveau 7) chez DataScientest/Liora.

---

## Resultats

| Modele | RMSE (eur/m2) | R2 |
|--------|---------------|-----|
| Regression Lineaire | 809 | 0.828 |
| Random Forest (base) | 459 | 0.945 |
| RF optimise (GridSearch) | 434 | 0.950 |
| **RF optimise + donnees INSEE** | **397** | **0.958** |

Le modele final predit le prix au m2 avec une erreur moyenne de 397 eur/m2. Pour environ 73% des biens, la prediction est a moins de 100 eur/m2 du prix reel.

---

## Structure du projet

```
.
├── etape_1/                          # Exploration et preprocessing
│   ├── 00_data_creation_france.ipynb        # Telechargement des donnees
│   ├── 01_data_exploration_Part_01.ipynb    # Nettoyage, NA, types
│   ├── 01_data_exploration_Part_02.ipynb    # Stats descriptives, correlations, VIF
│   ├── 01_data_exploration_Part_03.ipynb    # Analyse geographique et temporelle
│   └── 02_data_preprocessing_france.ipynb   # Preprocessing complet
│
├── etape_2/                          # Modelisation
│   ├── 03_data_modeling_france.ipynb                      # 6 modeles baseline + validation croisee
│   ├── 04_optimization_advanced_france.ipynb              # GridSearch, MLP, SHAP
│   ├── 05_exploration_aggregation_externes.ipynb          # Exploration donnees INSEE
│   └── 06_integration_donnees_externes_model_final.ipynb  # Modele final enrichi
│
├── streamlit/                        # Application de demonstration
│   └── app.py                                  # Dashboard interactif
│
├── Rapports/
│   ├── Rapport_Rendu1_Exploration_Preprocessing.md
│   └── Rapport_Rendu2_Modelisation.md
│
├── annexes_billal/                   # Travaux exploratoires (Billal)
├── annexes_jordan/                   # Donnees externes INSEE (Jordan)
│
├── data/                             # Donnees (non versionne, voir .gitignore)
│   └── annonces_france/
├── models/                           # Modeles sauvegardes (non versionne)
│
├── requirements.txt
└── .gitignore
```

---

## Donnees

- **Source** : [klopstock-dviz/immo_vis](https://github.com/klopstock-dviz/immo_vis) - annonces immobilieres par departement
- **Volume** : 5 906 366 annonces, 60 variables initiales, 37 apres preprocessing
- **Periode** : fevrier 2019 - janvier 2026
- **Variable cible** : `prix_m2_vente` (prix au m2)

Les fichiers CSV ne sont pas inclus dans le repo (trop volumineux). Le notebook `00_data_creation_france.ipynb` permet de les telecharger.

---

## Installation

```bash
# Cloner le repo
git clone <url_du_repo>
cd sep25_alt1_ds_compagnon_immo

# Creer un environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installer les dependances
pip install -r requirements.txt
```

## Utilisation

**Notebooks** : executer dans l'ordre `etape_1/` puis `etape_2/`.

**Streamlit** :
```bash
streamlit run streamlit/app.py
```

Le dashboard permet de visualiser les donnees, les resultats des modeles, et de tester des predictions sur des biens fictifs.

---

## Stack technique

- Python 3.12
- pandas, numpy, scipy
- scikit-learn 1.8, XGBoost, CatBoost
- SHAP (interpretabilite)
- matplotlib, seaborn, plotly
- Streamlit (dashboard)
- Jupyter Notebook

---

## Equipe

Projet realise en groupe dans le cadre de la formation DataScientest (promotion septembre 2025).
