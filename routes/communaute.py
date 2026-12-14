from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database import get_db

communaute_bp = Blueprint('communaute', __name__)

@communaute_bp.route('/communaute')
def communaute():
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))
        
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT v.*, 
        (SELECT AVG(ev.note) FROM evaluation ev WHERE ev.vin_id = v.id) as moyenne,
        (SELECT COUNT(ev.id) FROM evaluation ev WHERE ev.vin_id = v.id) as nb_evas,
        (SELECT COUNT(b.id) FROM bouteille b WHERE b.vin_id = v.id AND b.statut = 'archive') as nb_archives
        FROM vin_ref v
    """)
    vins = cursor.fetchall()
    
    evaluations_dict = {}
    for vin in vins:
        cursor.execute("""
            SELECT ev.*, u.username FROM evaluation ev 
            JOIN utilisateur u ON ev.auteur_id = u.id 
            WHERE ev.vin_id = ?
        """, (vin['id'],))
        evaluations_dict[vin['id']] = cursor.fetchall()
        
    conn.close()
    return render_template('communaute.html', vins=vins, evaluations_dict=evaluations_dict)

@communaute_bp.route('/vin/evaluer/<int:vin_id>', methods=['POST'])
def evaluer_vin_communaute(vin_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))

    note = request.form.get('note', type=int)
    commentaire = request.form.get('commentaire', '').strip()

    if note is None or not (0 <= note <= 20):
        flash("La note doit être un entier compris entre 0 et 20.", "danger")
        return redirect(url_for('communaute.communaute'))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM vin_ref WHERE id = ?", (vin_id,))
    if not cursor.fetchone():
        flash("Référence de vin introuvable.", "danger")
        conn.close()
        return redirect(url_for('communaute.communaute'))

    cursor.execute("SELECT COUNT(id) as nb FROM bouteille WHERE vin_id = ? AND statut = 'archive'", (vin_id,))
    if cursor.fetchone()['nb'] == 0:
        flash("Action refusée : ce vin n'a encore jamais été dégusté et archivé.", "danger")
        conn.close()
        return redirect(url_for('communaute.communaute'))

    cursor.execute("""
        INSERT INTO evaluation (note, commentaire, auteur_id, vin_id, bouteille_id)
        VALUES (?, ?, ?, ?, NULL)
    """, (note, commentaire, session['user_id'], vin_id))

    conn.commit()
    conn.close()
    flash("Votre avis a été publié dans la communauté.", "success")
    return redirect(url_for('communaute.communaute'))

@communaute_bp.route('/evaluation/supprimer/<int:eval_id>', methods=['POST'])
def supprimer_evaluation(eval_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.index'))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM evaluation WHERE id = ? AND auteur_id = ?", (eval_id, session['user_id']))
    
    if cursor.rowcount > 0:
        flash("Avis supprimé avec succès.", "success")
    else:
        flash("Action non autorisée ou avis inexistant.", "danger")

    conn.commit()
    conn.close()
    return redirect(url_for('communaute.communaute'))