from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database import get_db

cave_bp = Blueprint('cave', __name__)

@cave_bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM cave WHERE utilisateur_id = ?", (user_id,))
    cave = cursor.fetchone()
    cave_id = cave['id'] if cave else None
    
    etageres = []
    nb_bouteilles = 0
    nb_references = 0
    valeur_stock = 0.0
    capacite_totale = 0
    
    if cave_id:
        cursor.execute("""
            SELECT e.*, 
            (SELECT COUNT(*) FROM bouteille b WHERE b.etagere_id = e.id AND b.statut = 'stock') as occupation 
            FROM etagere e WHERE e.cave_id = ?
        """, (cave_id,))
        etageres = cursor.fetchall()
        
        for etag in etageres:
            capacite_totale += etag['capacite']
            
        cursor.execute("""
            SELECT COUNT(b.id) as nb, COUNT(DISTINCT b.vin_id) as refs, SUM(b.prix_achat) as total 
            FROM bouteille b JOIN etagere e ON b.etagere_id = e.id 
            WHERE e.cave_id = ? AND b.statut = 'stock'
        """, (cave_id,))
        res = cursor.fetchone()
        if res and res['nb']:
            nb_bouteilles = res['nb']
            nb_references = res['refs']
            valeur_stock = res['total'] if res['total'] else 0.0

    occupation_globale = (nb_bouteilles / capacite_totale * 100) if capacite_totale > 0 else 0
    conn.close()
    
    return render_template('dashboard.html', 
                           etageres=etageres, 
                           nb_bouteilles=nb_bouteilles,
                           nb_references=nb_references,
                           valeur_stock=valeur_stock,
                           capacite_totale=capacite_totale,
                           occupation_globale=round(occupation_globale, 1))

@cave_bp.route('/etagere/add', methods=['POST'])
def add_etagere():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
    
    nom = request.form['nom'].strip()
    capacite = int(request.form['capacite'])
    
    if capacite <= 0 or not nom:
        flash("La capacité doit être strictement positive et le nom requis.", "danger")
        return redirect(url_for('cave.dashboard'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM cave WHERE utilisateur_id = ?", (session['user_id'],))
    cave_id = cursor.fetchone()['id']
    
    cursor.execute("SELECT id FROM etagere WHERE cave_id = ? AND nom = ?", (cave_id, nom))
    if cursor.fetchone():
        flash("Une étagère avec ce nom existe déjà dans votre cave.", "danger")
        conn.close()
        return redirect(url_for('cave.dashboard'))
        
    cursor.execute("INSERT INTO etagere (nom, capacite, cave_id) VALUES (?, ?, ?)", (nom, capacite, cave_id))
    conn.commit()
    conn.close()
    flash("Étagère ajoutée avec succès.", "success")
    return redirect(url_for('cave.dashboard'))

@cave_bp.route('/etagere/delete/<int:etagere_id>', methods=['POST'])
def delete_etagere(etagere_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as nb FROM bouteille WHERE etagere_id = ? AND statut = 'stock'", (etagere_id,))
    
    if cursor.fetchone()['nb'] > 0:
        flash("Impossible de supprimer une étagère non vide.", "danger")
    else:
        cursor.execute("DELETE FROM etagere WHERE id = ?", (etagere_id,))
        conn.commit()
        flash("Étagère supprimée.", "success")
        
    conn.close()
    return redirect(url_for('cave.dashboard'))