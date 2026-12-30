# Tableau de bord – Enseignement supérieur et formation technique au Togo

Fusion des deux tableaux de bord du projet, sur une seule page : en plein écran (F11), elle occupe exactement l'écran.
Projet **autonome** : le code et les données nécessaires sont dans ce dossier, il se déploie seul.

## Contenu de la page

- **KPI** : ensemble des étudiants · étudiants des universités publiques · étudiants par enseignant · universités publiques · établissements techniques
- **Tableau** : universités publiques, établissements d'enseignement supérieur et établissements de formation technique, par région (par préfecture si une région est choisie)
- **Graphiques** : thèmes Offre, Bâti (formation technique), Étudiants et Budget (données nationales)
- **Carte** : établissements techniques à leur position GPS, filtre selon leur état, et universités publiques à Lomé et à Kara

## Lancer en local
```powershell
pip install -r requirements.txt
streamlit run app.py --server.port 8503
```
Ou double-clic sur `lancer.bat` (environnement conda `dkc`).

## Règles de calcul

- **État d'un établissement technique** (colonne `activite_statut`) : « construit et utilisé » = en service ; « en construction », « inachevé » ou « fermé »
  = pas en service ; « autre » ou sans réponse = non précisé. Ce filtre n'agit que sur la carte, où les établissements à l'état non précisé n'ont ni filtre ni point.
  Le graphique des états est calculé sur les seuls établissements dont l'état est connu.
- **Étudiants des universités publiques** : valeur dérivée = étudiants du supérieur × part des universités publiques (étudiants pour 100 000 habitants).
- **Établissement d'enseignement supérieur** : universités privées, écoles et instituts, publics ou privés (fichier 2018). Les universités publiques sont comptées à part.
- **Femmes et filières S&T** : tous les étudiants du pays, la source ne les détaille pas pour les seules universités publiques.

## Réglages

Seuil d'alerte du ratio étudiants par enseignant (30, maximum de la norme UNESCO pour l'Afrique) : `SEUIL_RATIO` en haut de `app.py`. Défilement des thèmes : `PERIOD`, `PAUSE`, `PAUSE_DETAILS` dans `ui.py`.

## Déployer

Streamlit Community Cloud : publier ce dossier, fichier principal `app.py`. Docker :
```bash
docker build -t dashboard-fusionne .
docker run -p 8503:8501 dashboard-fusionne
```
