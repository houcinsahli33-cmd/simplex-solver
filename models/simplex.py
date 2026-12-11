"""Simplex Solver : moteur NumPy, terminal et graphiques Matplotlib.
Variables de decision non negatives. Grand M symbolique, sans constante M arbitraire.
L'import du module ne lance ni saisie ni fenetre (preparation MVC).
"""
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
import numpy as np

EPS = 1e-9
MAX_ITER = 1000

@dataclass
class Etape:
    phase: str
    tableau: np.ndarray
    base: tuple
    noms: tuple
    entrante: int | None = None
    sortante: int | None = None
    pivot: float | None = None
    rapports: np.ndarray | None = None
    objectifs: tuple = ()
    note: str = ""

@dataclass
class Resultat:
    statut: str
    methode: str
    type_optimisation: str
    x: np.ndarray | None = None
    z: float | None = None
    ecarts: np.ndarray | None = None
    base: tuple = ()
    historique: list = field(default_factory=list)
    degenerescence: bool = False
    solutions_multiples: bool | None = None
    autre_solution: np.ndarray | None = None
    rayon: np.ndarray | None = None
    point_admissible: np.ndarray | None = None
    contraintes_redondantes: int = 0
    message: str = ""
    pivots: int = 0


def _donnees(C, A, b, signes, type_optimisation, methode):
    C, A, b = (np.asarray(v, dtype=float) for v in (C, A, b))
    sens = str(type_optimisation).strip().upper()
    methode = str(methode).strip().lower()
    signes = tuple(str(s).strip().replace('≤', '<=').replace('≥', '>=') for s in signes)
    if C.ndim != 1 or b.ndim != 1 or A.ndim != 2 or A.shape != (len(b), len(C)) or not len(C):
        raise ValueError('Dimensions incompatibles : A (m,n), C (n,), b (m,).')
    if len(signes) != len(b) or any(s not in ('<=', '>=', '=') for s in signes):
        raise ValueError('Signes autorises : <=, >=, =.')
    if not all(np.isfinite(v).all() for v in (C, A, b)):
        raise ValueError('Les coefficients doivent etre finis.')
    if sens not in ('MAX', 'MIN') or methode not in ('auto', 'classique', 'grand_m', 'deux_phases'):
        raise ValueError('Type ou methode inconnu.')
    return C.copy(), A.copy(), b.copy(), signes, sens, methode


def forme_standard(A, b, signes):
    """Normalise b, ajoute ecarts/surplus et artificielles ; conserve la base."""
    A, b = A.copy(), b.copy()
    signes = list(signes)
    m, n = A.shape
    for i in range(m):
        if b[i] < 0:
            A[i] *= -1
            b[i] *= -1
            signes[i] = {'<=': '>=', '>=': '<=', '=': '='}[signes[i]]
    noms = [f'x{j+1}' for j in range(n)]
    colonnes = [A[:, j].copy() for j in range(n)]
    base = [-1] * m
    artificielles = []
    for i, signe in enumerate(signes):
        if signe != '=':
            v = np.zeros(m)
            v[i] = 1 if signe == '<=' else -1
            j = len(noms)
            noms.append(('s' if signe == '<=' else 'e') + str(i+1))
            colonnes.append(v)
            if signe == '<=':
                base[i] = j
    for i, signe in enumerate(signes):
        if signe != '<=':
            v = np.zeros(m)
            v[i] = 1
            base[i] = len(noms)
            artificielles.append(len(noms))
            noms.append(f'a{i+1}')
            colonnes.append(v)
    T = np.column_stack(colonnes + [b])
    return T, base, noms, artificielles


def _ligne_objectif(T, base, cout):
    Z = np.r_[-cout, 0.0]
    for i, j in enumerate(base):
        Z += cout[j] * T[i]
    return Z


def _avec_objectifs(T, base, *couts):
    return np.vstack([T] + [_ligne_objectif(T, base, c) for c in couts])


