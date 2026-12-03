# TP 4 : Base de données de maintenance d'un atelier

| Information | Détail |
|---|---|
| Auteur | Soulaimane Lbah |
| Établissement | ENSAM Casablanca |
| Module | Programmation Avancée, partie Python |
| Année universitaire | 2026-2027 |

## 1. Présentation

Les relevés des machines sont stockés dans SQLite, avec deux implémentations (`sqlite3` et SQLAlchemy) derrière une même interface : le patron Dépôt.

## 2. Structure du projet

| Fichier | Rôle |
|---|---|
| `base.py` | schéma, requêtes et transactions `sqlite3` |
| `modeles.py` | modèles SQLAlchemy |
| `depots.py` | `Depot`, `DepotSQL`, `DepotORM`, rapport |
| `lecture.py`, `exceptions.py`, `main.py` | fournis avec le kit |
| `donnees/`, `tests/` | données et tests pytest |

## 3. Fonctionnalités

| Fonctionnalité | Description |
|---|---|
| Schéma | trois tables liées par des clés étrangères |
| Insertion | requêtes paramétrées, tout ou rien |
| Analyse | moyennes, alertes, machines silencieuses |
| Intervention | transaction sur deux écritures |
| Classement | nombre d'alertes par machine |

## 4. Installation

Python 3.10 ou plus récent.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
python -m pip install -r requirements.txt
```

## 5. Utilisation

```bash
python main.py          # sqlite3     -> sorties/atelier.db
python main.py --orm    # SQLAlchemy  -> sorties/atelier_orm.db
```

## 6. Tests

```bash
python -m pytest
```

Résultat : 56 tests réussis.

## 7. Notions mises en œuvre

| Notion | Où dans le projet |
|---|---|
| Requêtes paramétrées | `base.py` |
| Jointures et agrégats | `moyennes`, `classement` |
| Transactions | `importer`, `enregistrer_intervention` |
| ORM | `modeles.py`, `DepotORM` |
| Classe abstraite et polymorphisme | `Depot`, `rapport` |

## 8. Limites connues

- Le modèle ORM `Intervention` (bonus) n'est pas réalisé.
- La base est recréée à chaque lancement de `main.py`.
