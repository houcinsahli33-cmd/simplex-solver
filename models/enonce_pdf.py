"""Export d'un énoncé seul, sans calcul ni correction."""
from io import BytesIO
from matplotlib import rc_context
from matplotlib.backends.backend_pdf import PdfPages
from models.rapport_academique import Rapport, eq, nom, num, signe, PURPLE

class Enonce(Rapport):
    def txt(self,x,y,text,*args,**kwargs):
        text={'COMPTE RENDU DE PROGRAMMATION LINÉAIRE':'TRAVAUX DIRIGÉS — PROGRAMMATION LINÉAIRE',
              'Simplex Solver  |  Rapport de résolution':'Simplex Solver  |  Énoncé de l’exercice'}.get(text,text)
        return super().txt(x,y,text,*args,**kwargs)

def generer_enonce(C,A,b,signes,sens,titre,description):
    noms=[f'x{i+1}' for i in range(len(C))]
    buf=BytesIO()
    with rc_context({'pdf.fonttype':42}), PdfPages(buf,metadata={'Title':'Simplex Solver - Énoncé','Author':'Simplex Solver'}) as pdf:
        q=Enonce(pdf);q.new('Énoncé du problème')
        q.para(titre,15,bold=True)
        if description:q.para(description,11)
        q.heading('1. Fonction objectif')
        q.para(('Maximiser' if sens=='MAX' else 'Minimiser')+' Z = '+eq(C,noms),12,PURPLE,True)
        q.heading('2. Contraintes')
        for i,(a,s,v) in enumerate(zip(A,signes,b),1):q.para(f'{nom("C"+str(i))} : {eq(a,noms)} {signe(s)} {num(v)}',11,indent=10)
        q.para(', '.join(map(nom,noms))+' ≥ 0',11,indent=10)
        q.heading('3. Travail demandé')
        for text in ('1. Mettre le modèle en forme standard et identifier les variables introduites.', '2. Choisir une méthode de résolution appropriée et justifier ce choix.', '3. Construire les tableaux successifs et détailler les pivots.', '4. Déterminer la solution optimale ou le cas particulier, puis justifier le résultat.'):
            q.para(text)
        if len(C)==2:q.para('5. Représenter les contraintes et interpréter graphiquement le résultat.')
        q.flush()
    buf.seek(0)
    return buf