def _pivot(T, ligne, colonne):
    p = T[ligne, colonne]
    T[ligne] = T[ligne] / p
    # V32 : meme elimination de Gauss-Jordan, vectorisee.
    facteurs = T[:, colonne].copy()
    facteurs[ligne] = 0.0
    T -= facteurs[:, None] * T[ligne].copy()[None, :]
    # Fixe les valeurs exactes de la colonne pivot, sans arrondir tout le tableau.
    T[:, colonne] = 0.0
    T[ligne, colonne] = 1.0


def _enregistrer(R, T, base, noms, phase, objectifs=(), garder=True, **kw):
    if garder:
        R.historique.append(Etape(phase, T.copy(), tuple(base), tuple(noms), objectifs=tuple(objectifs), **kw))


def _simplexe(T, base, noms, R, phase, objectifs, eps, limite, garder):
    """Dantzig : cout reduit le plus negatif (objectif interne maximisé).
    Grand M : comparaison lexicographique (coefficient de M, constante).
    Si une base se repete, Bland prend le relais jusqu'a la fin de la phase.
    """
    m = len(base)
    bases_vues = set()
    bland = False
    while True:
        if not np.isfinite(T).all() or np.any(T[:m, -1] < -eps):
            return 'erreur_numerique', None
        if np.any(np.abs(T[:m, -1]) <= eps):
            R.degenerescence = True
        # Une meme base (meme ensemble de colonnes) indique un risque de cycle.
        signature = tuple(sorted(base))
        if signature in bases_vues:
            bland = True
        bases_vues.add(signature)

        # Les lignes objectif sont Zj-Cj pour F=Z (MAX) ou F=-Z (MIN).
        # En Grand M, la premiere composante non nulle determine le signe.
        # Une composante proche de zero est neutralisee selon epsilon.
        couts_reduits = {}
        base_set = set(base)
        for j in range(len(noms)):
            if j not in base_set:
                cle = tuple(0.0 if abs(v) <= eps else float(v) for v in T[m:, j])
                premier = next((v for v in cle if v != 0.0), 0.0)
                if premier < 0:
                    couts_reduits[j] = cle
        entrante = None
        if couts_reduits:
            if bland:
                # Bland: plus petit indice de toutes les colonnes ameliorantes.
                entrante = min(couts_reduits)
            else:
                # Dantzig: coefficient le plus negatif, puis indice en cas d'egalite.
                entrante = min(couts_reduits, key=lambda j: (couts_reduits[j], j))
        if entrante is None:
            _enregistrer(R,T,base,noms,phase,objectifs,garder,note='Tableau optimal de cette phase')
            return 'optimal', None
        if R.pivots >= limite:
            _enregistrer(R,T,base,noms,phase,objectifs,garder,note='Limite de pivots')
            return 'limite_iterations', None
        colonne = T[:m, entrante]
        b = T[:m, -1]
        admissibles = np.flatnonzero(colonne > 0)
        rapports = np.full(m, np.inf)
        if not len(admissibles):
            _enregistrer(R,T,base,noms,phase,objectifs,garder,entrante=entrante,rapports=rapports,note='Aucun coefficient positif')
            rayon = np.zeros(len(noms)); rayon[entrante] = 1
            for i, j in enumerate(base):
                rayon[j] = -colonne[i]
            return 'non_borne', rayon
        with np.errstate(over='ignore', divide='ignore', invalid='ignore'):
            rapports[admissibles] = np.maximum(b[admissibles], 0) / colonne[admissibles]
        minimum = np.min(rapports)
        if not np.isfinite(minimum):
            return 'erreur_numerique', None
        # Egalites a la precision machine, pas une large tolerance absolue.
        tol_ratio = 16 * np.finfo(float).eps * max(abs(minimum), np.finfo(float).tiny)
        candidats = [int(i) for i in admissibles if abs(rapports[i]-minimum) <= tol_ratio]
        sortante = min(candidats, key=lambda i: base[i])
        p = float(T[sortante, entrante])
        if p <= eps:
            _enregistrer(R,T,base,noms,phase,objectifs,garder,entrante=entrante,sortante=sortante,pivot=p,rapports=rapports,note='Pivot trop petit pour la tolerance')
            return 'erreur_numerique', None
        if minimum <= eps:
            R.degenerescence = True
        _enregistrer(R,T,base,noms,phase,objectifs,garder,entrante=entrante,sortante=sortante,pivot=p,rapports=rapports,
                     note='Regle de Bland (anti-cyclage)' if bland else '')
        _pivot(T, sortante, entrante)
        base[sortante] = entrante
        R.pivots += 1


