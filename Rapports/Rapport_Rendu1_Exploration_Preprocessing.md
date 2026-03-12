# Rapport de Projet - Prédiction du Prix au m² Immobilier en France

## Rendu 1 : Exploration, Data Visualisation et Pre-processing des données

---

# 1. Introduction

## 1.1 Contexte

L'objectif de ce projet est de construire un modèle de Machine Learning pour estimer le prix au mètre carré d'un bien immobilier en France. Aujourd'hui, l'estimation des prix repose beaucoup sur l'expertise humaine et la connaissance du marché local. On s'est dit qu'un outil basé sur les données pourrait compléter cette expertise en apportant une estimation plus objective.

Côté technique, on a vite réalisé que le jeu de données était assez massif (environ 6 millions d'annonces, 1.3 Go), ce qui nous a posé pas mal de problèmes de gestion mémoire et de temps de calcul. On a aussi dû gérer beaucoup de valeurs manquantes, des outliers, et des variables catégorielles avec énormément de modalités (codes INSEE, IRIS, etc.).

En termes d'applications, un tel outil pourrait servir aux particuliers qui veulent estimer leur bien, aux agences pour le pricing, ou aux investisseurs pour analyser le marché.

## 1.2 Objectifs

**Objectif principal** : prédire `prix_m2_vente` (prix au mètre carré) à partir des caractéristiques d'un bien et de sa localisation.

**Objectifs secondaires** :
1. Identifier les variables les plus influentes sur les prix
2. Analyser les disparités géographiques entre départements et régions
3. Étudier l'évolution des prix sur 2019-2026, notamment l'impact de la crise COVID
4. Produire un modèle interprétable, utilisable en contexte professionnel

## 1.3 Équipe et contexte de formation

Ce projet est réalisé dans le cadre de la formation Machine Learning Engineer (RNCP niveau 7) chez DataScientest. Notre équipe est composée de membres aux profils complémentaires. Aucun d'entre nous n'est expert en immobilier, mais on s'est documentés (rapports de notaires, études INSEE) pour mieux comprendre le fonctionnement du marché.

---

# 2. Données

## 2.1 Source

Les données proviennent du repository GitHub `klopstock-dviz/immo_vis`, qui agrège des annonces de ventes immobilières par département. On a automatisé le téléchargement des 101 départements (métropole + DOM-TOM) via un script Python qui traite les fichiers par batch de 10 pour ne pas faire exploser la mémoire.

Point important : il s'agit d'annonces (prix affichés) et non de transactions réelles. Les prix après négociation peuvent être différents.

## 2.2 Volumétrie

- **5 906 366** annonces
- **60** variables initiales
- **1 293 Mo** de données brutes
- **101** départements couverts
- Période : février 2019 à janvier 2026

## 2.3 Structure des variables

Les 60 variables se répartissent en plusieurs catégories :

**Caractéristiques du bien** : `typedebien`, `surface`, `nb_pieces`, `etage`, `balcon`, `cave`, `parking`...

**Performance énergétique** : `dpeL` (étiquette DPE), `dpeC` (consommation), `ges_class`

**Prix** : `prix_bien`, `prix_m2_vente` (variable cible), `mensualiteFinance`

**Localisation** : `mapCoordonneesLatitude/Longitude`, `INSEE_COM`, `CODE_IRIS`, `DEP`, `REG`

**Annonce** : `type_annonceur`, `date`, `annonce_exclusive`

**Marché locatif** : `loyer_m2_median_n6/n7`, `taux_rendement_n6/n7`

## 2.4 Variable cible

La variable cible est `prix_m2_vente = prix_bien / surface`. On a choisi le prix au m² plutôt que le prix absolu car ça permet de comparer des biens de tailles différentes, et c'est la métrique la plus courante dans le secteur immobilier.

## 2.5 Limites identifiées

- **Valeurs aberrantes** : certains prix au m² sont infinis (surface = 0) ou manifestement erronés
- **Valeurs manquantes** : 19 colonnes présentent plus de 40% de NA, dont `annee_construction` (59%) et `parking` (99.8%)
- **Déséquilibre géographique** : la Gironde totalise 216k annonces contre seulement 2k pour la Lozère
- **Période COVID** : le marché 2019-2026 a été pas mal perturbé (confinements, taux bas, inflation)

---

# 3. Pre-processing

## 3.1 Nettoyage

**Suppression des colonnes à plus de 40% de NA** : 19 colonnes ont été retirées (parking 99.8%, videophone 99%, prix_terrain 99%, surface_terrain 50%, annee_construction 59%...). Au-delà de 40% de valeurs manquantes, on a estimé que l'imputation risquerait d'introduire trop de biais.

**Suppression des colonnes non pertinentes** :
- `idannonce` : identifiant unique, pas de valeur prédictive
- `DEP_SOURCE` : redondant avec `DEP`
- `prix_bien` et `mensualiteFinance` : ces variables créent un **data leakage** — puisque `prix_m2_vente = prix_bien / surface`, garder `prix_bien` en feature permettrait au modèle de recalculer directement la cible. L'analyse VIF a confirmé ce problème (VIF > 345).

Après nettoyage : **37 colonnes** restantes. **0 doublon** détecté dans le dataset.

## 3.2 Imputation des valeurs manquantes

**Variables numériques** — imputation par la médiane (plus robuste aux outliers que la moyenne) :
- `dpeC` (32% NA) : médiane 212.8
- `loyer_m2_median_n6/n7` (~21-28% NA)
- `duree_int` (2.8% NA) : médiane 28

**Variables catégorielles** — imputation par le mode ou valeur par défaut :
- `logement_neuf` (2% NA) → `'n'` (la grande majorité des biens sont anciens)
- `ges_class` (22% NA) → mode
- `categorie_annonceur` (0.05% NA) → mode

Après imputation : aucune valeur manquante restante.

## 3.3 Traitement des outliers

Les lignes avec `prix_m2_vente = inf` ont d'abord été supprimées (1 ligne, surface = 0).

On a ensuite appliqué la méthode IQR (winsorisation) sur les variables numériques :
- Bornes : Q1 - 1.5×IQR / Q3 + 1.5×IQR
- Les valeurs hors bornes sont "cappées" plutôt que supprimées, pour garder un maximum d'observations

Variables les plus concernées :

| Variable | Outliers cappés |
|----------|----------------|
| duree_int | 931 987 |
| balcon | 755 473 |
| nb_log_n7 | 704 884 |
| etage | 652 208 |
| nb_log_n6 | 422 794 |
| prix_m2_vente | 351 969 |
| surface | 273 430 |

Les coordonnées GPS ont été exclues du traitement car les valeurs extrêmes des DOM-TOM sont légitimes.

## 3.4 Normalisation

Pas de normalisation à ce stade. On la fera lors de la modélisation, sur le jeu d'entraînement uniquement, sachant que certains algorithmes (arbres de décision, Random Forest) n'en ont pas besoin.

## 3.5 Analyse de la multicollinéarité (VIF)

| Variable | R² | VIF |
|----------|-----|-----|
| prix_bien | 0.997 | 346.0 |
| mensualiteFinance | 0.997 | 345.9 |
| taux_rendement_n7 | 0.993 | 147.8 |
| taux_rendement_n6 | 0.993 | 147.8 |
| loyer_m2_median_n7 | 0.635 | 2.7 |
| nb_pieces | 0.312 | 1.5 |

Les VIF très élevés de `prix_bien` et `mensualiteFinance` ont confirmé la décision de les retirer (data leakage + multicollinéarité).

---

# 4. Visualisations et analyses

## 4.1 Distributions

- **Surface** : concentrée entre 50 et 150 m², médiane 91 m², distribution asymétrique à droite
- **Nombre de pièces** : pic sur les 4 pièces, rare au-delà de 10
- **Prix au m²** : médiane ~2 976 €/m², IQR [1 997 - 4 418 €/m²], queue de distribution vers les prix élevés (Paris, Côte d'Azur)
- **Type de bien** : 56% maisons, 41% appartements, 3% neuf
- **DPE** : classe D la plus fréquente, pas mal de "NS" (non spécifié)
- **Logement neuf** : 90% ancien, 10% neuf

## 4.2 Corrélations (Spearman)

Corrélations avec la variable cible (`prix_m2_vente`) :
- `latitude` : corrélation positive modérée (effet Paris/Île-de-France)
- `loyer_m2_median` : corrélation positive, ce qui est logique — les quartiers chers en location le sont aussi à la vente
- `surface` : corrélation négative faible (les petites surfaces ont un prix au m² plus élevé)

Corrélations inter-variables notables :
- `prix_bien` / `mensualiteFinance` : ~0.99
- `taux_rendement_n6` / `n7` : > 0.95
- `surface` / `nb_pieces` : ~0.60

Le test de Kolmogorov-Smirnov montre qu'aucune variable ne suit une distribution normale (p-value = 0 pour toutes), ce qui justifie l'utilisation de tests non-paramétriques par la suite.

## 4.3 Analyse géographique

On a tracé une carte des prix au m² sur un échantillon de 50 000 annonces (France métropolitaine), avec les gares SNCF superposées.

**Top 5 des départements les plus chers** (prix médian au m²) :
1. Paris (75) : 11 195 €/m²
2. Hauts-de-Seine (92) : 7 347 €/m²
3. Alpes-Maritimes (06) : 5 612 €/m²
4. Val-de-Marne (94) : 5 300 €/m²
5. Corse-du-Sud (2A) : 4 787 €/m²

**Top 5 les moins chers** :
1. Creuse (23) : 900 €/m²
2. Haute-Marne (52) : 981 €/m²
3. Meuse (55) : 1 030 €/m²
4. Nièvre (58) : 1 040 €/m²
5. Haute-Saône (70) : 1 163 €/m²

L'écart entre Paris et la Creuse est d'un facteur 12, ce qui montre bien la diversité du marché immobilier français.

## 4.4 Évolution temporelle

Sur le graphique temporel, on observe une tendance globalement haussière sur 2019-2026. On a matérialisé les trois confinements sur le graphique. Ce qui est assez surprenant, c'est que les prix n'ont pas vraiment baissé pendant le COVID. On pense que c'est lié aux taux d'intérêt qui étaient très bas à l'époque, à l'épargne accumulée pendant les confinements, et aussi au fait que beaucoup de gens ont voulu déménager (quitter les grandes villes, chercher un jardin, etc.). En revanche, on voit un ralentissement sur la fin de la période, sans doute à cause de la remontée des taux et de l'inflation.

## 4.5 Tests statistiques

On a voulu vérifier nos observations visuelles par des tests statistiques. Comme aucune variable ne suit une loi normale, on a utilisé des tests non-paramétriques :

1. **Kruskal-Wallis** : les prix au m² diffèrent significativement selon le type de bien
2. **Spearman** (prix vs loyer local) : corrélation positive significative
3. **Mann-Whitney** : le neuf est significativement plus cher que l'ancien
4. **Chi²** : lien significatif entre classe DPE et tranche de prix
5. **Spearman** (surface vs prix/m²) : corrélation négative significative (effet de taille)

Tous les tests sont significatifs (p < 0.05), mais il faut nuancer : avec un dataset de 5.9M lignes, presque n'importe quel test sera significatif. C'est plutôt la taille de l'effet qui est informative ici.

---

# 5. Conclusion et perspectives

## 5.1 Bilan

À l'issue de cette phase d'exploration et de preprocessing, on a un dataset nettoyé de 5.9 millions d'annonces avec 37 variables, prêt pour la modélisation. Les valeurs manquantes ont été imputées, les outliers traités par winsorisation, et les variables problématiques (data leakage) ont été retirées.

## 5.2 Variables clés identifiées

**Numériques** : `surface`, `nb_pieces`, `latitude/longitude`, `loyer_m2_median`, `dpeC`

**Catégorielles** : `typedebien`, `DEP`, `dpeL`, `logement_neuf`

## 5.3 Défis pour la modélisation

1. Gérer les variables catégorielles à forte cardinalité (`INSEE_COM` : 34k valeurs, `CODE_IRIS` : 48k) — on ne peut pas tout one-hot encoder
2. Multicollinéarité résiduelle entre certaines variables
3. Le modèle devra fonctionner aussi bien à Paris qu'en zone rurale, malgré l'hétérogénéité géographique
4. Temps de calcul sur un dataset de 6 millions de lignes

## 5.4 Pistes pour la modélisation (Rendu 2)

- **Baseline** : Régression linéaire avec régularisation Ridge/Lasso
- **Modèles avancés** : Random Forest, XGBoost, CatBoost
- **Optimisation** : GridSearch, validation croisée, feature selection
- **Métriques** : R², RMSE, MAE

---

# 6. Annexes

## 6.1 Fichiers du projet

| Fichier | Description |
|---------|-------------|
| `00_data_creation_france.ipynb` | Téléchargement des données depuis GitHub |
| `01_data_exploration_Part_01_france.ipynb` | Exploration initiale, analyse des NA, nettoyage |
| `01_data_exploration_Part_02_france.ipynb` | Statistiques descriptives, corrélations, VIF |
| `01_data_exploration_Part_03_france.ipynb` | Analyse géographique et temporelle |
| `02_data_preprocessing_france.ipynb` | Preprocessing complet, outliers, imputation |

## 6.2 Environnement technique

- Python 3.12, pandas, numpy, matplotlib, seaborn, scipy, scikit-learn
- Jupyter Notebook, Git / GitHub

## 6.3 Répartition du travail

Le projet a été réalisé en groupe, avec une répartition des tâches couvrant la collecte, l'exploration, le preprocessing et la rédaction. Les notebooks ont été développés de manière collaborative et versionnés sur GitHub.

---

*Rapport rédigé dans le cadre de la formation ML Engineer — DataScientest*
