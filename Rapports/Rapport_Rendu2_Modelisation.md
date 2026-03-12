# Rapport de Projet - Prédiction du Prix au m² Immobilier en France - Rendu 2 : Modélisation

---

## 1. Classification du problème

### 1.1 Type de problème

Notre projet est un problème de **régression supervisée**. On cherche à prédire une valeur continue : le prix au mètre carré (`prix_m2_vente`) d'un bien immobilier. Ce n'est donc ni de la classification, ni du clustering.

Plus concrètement, on se rapproche d'une tâche d'**estimation automatique de prix** (price prediction), un domaine assez courant en data science appliquée à l'immobilier. Des plateformes comme Zillow (USA) ou MeilleursAgents (France) utilisent des approches similaires pour estimer les prix de biens.

### 1.2 Métrique principale : RMSE

On a choisi le **RMSE (Root Mean Squared Error)** comme métrique principale pour comparer nos modèles. Pourquoi ?

- Le RMSE est dans la même unité que la variable cible (€/m²), ce qui le rend interprétable : un RMSE de 450 veut dire qu'en moyenne le modèle se trompe de 450 €/m²
- Il pénalise plus les grosses erreurs que les petites (à cause du carré), ce qui est important dans l'immobilier où se tromper de beaucoup sur un bien est plus grave que de se tromper un peu sur plusieurs
- C'est une métrique standard en régression, ce qui permet de comparer avec d'autres travaux

### 1.3 Métriques complémentaires

En plus du RMSE, on a aussi regardé :

- **MAE (Mean Absolute Error)** : erreur moyenne en valeur absolue. Moins sensible aux outliers que le RMSE. Si le RMSE est beaucoup plus grand que la MAE, ça veut dire qu'il y a quelques grosses erreurs qui tirent le RMSE vers le haut.
- **R² (coefficient de détermination)** : proportion de la variance expliquée par le modèle. Un R² de 0.95 signifie que le modèle explique 95% de la variance des prix. C'est plus facile à interpréter que le RMSE car c'est un pourcentage.

On a aussi regardé la **distribution des erreurs** et le **pourcentage de prédictions dans une marge donnée** (par ex. combien de prédictions sont à ±100€/m² du vrai prix).

---

## 2. Données utilisées pour la modélisation

### 2.1 Rappel du preprocessing

Le dataset vient du Rendu 1 : 5,9 millions d'annonces immobilières françaises, nettoyées et preprocessées. Le fichier `df_france_ventes_cleaned.csv` contient les données prêtes pour la modélisation.

### 2.2 Problème de data leakage détecté

En commençant la modélisation, on a confirmé un **problème de data leakage** que l'analyse VIF du Rendu 1 avait commencé à révéler. C'est un point important qu'on veut détailler car ça a eu un gros impact.

Le problème : notre variable cible est `prix_m2_vente`, qui est calculée comme `prix_bien / surface`. Or, `prix_bien` était toujours dans nos features. Ça veut dire que le modèle avait accès à une variable qui contient directement l'information de la cible (il lui suffit de diviser par `surface` pour retrouver la réponse). Pareil pour `mensualiteFinance` qui est calculée à partir de `prix_bien`.

Quand on entraînait avec ces variables, on obtenait des R² > 0.98, ce qui paraissait trop beau. En fait le modèle "trichait" en utilisant `prix_bien`.

**Correction appliquée :** on a retiré `prix_bien`, `mensualiteFinance` et `DEP_SOURCE` (doublon avec DEP) des features. Le R² est descendu à ~0.94, ce qui est plus honnête et reflète la vraie capacité du modèle à prédire les prix.

C'est une leçon importante : il faut toujours vérifier que les features n'ont pas de lien direct avec la cible avant de modéliser.

### 2.3 Échantillonnage

Avec 5,9 millions de lignes, entraîner certains modèles (surtout GridSearchCV) prendrait des heures voire des jours. On a donc travaillé sur un échantillon aléatoire de **100 000 lignes** (tirage avec `random_state=42` pour la reproductibilité).

C'est un compromis : on perd en représentativité statistique mais on gagne beaucoup en temps de calcul. Sur 100k lignes un Random Forest prend quelques minutes, un GridSearchCV une dizaine de minutes. Sur 5,9M ça serait probablement des heures (on a pas testé, mais vu les temps sur 100k on préfère pas imaginer).