def _solution(T, base, n, eps):
    x = np.zeros(n)
    for i, j in enumerate(base):
        if j < n:
            x[j] = T[i, -1]
    x[np.abs(x) <= eps] = 0
    return x


def _nettoyer_artificielles(T, base, noms, art, R, eps, limite, garder):
    """Sort les artificielles nulles ; retire les lignes devenues redondantes."""
    i = 0
    while i < len(base):
        if base[i] not in art:
            i += 1; continue
        if abs(T[i, -1]) > eps:
            return None, None, None, 'erreur_numerique'
        T[i, -1] = 0.0
        choix = [j for j in range(len(noms)) if j not in art and j not in base and abs(T[i,j]) > eps]
        if choix:
            if R.pivots >= limite:
                return None, None, None, 'limite_iterations'
            j = choix[0]
            _enregistrer(R,T,base,noms,'Nettoyage',(),garder,entrante=j,sortante=i,pivot=float(T[i,j]),note='Sortie d’une artificielle nulle')
            _pivot(T, i, j); base[i] = j; R.pivots += 1
            i += 1
        else:
            _enregistrer(R,T,base,noms,'Nettoyage',(),garder,note=f'Ligne {i+1} redondante')
            T = np.delete(T, i, axis=0); base.pop(i)
            R.contraintes_redondantes += 1
    garder_col = [j for j in range(len(noms)) if j not in art]
    remap = {j:k for k,j in enumerate(garder_col)}
    return T[:, garder_col + [-1]], [remap[j] for j in base], [noms[j] for j in garder_col], 'optimal'


def _coeur(C, A, b, signes, sens, methode, eps, limite, garder):
    n = len(C)
    T, base, noms, art = forme_standard(A,b,signes)
    if methode == 'auto':
        methode = 'deux_phases' if art else 'classique'
    R = Resultat('en_cours', methode, sens)
    if methode == 'classique' and art:
        R.statut = 'methode_incompatible'; R.message = 'Utiliser Grand M ou deux phases : des artificielles sont necessaires.'; return R
    cout = np.zeros(len(noms)); cout[:n] = C if sens == 'MAX' else -C
    if art:
        penalite = np.zeros(len(noms)); penalite[art] = -1
        if methode == 'grand_m':
            # Z = objectif transforme - M*sum(a), M symboliquement positif et dominant.
            U = _avec_objectifs(T,base,penalite,cout)
            statut, rayon = _simplexe(U,base,noms,R,'Grand M',('Coefficient de M','Constante'),eps,limite,garder)
            w = -U[len(base), -1]
        else:
            U = _avec_objectifs(T,base,penalite)
            statut, _ = _simplexe(U,base,noms,R,'Phase I',('-W',),eps,limite,garder)
            w = -U[len(base), -1]
            if statut == 'non_borne':
                R.statut = 'erreur_numerique'; return R
        if statut not in ('optimal','non_borne'):
            R.statut = statut; return R
        if w > eps:
            R.statut = 'irrealisable'; R.message = f'Somme minimale des artificielles : {w:.10g}.'; return R
        if w < -eps:
            R.statut = 'erreur_numerique'; return R
        # Supprime les artificielles, puis recalcule l'objectif original.
        T, base, noms, statut = _nettoyer_artificielles(U[:len(base)].copy(),base,noms,art,R,eps,limite,garder)
        if statut != 'optimal':
            R.statut = statut; return R
        cout = np.zeros(len(noms)); cout[:n] = C if sens == 'MAX' else -C
        phase = 'Grand M : objectif final' if methode == 'grand_m' else 'Phase II'
    else:
        phase = 'Classique' if methode == 'classique' else ('Phase II (phase I inutile)' if methode == 'deux_phases' else 'Grand M (sans artificielle)')
    U = _avec_objectifs(T,base,cout)
    statut, rayon = _simplexe(U,base,noms,R,phase,('Z transforme',),eps,limite,garder)
    R.statut = statut
    R.base = tuple(noms[j] for j in base)
    if statut in ('optimal','non_borne'):
        x = _solution(U,base,n,eps)
        d = A @ x - b
        tol = 10*eps * np.maximum(1, np.abs(b))
        if not np.isfinite(x).all() or np.any(x < -10*eps) or not all(abs(v)<=t if s=='=' else v<=t if s=='<=' else v>=-t for v,t,s in zip(d,tol,signes)):
            R.statut = 'erreur_numerique'; R.message = 'Controle de faisabilite final non satisfait.'; return R
        R.point_admissible = x.copy()
        if statut == 'non_borne':
            R.rayon = rayon[:n]
        else:
            R.x = x; R.z = float(C @ x)
            # V32_PERFORMANCE_CERTIFICAT
            # Si tous les couts reduits hors base sont strictement positifs,
            # tout autre optimum doit annuler ces variables. La base impose
            # alors un unique point. En cas de doute, garder le test complet.
            hors_base = np.ones(len(noms), dtype=bool)
            hors_base[base] = False
            rc = U[-1, :-1][hors_base]
            seuil = max(10*eps, 64*np.finfo(float).eps*max(1., float(np.max(np.abs(U[-1, :-1]), initial=0.))))
            R._certificat_unique_v32 = bool(np.all(rc > seuil))
            R.ecarts = np.array([(b[i]-A[i]@x) if s=='<=' else (A[i]@x-b[i]) if s=='>=' else 0.0 for i,s in enumerate(signes)])
            R.ecarts[np.abs(R.ecarts) <= eps] = 0
    return R


