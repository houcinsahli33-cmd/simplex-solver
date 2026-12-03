"""Translate display text only; keep numerical data and artist labels intact."""
from matplotlib.text import Text
LABELS = {
    'Grand M : objectif final':'Big M: final objective',
    'Grand M (sans artificielle)':'Big M (no artificial variable)',
    'Phase II (phase I inutile)':'Phase II (phase I unnecessary)',
    'Optimum :':'Optimum:',
    'Représentation graphique':'Graphical representation',
    'Domaine admissible (fenetre limitee)':'Feasible region (limited window)',
    'Domaine admissible (segment visible)':'Feasible region (visible segment)',
    'Domaine admissible visible':'Visible feasible region',
    'Domaine admissible':'Feasible region',
    'Point admissible visible':'Visible feasible point',
    'Droite objectif optimale':'Optimal objective line',
    'Solution optimale':'Optimal solution',
    'Autre optimum':'Alternative optimum',
    'Direction non bornee':'Unbounded direction',
    'Tableaux successifs':'Successive tableaux',
    'Objectif original C · x':'Original objective C · x',
    'C · x de la base':'C · x at the current basis',
    'Évolution de la valeur objectif':'Evolution of the objective value',
    'Evolution de la valeur objectif':'Evolution of the objective value',
    'Historique non disponible':'History unavailable',
    'Nettoyage':'Cleanup', 'Grand M':'Big M', 'Classique':'Classical simplex',
    ' (constante)':' (constant)',
}
def traduire_figure(fig):
    for artist in fig.findobj(match=Text):
        text=artist.get_text()
        for fr,en in LABELS.items():
            text=text.replace(fr,en)
        if text != artist.get_text():artist.set_text(text)