Split : 80% train (80 000) / 20% test (20 000).

### 2.4 Variables retenues

Après exclusion des colonnes à data leakage et des identifiants, on a :

- **18 variables numériques** : surface, nb_pieces, etage, balcon, coordonnées GPS, loyers médians, taux de rendement, dpeC, etc.
- **13 variables catégorielles** : typedebien, DEP, dpeL, ges_class, exposition, logement_neuf, etc.

4 variables catégorielles à très haute cardinalité ont été exclues car le OneHotEncoder aurait créé trop de colonnes :

- `INSEE_COM` : 16 364 communes
- `CODE_IRIS` : 27 770 codes IRIS
- `GRD_QUART` : 16 364 quartiers
- `UU2010` : 2 288 unités urbaines

Au total : **31 features** après encodage. On a monté le seuil MAX_CATEGORIES à 110 pour inclure le département `DEP` (101 modalités) qui est une variable importante.

---

## 3. Modèles testés

### 3.1 Pipeline de preprocessing

Pour tous les modèles (sauf CatBoost), on utilise un pipeline sklearn avec un `ColumnTransformer` :

- Variables numériques → `StandardScaler` (centrage-réduction)
- Variables catégorielles → `OneHotEncoder` (encodage one-hot, mode sparse pour la mémoire)

Ce pipeline garantit que le preprocessing est appliqué de la même manière sur train et test, sans fuite d'information.

### 3.2 Modèles baseline (notebook 03)

On a commencé par tester 6 modèles "de base" pour avoir une référence :

#### Régressions linéaires

| Modèle | RMSE (€/m²) | MAE (€/m²) | R² |
| ------ | ----------- | ---------- | --- |
| Régression Linéaire | 808.76 | 582.60 | 0.828 |
| Ridge (α=1.0) | 809.24 | 582.56 | 0.828 |
| Lasso (α=0.01) | 808.67 | 582.24 | 0.828 |

Les trois régressions linéaires donnent des résultats quasi identiques. Le R² de 0.83 est correct mais pas suffisant : en moyenne, le modèle se trompe de plus de 800€/m², ce qui est trop pour un usage pratique.

On remarque que Ridge et Lasso n'apportent rien par rapport à la régression simple. Ça veut dire que la régularisation n'est pas utile ici, probablement parce qu'il n'y a pas de surapprentissage avec les modèles linéaires (ils sont plutôt en sous-apprentissage).

#### Modèles à base d'arbres

| Modèle | RMSE (€/m²) | MAE (€/m²) | R² |
| ------ | ----------- | ---------- | --- |
| **Random Forest** | **459.03** | **189.09** | **0.945** |
| XGBoost | 470.80 | 214.24 | 0.942 |
| CatBoost | 499.18 | 247.99 | 0.934 |

Là c'est un autre monde. Les modèles d'ensemble divisent le RMSE par presque 2 par rapport aux régressions linéaires. Le Random Forest sort en tête avec un R² de 0.945.

**Pourquoi un tel écart ?** Les modèles linéaires supposent une relation linéaire entre features et target. Or le prix immobilier a des relations clairement non-linéaires : l'effet de la localisation n'est pas linéaire (un km de plus vers Paris peut faire varier le prix de 500€/m² ou de 50€/m² selon où on se trouve), l'interaction entre surface et localisation non plus. Les arbres capturent naturellement ces non-linéarités.

**Note sur CatBoost :** On a eu un problème technique avec CatBoost et sklearn 1.8. CatBoost n'est pas compatible avec le `Pipeline` sklearn pour la validation croisée (erreur de compatibilité). Du coup on l'a entraîné séparément, en préprocessant les données manuellement. CatBoost a l'avantage de gérer nativement les variables catégorielles (pas besoin de OneHotEncoder).

### 3.3 Validation croisée

Pour vérifier que les résultats ne sont pas dus au hasard du split train/test, on a fait une **validation croisée 5-fold** sur 50 000 observations (sous-échantillon du train pour des raisons de temps de calcul).