def resoudre(C, A, b, signes, type_optimisation='MAX', methode='auto', *, epsilon=EPS, max_iterations=MAX_ITER, detecter_multiples=True, garder_historique=True):
    """API du moteur ; ni input() ni print() ici. Aucun solveur externe."""
    C,A,b,signes,sens,methode = _donnees(C,A,b,signes,type_optimisation,methode)
    if not np.isfinite(epsilon) or epsilon <= 0 or not isinstance(max_iterations,int) or max_iterations < 0:
        raise ValueError('Tolerance positive et limite entiere non negative requises.')
    R = _coeur(C,A,b,signes,sens,methode,epsilon,max_iterations,garder_historique)
    if R.statut != 'optimal' or not detecter_multiples:
        return R
    if getattr(R, '_certificat_unique_v32', False):
        R.solutions_multiples = False
        return R
    # Une colonne de cout reduit nul ne suffit pas si le pivot est degenere.
    # On explore la face optimale en maximisant/minimisant chaque x_j.
    # L'egalite Cx = z* maintient la valeur optimale originale.
    if np.any(C != 0):
        AF = np.vstack((A,C)); bF = np.r_[b,R.z]; sF = signes + ('=',)
    else:
        AF,bF,sF = A,b,signes
    R.solutions_multiples = False
    doute = False
    for j in range(len(C)):
        u = np.zeros(len(C)); u[j] = 1
        for direction in ('MAX','MIN'):
            Q = _coeur(u,AF,bF,sF,direction,'auto',epsilon,max_iterations,False)
            if Q.statut == 'optimal':
                candidat = Q.x
            elif Q.statut == 'non_borne' and Q.rayon is not None:
                candidat = Q.point_admissible + Q.rayon / max(np.max(np.abs(Q.rayon)),epsilon)
            else:
                doute = True; continue
            if not np.allclose(candidat,R.x,rtol=0,atol=10*epsilon):
                # Verification explicite de la faisabilite et de l'objectif.
                d = A @ candidat - b
                tol = 10*epsilon * np.maximum(1,np.abs(b))
                ok = np.all(candidat >= -10*epsilon) and all(abs(v)<=t if s=='=' else v<=t if s=='<=' else v>=-t for v,t,s in zip(d,tol,signes))
                if ok and np.isclose(C@candidat,R.z,rtol=1e-8,atol=10*epsilon):
                    R.solutions_multiples = True; R.autre_solution = candidat; return R
                doute = True
    if doute:
        R.solutions_multiples = None
    return R


