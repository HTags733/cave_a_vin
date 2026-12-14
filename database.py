import os
import sqlite3

DB_NAME = 'macave.db'

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DB_NAME):
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE utilisateur (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE cave (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                utilisateur_id INTEGER UNIQUE NOT NULL,
                FOREIGN KEY(utilisateur_id) REFERENCES utilisateur(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE etagere (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                capacite INTEGER NOT NULL,
                cave_id INTEGER NOT NULL,
                FOREIGN KEY(cave_id) REFERENCES cave(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE vin_ref (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domaine TEXT NOT NULL,
                nom TEXT NOT NULL,
                type TEXT NOT NULL,
                millesime INTEGER NOT NULL,
                region TEXT NOT NULL,
                description TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE bouteille (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vin_id INTEGER NOT NULL,
                etagere_id INTEGER NOT NULL,
                prix_achat REAL NOT NULL,
                date_ajout TEXT NOT NULL,
                statut TEXT NOT NULL,
                FOREIGN KEY(vin_id) REFERENCES vin_ref(id),
                FOREIGN KEY(etagere_id) REFERENCES etagere(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE evaluation (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note INTEGER NOT NULL,
                commentaire TEXT,
                auteur_id INTEGER NOT NULL,
                vin_id INTEGER NOT NULL,
                bouteille_id INTEGER,
                FOREIGN KEY(auteur_id) REFERENCES utilisateur(id),
                FOREIGN KEY(vin_id) REFERENCES vin_ref(id),
                FOREIGN KEY(bouteille_id) REFERENCES bouteille(id)
            )
        ''')
        
        conn.commit()
        conn.close()