# TP4 – Base de données de maintenance d'un atelier (Python)

Application Python qui stocke et analyse les relevés de capteurs (température, vibration) des machines d'un atelier
industriel. Le même travail est fait de **deux façons** : avec `sqlite3` (SQL écrit à la main) et avec **SQLAlchemy**
(ORM), derrière une interface commune grâce au **patron Dépôt**.

Les données viennent du TP 2 : `donnees/machines.json` (5 machines) et `donnees/releves.csv` (relevés, dont 5 lignes
invalides qui sont rejetées à la lecture).

## Structure du projet

| Fichier | Rôle |
|---|---|
| `base.py` | Partie **sqlite3** : schéma, insertions, requêtes, transactions, classement |
| `modeles.py` | Partie **ORM** : classes `Machine` et `Releve` (SQLAlchemy) |
| `depots.py` | Patron **Dépôt** : classe abstraite `Depot`, `DepotSQL`, `DepotORM` et la fonction `rapport` |
| `lecture.py` | Lecture/validation des fichiers JSON et CSV (fourni, TP 2) |
| `exceptions.py` | Erreurs métier (`MachineInconnue`, `ReleveInvalide`, `FichierInvalide`) |
| `main.py` | Programme principal : importe les données et affiche le rapport |
| `tests/` | 56 tests `pytest` (un fichier par étape du TP) |

## Ce qui a été réalisé, étape par étape

1. **Schéma** : tables `machines`, `releves`, `interventions` avec clés étrangères (activées explicitement, SQLite
   ne le fait pas par défaut) et contraintes `NOT NULL` / `CHECK` (vibration ≥ 0, durée > 0).
2. **Insertion sans injection SQL** : requêtes **paramétrées** (`?`, `:nom`) et `executemany`. La fonction
   `chercher_machine_dangereuse` (fournie) montre ce qu'il ne faut jamais faire. `importer` est « tout ou rien » :
   une seule transaction (`with conn:`).
3. **Requêtes** : moyennes par machine (`GROUP BY`, `AVG`, `ROUND`), alertes (jointure + seuils stricts), relevés
   d'une machine, machines sans relevé (`LEFT JOIN`).
4. **Transaction** : `enregistrer_intervention` met à jour la dernière révision **et** ajoute l'intervention ;
   si l'une des deux échoue, tout est annulé (rollback).
5. **ORM SQLAlchemy** : modèle `Releve`, relation `Machine.releves` dans les deux sens, `DepotORM`.
6. **Patron Dépôt** : `Depot` (classe abstraite) implémentée par `DepotSQL` et `DepotORM` ; `rapport(depot)` ne
   connaît que l'interface, c'est du **polymorphisme**.
7. **Classement** : nombre de relevés en alerte pour *toutes* les machines (même celles à 0), en SQL et en ORM.

Une petite condition d'alerte commune (`CONDITION_ALERTE` dans `base.py`) évite de répéter le même SQL.

## Installation et lancement

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/Mac : source .venv/bin/activate)
pip install -r requirements.txt

python main.py                  # dépôt sqlite3     -> sorties/atelier.db
python main.py --orm            # dépôt SQLAlchemy  -> sorties/atelier_orm.db
python -m pytest                # lance les 56 tests
```

## Exemple de résultat

```
DepotSQL : 14 relevés importés, 5 lignes rejetées, base atelier.db
Moyennes par machine :
  M-01  température  63.6   vibration 3.86
  M-02  température  72.7   vibration 3.73
  M-03  température  49.6   vibration 5.57
  M-04  température  83.9   vibration 3.17
Relevés en alerte : 6
  2026-10-12 09:00  M-02
  ...
```

## Tests

`python -m pytest` → **56 tests réussis**. Les tests du dépôt tournent sur les deux implémentations
(`DepotSQL` et `DepotORM`) pour prouver qu'elles se comportent de la même façon. Toutes les bases de test sont en
mémoire.

## Technologies

Python 3, `sqlite3`, SQLAlchemy ≥ 2.0, pytest.