def _sommets_visibles(A,b,signes,xmax,ymax,eps=EPS):
    """Intersection des demi-plans avec la fenetre : polygone, segment ou point."""
    H = []
    for a,v,s in zip(A,b,signes):
        if s in ('<=','='): H.append((a,v))
        if s in ('>=','='): H.append((-a,-v))
    H += [(np.array([-1.,0.]),0.),(np.array([0.,-1.]),0.),(np.array([1.,0.]),xmax),(np.array([0.,1.]),ymax)]
    points = []
    for (a,v),(c,w) in combinations(H,2):
        M = np.vstack((a,c))
        if np.linalg.matrix_rank(M) < 2: continue
        p = np.linalg.solve(M,[v,w])
        if all(d@p <= z + eps*max(1,abs(z),np.linalg.norm(d)*np.linalg.norm(p)) for d,z in H):
            if not any(np.allclose(p,q,rtol=0,atol=10*eps) for q in points): points.append(p)
    if not points: return np.empty((0,2))
    P = np.array(points)
    centre = P.mean(axis=0)
    return P[np.argsort(np.arctan2(P[:,1]-centre[1],P[:,0]-centre[0]))]


def graphique(C,A,b,signes,R,*,fichier=None,afficher=True,fenetre=None):
    """2 variables : domaine + contraintes. Toute dimension : historique objectif.
    Les portions non bornees sont limitees a la fenetre affichee.
    Renvoie la figure pour future integration Flask.
    """
    import matplotlib.pyplot as plt
    C,A,b = (np.asarray(v,dtype=float) for v in (C,A,b))
    signes = tuple(str(s).replace('≤','<=').replace('≥','>=') for s in signes)
    n = len(C)
    fig, axes = plt.subplots(1,2 if n==2 else 1,figsize=((22,7.5) if len(A)>10 else (12,5.5)) if n==2 else (8,5),squeeze=False)
    if n==2:
        ax = axes[0,0]
        if fenetre is None:
            # Intersections avec axes et entre contraintes : choix automatique de l'echelle.
            lignes = list(zip(A,b)) + [(np.array([1.,0.]),0.),(np.array([0.,1.]),0.)]
            points = [np.zeros(2)]
            for (a,v),(c,w) in combinations(lignes,2):
                M=np.vstack((a,c))
                if np.linalg.matrix_rank(M)==2:
                    p=np.linalg.solve(M,[v,w])
                    if np.isfinite(p).all() and np.all(p>=-EPS): points.append(p)
            if R.point_admissible is not None: points.append(R.point_admissible)
            if R.autre_solution is not None: points.append(R.autre_solution)
            xmax,ymax = np.maximum(1,1.2*np.max(points,axis=0))
        else:
            xmax,ymax = map(float,fenetre)
            if not np.isfinite([xmax,ymax]).all() or min(xmax,ymax)<=0: raise ValueError('Fenetre positive et finie requise.')
        t=np.linspace(0,xmax,400)
        for i,(a,v,s) in enumerate(zip(A,b,signes)):
            nom=f'C{i+1} : {a[0]:g} x1 + {a[1]:g} x2 {s} {v:g}'
            if a[1]!=0: ax.plot(t,(v-a[0]*t)/a[1],label=nom)
            elif a[0]!=0: ax.axvline(v/a[0],label=nom)
            else: ax.plot([],[],label=nom+' (constante)')
        P=_sommets_visibles(A,b,signes,xmax,ymax)
        if len(A)>10:
            ax._v322_vertices = P
            ax._v322_window = (xmax,ymax)
            ax._v324_constraints = (A.copy(), b.copy())
            ax._v322_active = set()
            if R.statut=='optimal' and R.x is not None:
                lhs=A @ R.x
                tol=1e-7*np.maximum(1.,np.maximum(np.abs(lhs),np.abs(b)))
                ax._v322_active = {i+1 for i in range(len(A)) if abs(lhs[i]-b[i])<=tol[i]}
        if len(P)>=3 and np.linalg.matrix_rank(P-P[0])==2:
            ax.fill(P[:,0],P[:,1],alpha=.22,color='tab:green',label='Domaine admissible visible')
        elif len(P)>=2:
            ax.plot(P[:,0],P[:,1],color='tab:green',linewidth=4,label='Domaine admissible (segment visible)')
        elif len(P)==1: ax.scatter(*P[0],color='tab:green',label='Point admissible visible')
        if R.x is not None:
            ax.scatter(*R.x,color='black',s=65,zorder=6,label=f'Optimum : Z = {R.z:.6g}')
            if C[1]!=0: ax.plot(t,(R.z-C[0]*t)/C[1],'--',color='black',alpha=.7,label='Droite objectif optimale')
            elif C[0]!=0: ax.axvline(R.z/C[0],linestyle='--',color='black',label='Droite objectif optimale')
        if R.autre_solution is not None:
            ax.scatter(*R.autre_solution,marker='D',color='tab:purple',zorder=6,label='Autre optimum')
            ax.plot([R.x[0],R.autre_solution[0]],[R.x[1],R.autre_solution[1]],'--',color='tab:purple')
        if R.statut=='non_borne' and R.rayon is not None and R.point_admissible is not None:
            p=R.point_admissible; d=R.rayon
            facteurs=[(lim-pj)/dj for lim,pj,dj in zip((xmax,ymax),p,d) if dj>EPS]
            if facteurs and min(facteurs)>0:
                q=p+.85*min(facteurs)*d
                ax.annotate('',xy=q,xytext=p,arrowprops={'arrowstyle':'->','color':'tab:red','lw':2})
                ax.scatter(*p,color='tab:red',label='Direction non bornee',zorder=6)
        ax.set(xlim=(0,xmax),ylim=(0,ymax),xlabel='x1',ylabel='x2',title='Domaine admissible (fenetre limitee)')
        ax.grid(alpha=.2)
        if ax.get_legend_handles_labels()[0]:
            if len(A)>10:
                legend = ax.legend(fontsize=7, loc='upper center',
                                   bbox_to_anchor=(.5,-.18), ncol=3)
                legend.set_in_layout(False)
            else:
                ax.legend(fontsize=7,loc='best')
    ax=axes[0,-1]
    if R.historique:
        phases=[]; valeurs=[]
        for e in R.historique:
            x=_solution(e.tableau,e.base,n,EPS)
            phases.append(e.phase); valeurs.append(float(C@x))
        ax.plot(range(len(valeurs)),valeurs,'o-',label='C · x de la base')
        for i,p in enumerate(phases):
            if i==0 or p!=phases[i-1]:
                ax.axvline(i,alpha=.25,color='gray')
                ax.annotate(p,(i,valeurs[i]),xytext=(3,8),textcoords='offset points',fontsize=8,rotation=15)
        ax.legend(fontsize=8)
    else: ax.text(.5,.5,'Historique non disponible',ha='center',transform=ax.transAxes)
    ax.set(xlabel='Tableaux successifs',ylabel='Objectif original C · x',title='Evolution de la valeur objectif')
    ax.grid(alpha=.25)
    fig.suptitle(f'Simplex Solver — {R.type_optimisation} / {R.methode} / {R.statut}\nPhase I / Grand M : les points intermédiaires peuvent être non admissibles.')
    fig.tight_layout(rect=(0,0,1,.92))
    if n==2 and len(A)>10 and axes[0,0].get_legend() is not None:
        axes[0,0].get_legend().set_in_layout(True)
    if fichier: fig.savefig(fichier,dpi=160,bbox_inches='tight')
    if afficher: plt.show()
    return fig


