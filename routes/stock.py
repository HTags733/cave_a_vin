from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import datetime
from database import get_db

stock_bp = Blueprint('stock', __name__)

@stock_bp.route('/catalog')
def catalog():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM vin_ref")
    vins = cursor.fetchall()

    cursor.execute("SELECT id FROM cave WHERE utilisateur_id = ?", (session['user_id'],))
    cave = cursor.fetchone()
    etageres = []
    if cave:
        cursor.execute("SELECT * FROM etagere WHERE cave_id = ?", (cave['id'],))
        etageres = cursor.fetchall()
        
    conn.close()
    return render_template('catalog.html', vins=vins, etageres=etageres)

@stock_bp.route('/vin/add', methods=['POST'])
def add_vin_and_bouteilles():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    domaine = request.form['domaine'].strip()
    nom = request.form['nom'].strip()
    type_vin = request.form['type']
    millesime = int(request.form['millesime'])
    region = request.form['region'].strip()
    description = request.form['description'].strip()
    
    etagere_id = int(request.form['etagere_id'])
    quantite = int(request.form['quantite'])
    prix_achat = float(request.form['prix_achat'])
    
    if quantite <= 0 or prix_achat < 0:
        flash("Quantité et prix invalides.", "danger")
        return redirect(url_for('stock.catalog'))
        
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT capacite, (SELECT COUNT(*) FROM bouteille WHERE etagere_id = ? AND statut = 'stock') as occup 
        FROM etagere WHERE id = ?
    """, (etagere_id, etagere_id))
    etot = cursor.fetchone()
    if not etot or (etot['occup'] + quantite > etot['capacite']):
        flash("Capacité de l'étagère insuffisante pour cet ajout !", "danger")
        conn.close()
        return redirect(url_for('stock.catalog'))

    cursor.execute("""
        SELECT id FROM vin_ref WHERE domaine = ? AND nom = ? AND type = ? AND millesime = ? AND region = ?
    """, (domaine, nom, type_vin, millesime, region))
    vin = cursor.fetchone()
    
    if vin:
        vin_id = vin['id']
    else:
        cursor.execute("""
            INSERT INTO vin_ref (domaine, nom, type, millesime, region, description) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (domaine, nom, type_vin, millesime, region, description))
        vin_id = cursor.lastrowid

    date_auj = datetime.date.today().isoformat()
    for _ in range(quantite):
        cursor.execute("""
            INSERT INTO bouteille (vin_id, etagere_id, prix_achat, date_ajout, statut) 
            VALUES (?, ?, ?, ?, 'stock')
        """, (vin_id, etagere_id, prix_achat, date_auj))
        
    conn.commit()
    conn.close()
    flash(f"{quantite} bouteille(s) ajoutée(s) avec succès.", "success")
    return redirect(url_for('stock.catalog'))

@stock_bp.route('/stock')
def stock():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM cave WHERE utilisateur_id = ?", (session['user_id'],))
    cave = cursor.fetchone()
    
    bouteilles = []
    etageres = []
    if cave:
        cursor.execute("SELECT * FROM etagere WHERE cave_id = ?", (cave['id'],))
        etageres = cursor.fetchall()
        
        cursor.execute("""
            SELECT 
                MIN(b.id) as id, v.id as vin_id, v.domaine, v.nom, v.type, v.millesime, v.region, AVG(b.prix_achat) as prix_achat, 
                MAX(b.date_ajout) as date_ajout, e.nom as etagere_nom, e.id as etagere_id, COUNT(b.id) as quantite
            FROM bouteille b 
            JOIN vin_ref v ON b.vin_id = v.id 
            JOIN etagere e ON b.etagere_id = e.id 
            WHERE e.cave_id = ? AND b.statut = 'stock'
            GROUP BY v.id, e.id
            ORDER BY v.domaine, v.nom, v.millesime
        """, (cave['id'],))
        bouteilles = cursor.fetchall()
        
    conn.close()
    return render_template('stock.html', bouteilles=bouteilles, etageres=etageres)

@stock_bp.route('/bouteille/deplacer/<int:bouteille_id>', methods=['POST'])
def deplacer_bouteille(bouteille_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    nouvelle_etagere_id = int(request.form['nouvelle_etagere_id'])
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT capacite, (SELECT COUNT(*) FROM bouteille WHERE etagere_id = ? AND statut = 'stock') as occup 
        FROM etagere WHERE id = ?
    """, (nouvelle_etagere_id, nouvelle_etagere_id))
    etot = cursor.fetchone()
    
    if not etot or (etot['occup'] + 1 > etot['capacite']):
        flash("Déplacement refusé : capacité de l'étagère de destination atteinte.", "danger")
    else:
        cursor.execute("UPDATE bouteille SET etagere_id = ? WHERE id = ?", (nouvelle_etagere_id, bouteille_id))
        conn.commit()
        flash("Bouteille déplacée avec succès.", "success")
        
    conn.close()
    return redirect(url_for('stock.stock'))

@stock_bp.route('/bouteille/retirer/<int:bouteille_id>', methods=['POST'])
def retirer_bouteille(bouteille_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bouteille WHERE id = ? AND statut = 'stock'", (bouteille_id,))
    conn.commit()
    conn.close()
    flash("Bouteille retirée définitivement de l'inventaire.", "success")
    return redirect(url_for('stock.stock'))

@stock_bp.route('/bouteille/archiver/<int:bouteille_id>', methods=['POST'])
def archiver_bouteille(bouteille_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    note = int(request.form['note'])
    commentaire = request.form['commentaire'].strip()
    
    if not (0 <= note <= 20):
        flash("La note doit être comprise entre 0 et 20.", "danger")
        return redirect(url_for('stock.stock'))
        
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT b.vin_id FROM bouteille b 
        JOIN etagere e ON b.etagere_id = e.id 
        JOIN cave c ON e.cave_id = c.id 
        WHERE b.id = ? AND c.utilisateur_id = ? AND b.statut = 'stock'
    """, (bouteille_id, session['user_id']))
    b = cursor.fetchone()
    
    if not b:
        flash("Action non autorisée ou bouteille déjà archivée.", "danger")
    else:
        vin_id = b['vin_id']
        cursor.execute("UPDATE bouteille SET statut = 'archive' WHERE id = ?", (bouteille_id,))
        cursor.execute("""
            INSERT INTO evaluation (note, commentaire, auteur_id, vin_id, bouteille_id) 
            VALUES (?, ?, ?, ?, ?)
        """, (note, commentaire, session['user_id'], vin_id, bouteille_id))
        conn.commit()
        flash("Bouteille archivée et évaluation enregistrée avec succès.", "success")
        
    conn.close()
    return redirect(url_for('stock.stock'))

@stock_bp.route('/historique')
def historique():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.id, v.domaine, v.nom, v.millesime, ev.note, ev.commentaire, ev.id as eval_id
        FROM bouteille b
        JOIN vin_ref v ON b.vin_id = v.id
        JOIN evaluation ev ON ev.bouteille_id = b.id
        JOIN etagere e ON b.etagere_id = e.id
        WHERE e.cave_id = (SELECT id FROM cave WHERE utilisateur_id = ?) AND b.statut = 'archive'
    """, (session['user_id'],))
    archives = cursor.fetchall()
    conn.close()
    return render_template('historique.html', archives=archives)