| Modèle | RMSE Moyenne | Écart-type | R² Moyen |
| ------ | ------------ | ---------- | -------- |
| Random Forest | 450.80 | 8.51 | 0.946 |
| XGBoost | 468.21 | 10.96 | 0.942 |
| Ridge | 812.82 | 5.63 | 0.825 |
| Lasso | 813.38 | 6.24 | 0.825 |
| Rég. Linéaire | 813.48 | 5.76 | 0.825 |

Les résultats en CV sont cohérents avec les résultats sur le test set, ce qui est rassurant. Le faible écart-type du RF (8.51) montre que le modèle est stable d'un fold à l'autre.

CatBoost a été exclu de la CV à cause du problème de compatibilité sklearn mentionné plus haut.

---

## 4. Optimisation des hyperparamètres

### 4.1 GridSearchCV sur Random Forest

On a optimisé les hyperparamètres du RF avec GridSearchCV (3-fold CV, sur 30 000 observations pour aller plus vite) :

**Paramètres testés :**

- `n_estimators` : [100, 200]
- `max_depth` : [15, 20, None]
- `min_samples_leaf` : [1, 2, 5]

Soit 2 × 3 × 3 = **18 combinaisons** testées.

**Meilleurs paramètres trouvés :**

- `n_estimators` = 200
- `max_depth` = None (pas de limite)
- `min_samples_leaf` = 1

**Résultat :** RMSE passe de 460.40 à **434.04**, soit une amélioration de **5.7%**. R² monte à **0.9504**.

Le fait que `max_depth=None` soit le meilleur choix suggère que le modèle ne surapprenait pas avec une profondeur limitée à 15. En gros il y a assez de données (80k lignes de train) pour que le RF puisse aller plus en profondeur sans overfitter, ce qui est rassurant.

### 4.2 GridSearchCV sur XGBoost

Même démarche pour XGBoost :

**Paramètres testés :**

- `n_estimators` : [100, 200, 300]
- `max_depth` : [6, 8, 10]
- `learning_rate` : [0.05, 0.1]

Soit 3 × 3 × 2 = **18 combinaisons**.

**Meilleurs paramètres :**

- `n_estimators` = 300
- `max_depth` = 10
- `learning_rate` = 0.05

**Résultat :** RMSE de **438.02**, R² de **0.9495**.

XGBoost optimisé se rapproche beaucoup du RF optimisé. Un learning rate plus petit (0.05 vs 0.1) avec plus d'arbres (300 vs 100) donne de meilleurs résultats, ce qui est classique : le modèle apprend plus lentement mais plus finement.

---

## 5. Modèle avancé : Deep Learning (MLP)

### 5.1 Architecture testée

On a testé un **réseau de neurones MLP** (Multi-Layer Perceptron) via sklearn pour voir si le deep learning apporte quelque chose :

- Architecture : 3 couches cachées (128, 64, 32 neurones)
- Activation : ReLU
- Early stopping activé (pour éviter le surapprentissage)
- Max 200 itérations

### 5.2 Résultat

| Métrique | Valeur |
| -------- | ------ |
| RMSE | 499.56 |
| MAE | 257.22 |
| R² | 0.9343 |

Le MLP fait **moins bien** que les modèles d'arbres. Honnêtement on s'y attendait un peu, c'est un résultat qu'on retrouve souvent dans la littérature et qu'on avait vu en cours aussi : sur des données tabulaires, les méthodes d'ensemble à base d'arbres sont généralement plus performantes que les réseaux de neurones. Le deep learning c'est surtout pour les images, le texte, le son, etc.

De plus, le MLP est beaucoup plus sensible au scaling des données et à l'architecture choisie. On n'a pas fait de grid search sur l'architecture du MLP (nombre de couches, nombre de neurones, learning rate) car ça aurait pris trop de temps, mais il est possible qu'une architecture mieux calibrée fasse un peu mieux. Cela dit, on doute que ça dépasse le RF.

---

## 6. Analyse des erreurs

### 6.1 Statistiques des erreurs

On a analysé en détail les erreurs du meilleur modèle (RF optimisé) :