def afficher_resultat(R):
    """Vue terminal : tableaux, base, pivot et resultat."""
    np.set_printoptions(precision=6,suppress=True,linewidth=150)
    for k,e in enumerate(R.historique):
        print(f'\n========== TABLEAU {k} — {e.phase} ==========')
        print('Colonnes :', ' '.join(e.noms), '| b')
        print('Base :', ' '.join(e.noms[j] for j in e.base) or '(vide)')
        if e.objectifs: print('Dernieres lignes :', ' / '.join(e.objectifs))
        print(e.tableau)
        if e.entrante is not None: print('Variable entrante :',e.noms[e.entrante])
        if e.rapports is not None: print('Rapports :',e.rapports)
        if e.sortante is not None: print('Variable sortante :',e.noms[e.base[e.sortante]])
        if e.pivot is not None: print('Pivot :',e.pivot)
        if e.note: print(e.note)
    print('\n========== RESULTAT ==========')
    messages={'optimal':'Solution optimale trouvee','non_borne':'Probleme non borne','irrealisable':'Probleme irrealisable (aucune solution admissible)','methode_incompatible':'Methode incompatible','limite_iterations':'Limite d iterations atteinte : resultat non garanti','erreur_numerique':'Difficulte numerique : resultat non garanti'}
    print(messages.get(R.statut,R.statut))
    if R.message: print(R.message)
    if R.x is not None:
        for j,v in enumerate(R.x): print(f'x{j+1} = {v:.10g}')
        for i,v in enumerate(R.ecarts): print(f'Ecart/surplus contrainte {i+1} = {v:.10g}')
        print(f'Z {R.type_optimisation.lower()} = {R.z:.10g}')
        if R.solutions_multiples is True: print('Solutions optimales multiples. Autre solution :',R.autre_solution)
        elif R.solutions_multiples is False: print('Solution optimale unique (tolerance numerique).')
        else: print('Unicite non determinee.')
    if R.rayon is not None: print('Point admissible :',R.point_admissible,'; direction :',R.rayon)
    print('Degenerescence observee (y compris phase auxiliaire) :', 'oui' if R.degenerescence else 'non')
    print('Contraintes redondantes retirees pendant le nettoyage :',R.contraintes_redondantes)
    print('Nombre de pivots :',R.pivots)


