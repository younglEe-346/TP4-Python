"""La base de maintenance avec sqlite3 : schéma, insertions, requêtes et transactions."""
import sqlite3

from exceptions import MachineInconnue

FORMAT_DATE = "%Y-%m-%d %H:%M"      # les dates sont rangées en texte : "2026-10-12 08:00"

# --- Étape 1 : le schéma -------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS machines (
    id                TEXT PRIMARY KEY,
    nom               TEXT NOT NULL,
    atelier           TEXT NOT NULL,
    temp_max          REAL NOT NULL,
    vib_max           REAL NOT NULL,
    derniere_revision TEXT
);

CREATE TABLE IF NOT EXISTS releves (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id  TEXT NOT NULL REFERENCES machines(id),
    horodatage  TEXT NOT NULL,
    temperature REAL NOT NULL,
    vibration   REAL NOT NULL CHECK (vibration >= 0)
);

CREATE TABLE IF NOT EXISTS interventions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    date       TEXT NOT NULL,
    technicien TEXT NOT NULL,
    duree_min  INTEGER NOT NULL CHECK (duree_min > 0)
);
"""

# Condition d'alerte : un relevé dépasse (strictement) un seuil de sa machine.
# Utilisée par alertes() et classement() ; m = machines, r = releves.
CONDITION_ALERTE = "r.temperature > m.temp_max OR r.vibration > m.vib_max"


def connecter(chemin=":memory:") -> sqlite3.Connection:
    """Ouvre la base (en mémoire par défaut) et renvoie la connexion.

    Les lignes lues se comportent comme des dictionnaires (sqlite3.Row), et les clés étrangères
    sont vérifiées (SQLite ne le fait pas par défaut).
    """
    conn = sqlite3.connect(chemin)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def creer_schema(conn: sqlite3.Connection) -> None:
    """Crée les tables si elles n'existent pas encore (fourni)."""
    conn.executescript(SCHEMA)


# --- Étape 2 : insérer sans injection ------------------------------------------------------------
def ajouter_machine(conn: sqlite3.Connection, fiche: dict) -> None:
    """Insère une machine à partir de sa fiche JSON (requête paramétrée)."""
    conn.execute(
        "INSERT INTO machines (id, nom, atelier, temp_max, vib_max) "
        "VALUES (:id, :nom, :atelier, :temp_max, :vib_max)",
        fiche,
    )


def ajouter_releves(conn: sqlite3.Connection, releves: list) -> int:
    """Insère les relevés (horodatage en FORMAT_DATE) en un executemany ; renvoie leur nombre."""
    lignes = [(machine, horodatage.strftime(FORMAT_DATE), temperature, vibration)
              for machine, horodatage, temperature, vibration in releves]
    conn.executemany(
        "INSERT INTO releves (machine_id, horodatage, temperature, vibration) VALUES (?, ?, ?, ?)",
        lignes,
    )
    return len(lignes)


def importer(conn: sqlite3.Connection, machines: dict[str, dict], releves: list) -> int:
    """Tout ou rien : machines puis relevés, en une seule transaction. Renvoie le nombre de relevés."""
    with conn:      # une seule transaction : commit si tout va bien, rollback à la moindre erreur
        for fiche in machines.values():
            ajouter_machine(conn, fiche)
        return ajouter_releves(conn, releves)


def chercher_machine(conn: sqlite3.Connection, identifiant: str) -> "sqlite3.Row | None":
    """La ligne de la machine, ou None. Requête paramétrée : aucune injection possible."""
    return conn.execute("SELECT * FROM machines WHERE id = ?", (identifiant,)).fetchone()


def chercher_machine_dangereuse(conn: sqlite3.Connection, identifiant: str) -> list:
    """NE JAMAIS ÉCRIRE ÇA (fourni pour la démonstration) : la valeur est collée dans le texte SQL."""
    return conn.execute(f"SELECT * FROM machines WHERE id = '{identifiant}'").fetchall()


# --- Étape 3 : interroger ------------------------------------------------------------------------
def moyennes(conn: sqlite3.Connection) -> dict[str, tuple[float, float]]:
    """{machine: (température moyenne à 0,1 près, vibration moyenne à 0,01 près)}, par machine."""
    lignes = conn.execute(
        "SELECT machine_id, ROUND(AVG(temperature), 1), ROUND(AVG(vibration), 2) "
        "FROM releves GROUP BY machine_id ORDER BY machine_id"
    )
    return {machine: (temp, vib) for machine, temp, vib in lignes}


def alertes(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """Relevés au-dessus d'un seuil de leur machine : [(machine, horodatage)], par date et machine."""
    lignes = conn.execute(
        "SELECT r.machine_id, r.horodatage FROM releves r JOIN machines m ON m.id = r.machine_id "
        f"WHERE {CONDITION_ALERTE} ORDER BY r.horodatage, r.machine_id"
    )
    return [(machine, horodatage) for machine, horodatage in lignes]


def releves_de(conn: sqlite3.Connection, machine_id: str) -> list[tuple[str, float, float]]:
    """Les relevés d'une machine, du plus ancien au plus récent : [(horodatage, temp., vibration)]."""
    lignes = conn.execute(
        "SELECT horodatage, temperature, vibration FROM releves WHERE machine_id = ? ORDER BY horodatage",
        (machine_id,),
    )
    return [tuple(ligne) for ligne in lignes]


def machines_silencieuses(conn: sqlite3.Connection) -> list[str]:
    """Les machines sans aucun relevé, triées."""
    lignes = conn.execute(
        "SELECT m.id FROM machines m LEFT JOIN releves r ON r.machine_id = m.id "
        "WHERE r.id IS NULL ORDER BY m.id"
    )
    return [ligne[0] for ligne in lignes]


# --- Étape 4 : une transaction -------------------------------------------------------------------
def enregistrer_intervention(conn: sqlite3.Connection, machine_id: str, date: str, technicien: str,
                             duree_min: int) -> int:
    """Tout ou rien : met à jour la dernière révision de la machine ET ajoute l'intervention.

    MachineInconnue si la machine n'existe pas. Si l'insertion échoue (durée nulle ou négative :
    sqlite3.IntegrityError), la mise à jour est annulée. Renvoie l'identifiant de l'intervention.
    """
    with conn:      # si l'INSERT échoue (durée <= 0), l'UPDATE est annulé aussi
        curseur = conn.execute("UPDATE machines SET derniere_revision = ? WHERE id = ?", (date, machine_id))
        if curseur.rowcount == 0:      # aucune ligne modifiée
            raise MachineInconnue(machine_id)
        curseur = conn.execute(
            "INSERT INTO interventions (machine_id, date, technicien, duree_min) VALUES (?, ?, ?, ?)",
            (machine_id, date, technicien, duree_min),
        )
    return curseur.lastrowid


# --- Étape 7 : le classement ---------------------------------------------------------------------
def classement(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """[(machine, nombre de relevés en alerte)] pour TOUTES les machines, la plus alertée d'abord,
    à égalité par identifiant."""
    lignes = conn.execute(
        "SELECT m.id, COUNT(r.id) AS nb FROM machines m "
        f"LEFT JOIN releves r ON r.machine_id = m.id AND ({CONDITION_ALERTE}) "
        "GROUP BY m.id ORDER BY nb DESC, m.id"
    )
    return [(machine, nb) for machine, nb in lignes]