- **Erreur moyenne** : -3.6 €/m² (quasi nulle, le modèle n'a pas de biais systématique)
- **Erreur médiane** : -0.4 €/m²
- **Écart-type des erreurs** : 434 €/m²

**Prédictions dans une marge acceptable :**

- ±100 €/m² : **72.7%** des prédictions
- ±200 €/m² : **80.2%**
- ±500 €/m² : **89.8%**

Donc pour presque 3 prédictions sur 4, le modèle se trompe de moins de 100€/m². C'est pas mal, mais les 10% de prédictions avec plus de 500€/m² d'erreur sont problématiques.

### 6.2 Erreur par type de bien

| Type | MAE (€/m²) | Nombre |
| ---- | ---------- | ------ |
| Appartement (a) | 67 | 8 196 |
| Appartement neuf (an) | 95 | 300 |
| Maison neuve (mn) | 152 | 292 |
| Maison (m) | 252 | 11 211 |

Le modèle est **beaucoup plus précis sur les appartements** (MAE = 67 €/m²) que sur les maisons (MAE = 252 €/m²). Ça s'explique : les appartements sont plus homogènes (même immeuble = même prix au m² à peu près), alors que les maisons varient beaucoup selon le terrain, l'état, les rénovations, etc. Des informations qu'on n'a pas forcément dans nos données.

### 6.3 Analyse visuelle des erreurs

On a tracé 4 graphiques d'analyse :

1. **Prédictions vs Réalité** : les points s'alignent bien sur la diagonale, surtout pour les prix < 5000€/m². Au-delà, il y a plus de dispersion.

2. **Distribution des erreurs** : distribution à peu près symétrique centrée sur 0, avec des queues un peu longues.

3. **Résidus vs Prédictions** : pas de pattern évident, ce qui est bon signe. Les erreurs ne dépendent pas du niveau de prix prédit.

4. **MAE par tranche de prix** : l'erreur augmente avec le prix. Le modèle se trompe plus sur les biens chers, ce qui est logique car ils sont moins nombreux dans le dataset et plus atypiques.

### 6.4 Ce que l'analyse des erreurs nous a appris

L'analyse des erreurs n'a pas directement amélioré le modèle, mais elle nous a permis de mieux comprendre où il fonctionne bien et où il pèche :

- Il est fiable sur les biens "standards" (appartements, prix < 5000€/m²)
- Il est moins bon sur les maisons et les biens de luxe, qui sont plus hétérogènes
- On pense que c'est surtout un problème de données : on n'a pas d'info sur l'état du bien, les rénovations, la vue, etc.
- Du coup, enrichir les données serait probablement plus efficace que de tester encore d'autres algorithmes

---

## 7. Interprétabilité (SHAP)

### 7.1 Pourquoi SHAP ?

On a utilisé **SHAP (SHapley Additive exPlanations)** pour comprendre quelles variables influencent le plus les prédictions du modèle. SHAP est basé sur la théorie des jeux (valeurs de Shapley) et a l'avantage de donner des explications locales (pourquoi le modèle prédit tel prix pour tel bien) et globales (quelles variables sont les plus importantes en général).

On l'a appliqué sur le meilleur modèle (RF optimisé), avec un échantillon de 500 observations pour des raisons de temps de calcul.

### 7.2 Variables les plus importantes

L'analyse SHAP confirme ce qu'on avait observé dans le Rendu 1 avec les corrélations :

**Top variables (par importance SHAP moyenne) :**

1. **loyer_m2_median_n7** : le loyer médian local est de loin la variable la plus prédictive. C'est logique : là où les loyers sont chers, les prix de vente le sont aussi.

2. **taux_rendement_n7** : le taux de rendement locatif complète l'info du loyer. Un faible rendement = zone chère (Paris), un fort rendement = zone moins chère.

3. **Coordonnées GPS (longitude, latitude)** : la localisation est le facteur clé de l'immobilier. Les coordonnées capturent la "géographie des prix" de manière continue.

4. **DEP** (département) : certains départements (75-Paris, 92-Hauts-de-Seine, 74-Haute-Savoie) ont un fort impact positif sur le prix.

5. **surface** : l'effet taille joue : les petites surfaces ont un prix au m² plus élevé (effet "studio parisien").

### 7.3 Observations intéressantes

Le summary plot SHAP montre des relations non triviales :

- **loyer_m2_median élevé** → impact positif fort sur le prix (logique)
- **longitude négative** (ouest de la France) → impact négatif (l'est/sud-est est plus cher en moyenne, effet Côte d'Azur et Alpes)
- **latitude élevée** → effet mixte : positif pour la région parisienne, négatif pour le nord rural. Le modèle capture la non-linéarité.

Ces résultats sont cohérents avec notre analyse géographique du Rendu 1 et confirment que le modèle a bien "appris" la géographie des prix immobiliers français.

---

## 8. Bilan comparatif

### 8.1 Tableau récapitulatif de tous les modèles

| Modèle | RMSE (€/m²) | R² | Commentaire |
| ------ | ----------- | --- | ----------- |
| Rég. Linéaire | 809 | 0.828 | Baseline, sous-apprentissage |
| Ridge | 809 | 0.828 | Pas d'amélioration vs linéaire |
| Lasso | 809 | 0.828 | Idem |
| CatBoost | 499 | 0.934 | Bon mais un peu en dessous |
| MLP (Deep Learning) | 500 | 0.934 | Pas mieux que les arbres |
| Random Forest (base) | 459 | 0.945 | Très bon, meilleur baseline |
| XGBoost (optimisé) | 438 | 0.950 | Très bon après GridSearch |
| RF (optimisé) | 434 | 0.950 | Meilleur sans enrichissement |
| **RF optimisé + données INSEE** | **397** | **0.958** | **Meilleur modèle final** |

### 8.2 Ce qui a amélioré les performances

**Améliorations significatives :**

- Passer des modèles linéaires aux arbres : **+14 points de R²** (0.83 → 0.94). C'est de loin le plus gros gain.
- GridSearchCV sur le RF : **+0.5 points de R²** (0.944 → 0.950). Gain modeste mais facile à obtenir.
- Inclure le département DEP (en montant MAX_CATEGORIES à 110) : ça a permis d'avoir une feature géographique importante.
- Enrichissement avec données INSEE : **+0.8 point de R²** supplémentaire (0.950 → 0.958). Un gain notable qui confirme l'apport du contexte socio-économique (cf. section 11).

**Ce qui n'a pas amélioré :**

- Régularisation (Ridge, Lasso) : aucun gain, les modèles linéaires sont déjà en sous-apprentissage.
- Deep Learning (MLP) : pas de gain vs les arbres, confirmant que sur des données tabulaires le DL n'est pas forcément meilleur.

### 8.3 Modèle retenu

On retient le **Random Forest optimisé enrichi** (n_estimators=200, max_depth=None, min_samples_leaf=1, + 4 variables INSEE) comme meilleur modèle. Ses avantages :

- Meilleur R² (0.958) et RMSE (397 €/m²)
- Robuste (validation croisée stable, gain confirmé sur 3 folds)
- Interprétable (feature importance + SHAP)
- Le modèle sans enrichissement (R²=0.950, RMSE=434) reste disponible comme fallback si les données externes ne sont pas disponibles pour un bien donné

---

## 9. Difficultés rencontrées

### 9.1 Data leakage

Comme mentionné plus haut, on a failli valider un modèle avec R² > 0.98 sans se rendre compte que `prix_bien` était dans les features. Franchement on était contents au début d'avoir un R² aussi haut, jusqu'à ce qu'on regarde les VIF du Rendu 1 : `prix_bien` avait un VIF de 346 ce qui est énorme. En investiguant on a compris le lien direct avec la cible (prix_m2 = prix_bien / surface...). Leçon apprise : toujours vérifier la source de chaque variable avant de modéliser.

### 9.2 Volumétrie des données

Avec 5,9 millions de lignes, les temps de calcul ont été un vrai frein. Un simple Random Forest sur les données complètes prend très longtemps, et un GridSearchCV serait impraticable. On a dû échantillonner à 100k lignes, ce qui est un compromis. Idéalement, on aurait utilisé un serveur plus puissant ou des techniques comme le calcul distribué.

Pour le GridSearch, on a même réduit à 30k lignes pour que ça tourne en un temps raisonnable (~10-15 minutes par GridSearch au lieu de plusieurs heures).

### 9.3 Variables catégorielles à haute cardinalité

Le OneHotEncoder crée une colonne par modalité. Pour `DEP` (101 départements), ça fait déjà 101 colonnes supplémentaires. On a dû exclure les variables comme `INSEE_COM` (16 364 communes) ou `CODE_IRIS` (27 770 codes) car ça aurait créé des dizaines de milliers de colonnes et fait exploser la mémoire.

C'est dommage car ces variables sont potentiellement très informatives (le prix dépend beaucoup de la commune exacte). Des techniques comme le **target encoding** ou les **embeddings** pourraient les exploiter, mais on ne les a pas implémentées par manque de temps.

### 9.4 Compatibilité CatBoost / sklearn

CatBoost ne fonctionne pas correctement dans un Pipeline sklearn avec la version 1.8 de sklearn. On a dû le gérer séparement avec un preprocessing manuel, et on n'a pas pu l'inclure dans la validation croisée standard. On a passé pas mal de temps à essayer de contourner le problème avant de se résoudre à faire sans.

### 9.5 Temps de calcul SHAP

Le calcul des valeurs SHAP est très lent sur un Random Forest avec beaucoup d'arbres. On a dû se limiter à 500 observations, ce qui est un petit echantillon. Avec plus de temps ou un meilleur GPU on aurait pu avoir des résultats plus représentatifs, mais bon les tendances générales ressortent quand meme.

---

## 10. Conclusion et perspectives

### 10.1 Ce qu'on a atteint

On a construit un modèle capable de prédire le prix au m² avec un R² de 0.958 et une erreur moyenne d'environ 397 €/m² (version enrichie avec données INSEE). Pour le modèle sans enrichissement, on est à R²=0.950 et RMSE=434 €/m². Dans les deux cas, pour environ 73% des biens, la prédiction est à moins de 100 €/m² de la réalité.

L'analyse SHAP a confirmé que les facteurs les plus importants sont le loyer local, le taux de rendement, la localisation géographique et le département. L'ajout des données de revenus communaux vient en 3ème position des features les plus importantes, ce qui montre bien que le contexte socio-économique apporte de l'information au-delà de la simple localisation.

### 10.2 Pistes d'amélioration

Malgré les bons résultats, il reste des marges de progression :

1. **Target encoding** pour les variables à haute cardinalité : permettrait d'exploiter `INSEE_COM` et `CODE_IRIS` sans explosion dimensionnelle. Ces variables sont très informatives mais actuellement exclues.

2. **Augmenter la taille d'entraînement** : on n'utilise que 100k lignes sur 5,9M. Avec plus de puissance de calcul, on pourrait entraîner sur beaucoup plus.

3. **Stacking** : combiner les prédictions de plusieurs modèles (RF + XGBoost + CatBoost) pourrait donner un léger gain.

4. **Modèles géographiques** : entraîner des modèles séparés par région ou par tranche de prix, car un modèle unique a du mal à capturer toute la diversité du marché français.

5. **Données supplémentaires** : transport (gares SNCF), éducation, criminalité, Points d'Intérêt. On a commencé à explorer ces données dans les annexes mais elles n'ont pas encore été intégrées au modèle.

---

## 11. Analyse supplémentaire : enrichissement avec des données externes

En parallèle du travail de modélisation, nous avions collecté des données économiques et démographiques issues de l'INSEE et d'autres sources publiques (dossier `annexes_jordan/`). Nous avons voulu tester si ces données amélioreraient notre modèle.

### 11.1 Données externes testées

Nous avons identifié 4 variables joinables avec notre dataset principal :

| Source | Variable | Clé de jointure | Taux de remplissage |
| ------ | -------- | --------------- | ------------------- |
| INSEE FILO 2021 | Revenu médian par commune | `INSEE_COM` | 99.4% |
| INSEE FILO 2021 | Nombre de ménages par commune | `INSEE_COM` | 99.4% |
| INSEE FILO 2021 | Taux de pauvreté par commune | `INSEE_COM` | 75.6% |
| INSEE | Revenu par département | `DEP` | 99.7% |

### 11.2 Corrélations avec le prix

Les corrélations de Spearman avec `prix_m2_vente` sont encourageantes :

- **revenu_dept** : 0.527 (corrélation la plus forte parmi les nouvelles variables)
- **nb_menages** : 0.473 (les communes avec plus de ménages = zones plus urbaines = plus chères)
- **revenu_median** : 0.466 (revenu des habitants corrélé avec les prix immobiliers)
- **taux_pauvrete** : -0.222 (corrélation négative attendue)

### 11.3 Impact sur le modèle

On a d'abord comparé un Random Forest baseline (mêmes paramètres) avec et sans ces variables :

| Configuration | RMSE (€/m²) | R² |
| ------------- | ----------- | --- |
| RF baseline sans externes | 460.40 | 0.9442 |
| RF baseline avec externes | 415.34 | 0.9546 |
| **Gain** | **+45 €/m² (+9.8%)** | **+0.0104** |

Le gain étant significatif, on a poussé l'analyse en intégrant les données externes au **modèle optimisé** (celui du GridSearch). Les résultats sont détaillés dans le notebook 06.

### 11.4 Intégration au modèle final (notebook 06)

On a repris les meilleurs hyperparamètres du GridSearch (n_estimators=200, max_depth=None, min_samples_leaf=1) et on a ré-entraîné le RF avec les 4 variables INSEE en plus. Le gain se confirme sur le modèle optimisé aussi.

Les nouvelles variables se placent dans le **top 6** des feature importance :

1. loyer_m2_median_n7 : 0.541
2. taux_rendement_n7 : 0.351
3. **revenu_median (commune) : 0.017** ← nouvelle
4. **revenu_dept : 0.015** ← nouvelle
5. longitude : 0.011
6. **nb_menages : 0.009** ← nouvelle

La cross-validation 3-fold confirme que l'amélioration est stable et pas juste un artefact du split.

L'analyse SHAP montre que le **revenu médian communal** a un effet positif clair et progressif : plus le revenu des habitants est élevé, plus le modèle prédit un prix au m² haut. Ça correspond à l'intuition métier.

### 11.5 Conclusion sur l'enrichissement

L'enrichissement avec des données socio-économiques au niveau communal améliore le modèle de manière mesurable, même quand on part d'un modèle déjà optimisé. Le contexte économique local (revenus, pauvreté) apporte une information complémentaire à la localisation GPS et aux loyers médians.

**Limites** : le taux de pauvreté n'est disponible que pour ~26% des communes (secret statistique INSEE pour les petites communes), et les données de revenus datent de 2021 pour des annonces allant jusqu'à 2026. On pourrait aller plus loin avec des données de transport, éducation ou criminalité.

Le modèle enrichi est sauvegardé dans `models/best_model_enriched.pkl`. Les notebooks sont dans `etape_2/05_exploration_aggregation_externes.ipynb` (exploration) et `etape_2/06_integration_donnees_externes_model_final.ipynb` (intégration finale).

---

## 12. Annexes techniques

### 12.1 Description des fichiers

| Fichier | Description |
| ------- | ----------- |
| `etape_2/03_data_modeling_france.ipynb` | Modèles baseline (6 modèles), validation croisée, feature importance |
| `etape_2/04_optimization_advanced_france.ipynb` | GridSearchCV, analyse des erreurs, MLP, SHAP, bilan |
| `etape_2/05_exploration_aggregation_externes.ipynb` | Exploration données externes INSEE, test d'impact |
| `etape_2/06_integration_donnees_externes_model_final.ipynb` | Intégration données externes au modèle optimisé, CV, SHAP, sauvegarde |
| `models/rf_france.pkl` | Random Forest baseline sauvegardé (~150 MB) |
| `models/best_model_optimized.pkl` | RF optimisé sans données externes |
| `models/best_model_enriched.pkl` | RF optimisé + données INSEE (modèle final) |
| `models/feature_info_enriched.pkl` | Métadonnées du modèle enrichi (liste features, métriques) |

### 12.2 Librairies utilisées

- **scikit-learn 1.8** : Pipeline, preprocessing, modèles, GridSearchCV, validation croisée
- **XGBoost** : modèle gradient boosting
- **CatBoost** : modèle gradient boosting avec gestion native des catégorielles
- **SHAP 0.50** : interprétabilité des modèles
- **pandas, numpy** : manipulation de données
- **matplotlib, seaborn** : visualisations

---

*Rapport rédigé dans le cadre de la formation ML Engineer - DataScientest*