def saisir():
    """Controle de la saisie, separe du moteur."""
    def lire_nombre(message):
        while True:
            try:
                v=float(input(message).strip().replace(',','.'))
                if np.isfinite(v): return v
            except ValueError: pass
            print('Entrer un nombre fini.')
    def lire_entier(message,minimum=1):
        while True:
            try:
                v=int(input(message))
                if v>=minimum: return v
            except ValueError: pass
            print(f'Entrer un entier >= {minimum}.')
    def choix(message,valides):
        while True:
            v=input(message).strip().upper().replace('≤','<=').replace('≥','>=')
            if v in valides: return v
            print('Choix autorises :',', '.join(valides))
    print('=== SIMPLEX SOLVER ===')
    sens=choix('Type (MAX/MIN) : ',('MAX','MIN'))
    print('1. Automatique  2. Classique  3. Grand M  4. Deux phases')
    methode={'1':'auto','2':'classique','3':'grand_m','4':'deux_phases'}[choix('Methode : ',('1','2','3','4'))]
    n=lire_entier('Nombre de variables : '); m=lire_entier('Nombre de contraintes : ',0)
    C=np.zeros(n); A=np.zeros((m,n)); b=np.zeros(m); signes=[]
    print('\n--- Fonction objectif ---')
    for j in range(n): C[j]=lire_nombre(f'Coefficient de x{j+1} : ')
    for i in range(m):
        print(f'\n--- Contrainte {i+1} ---')
        for j in range(n): A[i,j]=lire_nombre(f'Coefficient de x{j+1} : ')
        signes.append(choix('Signe (<=, >=, =) : ',('<=','>=','=')))
        b[i]=lire_nombre('Valeur de b : ')
    return C,A,b,signes,sens,methode


def main():
    try:
        C,A,b,signes,sens,methode=saisir()
        R=resoudre(C,A,b,signes,sens,methode)
        afficher_resultat(R)
        if input('\nAfficher et enregistrer le graphique ? (o/n) : ').strip().lower() in ('o','oui','y','yes'):
            fichier=Path('simplex_graphique.png')
            graphique(C,A,b,signes,R,fichier=fichier,afficher=True)
            print('Graphique enregistre :',fichier.resolve())
    except (KeyboardInterrupt,EOFError):
        print('\nSaisie interrompue.')
    except (ValueError,ImportError,OSError) as e:
        print('Erreur :',e)


if __name__=='__main__':
    main()
