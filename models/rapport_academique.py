"""Rapport académique dynamique, indépendant du solveur. Matplotlib uniquement."""
import base64
import io
import math
from pathlib import Path
from datetime import date
from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextToPath
from matplotlib.patches import Rectangle
from matplotlib.image import imread

NAVY = '#101638'
PURPLE = '#6320b8'
MUTED = '#53566b'
GRID = '#dcd4ed'
PALE = '#f5f1fb'
GREEN = '#14683d'
RED = '#a22637'
METHODES = {'classique':'Simplexe classique','grand_m':'Grand M symbolique','deux_phases':'Méthode des deux phases'}
STATUTS = {'optimal':'Solution optimale trouvée','irrealisable':'Problème irréalisable','non_borne':'Problème non borné','limite_iterations':'Limite des itérations atteinte','methode_incompatible':'Méthode incompatible','erreur_numerique':'Difficulté numérique'}
SUB = str.maketrans('0123456789','₀₁₂₃₄₅₆₇₈₉')

def nom(s):
    s=str(s)
    return s[0]+s[1:].translate(SUB) if len(s)>1 and s[0] in 'xseaC' and s[1:].isdigit() else s

def num(v):
    if v is None: return '—'
    if isinstance(v,(int,float)):
        if not math.isfinite(v):return '∞'
        return format(0 if v==0 else v,'.8g').replace('.',',').replace('-', '−')
    return str(v)

def signe(s):return {'<=':'≤','>=':'≥'}.get(s,s)

def eq(coefs,names):
    parts=[]
    for a,n in zip(coefs,names):
        if a==0:continue
        term=('' if abs(a)==1 else num(abs(a))+' ')+nom(n)
        parts.append(('− ' if a<0 else '+ ' if parts else '')+term)
    return ' '.join(parts) or '0'

def produit(a,x):return math.fsum(v*w for v,w in zip(a,x))

def point(x):return '('+' ; '.join(num(v) for v in x)+')'

class Rapport:
    W,H=595.28,841.89
    L,R=43,552
    B=53
    def __init__(self,pdf):
        self.pdf=pdf;self.f=None;self.page=0;self.y=0;self.section='';self.measure=TextToPath()
    def txt(self,x,y,text,size=10.5,color=NAVY,bold=False,ha='left'):
        self.f.text(x/self.W,y/self.H,str(text),fontsize=size,color=color,weight='bold' if bold else 'normal',ha=ha,va='top',family='DejaVu Sans',parse_math=False)
    def rect(self,x,y,w,h,fc,ec=None):
        self.f.add_artist(Rectangle((x/self.W,y/self.H),w/self.W,h/self.H,transform=self.f.transFigure,facecolor=fc,edgecolor=ec or fc,linewidth=.5))
    def width(self,text,size,bold=False):
        return self.measure.get_text_width_height_descent(str(text),FontProperties(family='DejaVu Sans',size=size,weight='bold' if bold else 'normal'),ismath=False)[0]
    def wrap(self,text,size,w,bold=False):
        lines=[]
        for para in str(text).split('\n'):
            line=''
            for word in para.split():
                while self.width(word,size,bold)>w and len(word)>1:
                    k=max(1,int(len(word)*w/self.width(word,size,bold)) - 1)
                    if line:lines.append(line);line=''
                    lines.append(word[:k]);word=word[k:]
                new=(line+' '+word).strip()
                if line and self.width(new,size,bold)>w:lines.append(line);line=word
                else:line=new
            lines.append(line)
        return lines
    def flush(self):
        if self.f is not None:self.pdf.savefig(self.f);self.f.clear();self.f=None
    def _v329_original_new(self,section):
        self.flush();self.section=section;self.page+=1
        self.f=Figure(figsize=(self.W/72,self.H/72),facecolor='white')
        self.rect(0,self.H-7,self.W,7,PURPLE)
        logo=Path(__file__).resolve().parent.parent/'static/images/v4/brand.png'
        if logo.is_file():
            ax=self.f.add_axes([self.L/self.W,(self.H-65)/self.H,32/self.W,32/self.H]);ax.imshow(imread(logo));ax.axis('off')
            x=self.L+41
        else:x=self.L
        self.txt(x,self.H-33,'SIMPLEX SOLVER',12,PURPLE,True)
        self.txt(x,self.H-50,'COMPTE RENDU DE PROGRAMMATION LINÉAIRE',8.1,MUTED)
        self.txt(self.R,self.H-35,date.today().strftime('%d/%m/%Y'),8.5,MUTED,ha='right')
        self.rect(self.L,self.H-78,self.R-self.L,.8,GRID)
        self.txt(self.L,self.H-94,section,19,NAVY,True)
        self.rect(self.L,41,self.R-self.L,.7,GRID)
        self.txt(self.L,31,'Simplex Solver  |  Rapport de résolution',8,MUTED)
        self.txt(self.R,31,f'Page {self.page}',8,MUTED,ha='right')
        self.y=self.H-133
    def ensure(self,h):
        if self.y-h<self.B:self.new(self.section)
    def para(self,text,size=10.5,color=NAVY,bold=False,indent=0):
        for line in self.wrap(text,size,self.R-self.L-indent,bold):
            self.ensure(size+5);self.txt(self.L+indent,self.y,line,size,color,bold);self.y-=size+4.5
        self.y-=5
    def heading(self,text):
        self.ensure(43 if getattr(self, "adaptive_pdf", False) else 55);self.y-=4;self.para(text,12.2,PURPLE,True)
    def callout(self,title,text,color=PURPLE):
        lines=self.wrap(text,10.5,self.R-self.L-24);h=35+len(lines)*15
        self.ensure(h+8);self.rect(self.L,self.y-h,self.R-self.L,h,PALE);self.rect(self.L,self.y-h,3,h,color)
        self.txt(self.L+12,self.y-9,title,11.5,color,True)
        for i,l in enumerate(lines):self.txt(self.L+12,self.y-28-i*15,l,10.5)
        self.y-=h+12
    def _v329_original_table(self,headers,rows,highlight=None,objective_from=None):
        # Small column panels and row blocks keep numeric cells readable.
        n=len(headers);w=(self.R-self.L)/n;fs=9 if n<=7 else 8.1
        rowh=23
        for start in range(0,len(rows),16):
            block=rows[start:start+16];h=(len(block)+1)*rowh
            self.ensure(h+12)
            for i,row in enumerate([headers]+block):
                for j,v in enumerate(row):
                    k=start+i-1;fc=PURPLE if i==0 else ('#e7d7fa' if highlight==(k,j) else '#eee7f8' if objective_from is not None and k>=objective_from else 'white' if k%2 else PALE)
                    self.rect(self.L+j*w,self.y-(i+1)*rowh,w,rowh,fc,GRID)
                    t=str(v);sz=fs
                    while sz>5.2 and self.width(t,sz,i==0)>w-7:sz-=.4
                    self.txt(self.L+(j+.5)*w,self.y-i*rowh-6,t,sz,'white' if i==0 else NAVY,i==0 or highlight==(k,j),ha='center')
            self.y-=h+12
    def figure(self,data,caption):
        img=imread(io.BytesIO(base64.b64decode(data.split(',',1)[1])),format='png')
        w=self.R-self.L;h=min(310,w*img.shape[0]/img.shape[1]);self.ensure(h+48)
        ax=self.f.add_axes([self.L/self.W,(self.y-h)/self.H,w/self.W,h/self.H]);ax.imshow(img);ax.axis('off');self.y-=h+8;self.para(caption,9,MUTED)


    # V329_ADAPTIVE_PDF
    def new(self, section):
        self.flush()
        landscape = getattr(self, 'adaptive_pdf', False) and section.startswith('03')
        self.W, self.H = (841.89, 595.28) if landscape else (595.28, 841.89)
        self.L, self.R = 43, self.W - 43.28
        self._v329_original_new(section)

    def table(self, headers, rows, highlight=None, objective_from=None):
        if not getattr(self, 'adaptive_pdf', False):
            return self._v329_original_table(headers, rows, highlight, objective_from)
        if not rows:
            return
        n = len(headers)
        w = (self.R - self.L) / n
        fs = 8.8 if n <= 8 else 7.5
        rowh = 13.5
        start = 0
        while start < len(rows):
            capacity = int((self.y - self.B - 8) / rowh) - 1
            if capacity < min(3, len(rows)-start):
                self.new(self.section)
                capacity = int((self.y - self.B - 8) / rowh) - 1
            block = rows[start:start + capacity]
            for i, row in enumerate([headers] + block):
                for j, v in enumerate(row):
                    k = start + i - 1
                    fc = PURPLE if i == 0 else '#e7d7fa' if highlight == (k,j) else '#eee7f8' if objective_from is not None and k >= objective_from else 'white' if k % 2 else PALE
                    self.rect(self.L+j*w, self.y-(i+1)*rowh, w, rowh, fc, GRID)
                    t = str(v)
                    sz = fs
                    while sz > 4 and self.width(t,sz,i==0) > w-5:
                        sz -= .25
                    self.txt(self.L+(j+.5)*w, self.y-i*rowh-2, t, sz, 'white' if i==0 else NAVY, i==0 or highlight==(k,j), ha='center')
            self.y -= (len(block)+1)*rowh + 8
            start += len(block)

    def v329_legend(self, items, translate=lambda x:x):
        if not getattr(self, 'adaptive_pdf', False):
            for item in items:
                self.ensure(22)
                self.rect(self.L,self.y-11,12,3,item['couleur'])
                self.para(translate(item['label']).replace('<=','≤').replace('>=','≥'),9,indent=20)
            return
        w = (self.R-self.L-12)/2
        for start in range(0,len(items),2):
            labels = [self.wrap(translate(i['label']).replace('<=','≤').replace('>=','≥'),8.8,w-22) for i in items[start:start+2]]
            h = max(len(lines) for lines in labels)*12+5
            self.ensure(h)
            for j,(item,lines) in enumerate(zip(items[start:start+2],labels)):
                x=self.L+j*(w+12)
                self.rect(x,self.y-8,12,3,item['couleur'])
                for k,line in enumerate(lines):
                    self.txt(x+18,self.y-k*12,line,8.8)
            self.y -= h
        self.y -= 6


def rapport_pdf(p,r):
    """Génère un rapport PDF à partir des résultats serveur, jamais de valeurs fictives."""
    C,A,b,signes=p['C'],p['A'],p['b'],p['signes'];n=len(C);m=len(b);names=[f'x{i+1}' for i in range(n)]
    sens=r['type_optimisation'];stat=r['statut'];method=r['methode'];hist=r.get('historique',[]);std=r['standard']
    buf=io.BytesIO()
    with rc_context({'pdf.fonttype':42}), PdfPages(buf,metadata={'Title':'Simplex Solver - Compte rendu académique','Author':'Simplex Solver','Subject':'Programmation linéaire - méthode du simplexe'}) as pdf:
        q=Rapport(pdf)
        q.adaptive_pdf = m > 10 or n > 8
        columns = 16 if q.adaptive_pdf else 6
        row_budget = 27 if q.adaptive_pdf else 16
        q.new('01  Modélisation du problème')
        q.para('Objet du compte rendu : déterminer une solution du programme linéaire, justifier les étapes de résolution et interpréter le résultat obtenu.',11)
        q.callout('Synthèse',f'{STATUTS.get(stat,stat)}. {METHODES.get(method,method)} ; {n} variable(s), {m} contrainte(s), {r["pivots"]} pivot(s).'+(f' Valeur optimale Z = {num(r["z"])}.' if stat=='optimal' else ''),GREEN if stat=='optimal' else RED)
        q.heading('1.1  Variables de décision et fonction objectif')
        q.para('Les variables '+', '.join(map(nom,names))+' représentent les quantités à déterminer. Elles sont supposées réelles et non négatives ; aucune intégralité n’est imposée.')
        q.para(('Maximiser' if sens=='MAX' else 'Minimiser')+' Z = '+eq(C,names),12,PURPLE,True)
        q.para('Chaque coefficient de la fonction objectif indique la variation de Z lorsque la variable correspondante augmente d’une unité, les autres étant fixées.')
        q.heading('1.2  Contraintes et domaine admissible')
        for i,(a,s,v) in enumerate(zip(A,signes,b)):q.para(f'{nom("C"+str(i+1))} : {eq(a,names)} {signe(s)} {num(v)}',indent=10)
        q.para('Le domaine admissible est l’intersection des contraintes et des conditions de non-négativité. La résolution cherche le meilleur Z dans cet ensemble, s’il est non vide.')
        q.new('02  Transformation en forme standard')
        q.para('Le simplexe utilise un système d’égalités. Si un second membre est négatif, la ligne est multipliée par −1 et le sens de l’inégalité est inversé. Les variables introduites restent non négatives.')
        for i,(a,s,v,row) in enumerate(zip(A,signes,b,std['tableau'])):
            sn=signe(s);sn={'≤':'≥','≥':'≤','=':'='}[sn] if v<0 else sn
            desc={'≤':'ajout d’une variable d’écart','≥':'soustraction d’une variable d’excédent et ajout d’une artificielle','=':'ajout d’une variable artificielle'}[sn]
            q.heading(f'Contrainte {i+1} : {desc}')
            if v<0:q.para('Normalisation : multiplication des deux membres par −1.')
            q.para(eq(row[:-1],std['noms'])+' = '+num(row[-1]),11.3,PURPLE,True,8)
        q.heading('2.1  Base de départ et objectif de calcul')
        q.para('Base initiale : '+', '.join(nom(std['noms'][j]) for j in std['base'])+'. Les variables hors base sont mises à zéro. Les artificielles éventuelles servent à construire une base de départ, pas à représenter une solution du modèle initial.')
        q.para('Le moteur maximise '+('F = Z.' if sens=='MAX' else 'F = −Z ; la valeur Z originale est restituée à la fin.'))
        if std['artificielles']:
            arts=' + '.join(nom(std['noms'][j]) for j in std['artificielles'])
            if method=='grand_m':q.para('Grand M : maximiser F − M('+arts+'), où M est symboliquement positif et dominant. Deux lignes d’objectif représentent le coefficient de M et la constante, comparés dans cet ordre.')
            elif method=='deux_phases':q.para('Phase I : minimiser W = '+arts+' (équivalent à maximiser −W). Si W = 0, les artificielles sont éliminées et la phase II optimise F. Si le minimum est strictement positif, aucune solution admissible du problème initial n’existe.')
            else:q.para('Le simplexe classique ne convient pas à cette base avec variables artificielles.')
        else:q.para('Aucune variable artificielle : la base initiale est admissible et l’optimisation de F peut commencer directement.')
        q.new('03  Résolution et tableaux du simplexe')
        q.para('Convention du tableau : la ligne objectif contient les coûts réduits sous la forme Zj − Cj pour l’objectif maximisé. Un coefficient négatif permet une amélioration. Le moteur applique la règle de Dantzig : coût réduit le plus négatif. Pour MIN, F = −Z : cela correspond au plus positif dans la convention MIN directe. Grand M compare le coefficient de M puis la constante. En cas de base répétée, Bland prend le relais ; les égalités des rapports sont départagées par le plus petit indice de base.')
        q.para('Le rapport θ = b / a est calculé seulement si le coefficient a de la colonne entrante est strictement positif. Le plus petit rapport admissible fixe la ligne sortante. On divise cette ligne par le pivot p, puis on élimine les autres coefficients de la colonne : Li ← Li − aᵢ Lj. Les lignes objectif sont également mises à jour.')
        # Bound the work of a public export. For ordinary examples all tables are detailed.
        blocks=[max(1,math.ceil(len(s['noms']) / columns))*max(1,math.ceil(len(s['tableau']) / row_budget)) for s in hist]
        indices=list(range(len(hist)))
        if sum(blocks)>70 or len(hist)>50:
            indices=[];used=0
            for i in range(len(hist)-1):
                if used+blocks[i]+blocks[-1]>70 or len(indices)>=35:break
                indices.append(i);used+=blocks[i]
            if hist:indices.append(len(hist)-1)
            q.callout('Rapport abrégé pour un grand problème',f'{len(indices)} tableau(x) détaillé(s) sur {len(hist)} enregistrés, dont le dernier. Les autres restent consultables dans l’application. Cette limite concerne uniquement l’export.')
        if not hist:q.para('Aucun tableau enregistré. La méthode ne permet pas de conclure sur ce modèle dans cette configuration.')
        for idx in indices:
            s=hist[idx];T=s['tableau'];base=s['base'];ns=s['noms'];obj=s.get('objectifs',[]);j=s.get('entrante');i=s.get('sortante');pivot=s.get('pivot');rat=s.get('rapports')
            q.ensure(65 if q.adaptive_pdf else 95 + 23 * (min(len(T), 16) + 1));q.heading(f'Tableau {idx}  |  {s["phase"]}')
            x=[0.0]*n
            for k,col in enumerate(base):
                if ns[col] in names:x[names.index(ns[col])]=T[k][-1]
            q.para('Base : '+', '.join(nom(ns[col]) for col in base)+'. Objectif original évalué sur les variables de décision : C · x = '+num(produit(C,x))+'.'+(' En phase auxiliaire, ce point peut ne pas être admissible.' if s['phase'] in ('Phase I','Grand M','Nettoyage') else ''),9.8)
            for start in range(0, len(ns), columns):
                cols=list(range(start,min(start + columns, len(ns))));rows=[]
                for k,row in enumerate(T):
                    label=nom(ns[base[k]]) if k<len(base) else (obj[k-len(base)] if k-len(base)<len(obj) else 'Objectif')
                    label={'Z transforme':'F','Coefficient de M':'M (coef.)','Constante':'Const.'}.get(label,label)
                    rows.append([label]+[num(row[c]) for c in cols]+[num(row[-1])])
                if q.adaptive_pdf: q.ensure(75)
                if len(ns) > columns:q.para(f'Colonnes {start+1} à {cols[-1]+1} ; second membre répété.',9,MUTED)
                q.table(['Base']+[nom(ns[c]) for c in cols]+['b'],rows,highlight=(i,1+cols.index(j)) if i is not None and j in cols else None,objective_from=len(base))
            if j is not None:
                if s['phase']=='Nettoyage':q.para(f'{nom(ns[j])} entre pour éliminer une artificielle nulle ; il ne s’agit pas d’un pivot d’amélioration ordinaire.')
                else:
                    q.para(f'Variable entrante : {nom(ns[j])}. Coefficient(s) dans les lignes objectif : '+', '.join(num(T[k][j]) for k in range(len(base),len(T)))+'. Le choix privilégie le coût réduit le plus négatif (Dantzig), sauf en mode anti-cyclage Bland. En Grand M, le coefficient de M est prioritaire.')
                    if rat is not None:
                        q.table(['Ligne','b','a entrant','θ'],[[nom(ns[c]),num(T[k][-1]),num(T[k][j]),'Non admis' if rat[k] is None else num(rat[k])] for k,c in enumerate(base)],highlight=(i,3) if i is not None else None)
                        if i is None:q.para('Aucun coefficient strictement positif ne permet de limiter la variable entrante : cette direction n’est pas bornée dans le tableau courant.',color=RED)
                if i is not None and pivot is not None:
                    q.para(f'Variable sortante : {nom(ns[base[i]])}. Pivot p = {num(pivot)}. '+(f'Rapport retenu : {num(rat[i])}. ' if rat is not None else '')+f'Normalisation de L{i+1} par p, puis élimination de la colonne dans les autres lignes.')
                    if s.get('note')=='Pivot trop petit pour la tolerance':q.para('Pivot non exécuté : trop petit pour la tolérance numérique.',color=RED)
                    else:
                        q.para('La colonne devient un vecteur unité. La nouvelle base est obtenue en remplaçant la variable sortante par la variable entrante.')
                        if len(ns)<=6:
                            q.para(f'L{i+1} nouvelle = L{i+1} / {num(pivot)} = ['+' ; '.join(num(v/pivot) for v in T[i])+']. Le dernier terme est le nouveau second membre.',9.5)
                            k=next((k for k in range(len(T)) if k!=i and T[k][j]!=0),None)
                            if k is not None:q.para(f'Exemple d’élimination : L{k+1} nouvelle = L{k+1} ancienne − ({num(T[k][j])}) × L{i+1} nouvelle. Nouveau second membre : {num(T[k][-1])} − ({num(T[k][j])}) × ({num(T[i][-1]/pivot)}) = {num(T[k][-1]-T[k][j]*T[i][-1]/pivot)}.',9.5)
            elif s.get('note')=='Tableau optimal de cette phase':q.para('Aucun coût réduit améliorant ne subsiste : ce tableau termine la phase en cours. Pour une phase auxiliaire, il faut encore vérifier la somme des artificielles.')
            if s.get('note') and s['note']!='Tableau optimal de cette phase':q.para('Note du moteur : '+s['note'],9.5,MUTED)
        q.new('04  Résultats et interprétation')
        q.callout(STATUTS.get(stat,stat),f'{METHODES.get(method,method)} · {r["pivots"]} pivot(s).',GREEN if stat=='optimal' else RED)
        if stat=='optimal':
            x=r['x'];q.heading('4.1  Lecture de la solution optimale')
            q.para('Les variables de décision de base prennent la valeur du second membre ; les variables hors base valent zéro. La solution obtenue est :')
            q.para('x* = '+point(x),12,PURPLE,True)
            terms=' + '.join(f'({num(c)}) × ({num(v)})' for c,v in zip(C,x))
            q.para('Z* = '+terms+' = '+num(r['z']),12,PURPLE,True)
            q.heading('4.2  Vérification des contraintes')
            q.para('On remplace chaque variable par sa valeur optimale. Pour ≤, l’écart est b − Ax ; pour ≥, il est Ax − b. Une égalité doit avoir un résidu nul à la tolérance numérique près. Un écart nul signifie que la contrainte est saturée.')
            rows=[]
            for i,(a,s,v) in enumerate(zip(A,signes,b)):
                lhs=produit(a,x);sn=signe(s);gap=v-lhs if sn=='≤' else lhs-v if sn=='≥' else abs(lhs-v);tol=1e-8*max(1,abs(v));ok=gap>=-tol if sn!='=' else gap<=tol
                rows.append([nom('C'+str(i+1)),num(lhs),sn,num(v),num(0 if abs(gap)<=tol else gap),'Saturée' if ok and abs(gap)<=tol else 'Respectée' if ok else 'À vérifier'])
            q.table(['Contrainte','Ax','Signe','b','Écart','Lecture'],rows)
            q.para('Les valeurs de décision sont non négatives. Le moteur a contrôlé la faisabilité et la condition d’arrêt ; le dernier tableau correspond à l’optimum de l’objectif transformé F. La valeur affichée est celle de Z original.')
            if r.get('solutions_multiples') is True:q.para('Solutions optimales multiples : une seconde solution admissible '+point(r['autre_solution'])+' donne la même valeur Z. Par convexité, tous les points du segment entre les deux solutions sont aussi optimaux.')
            elif r.get('solutions_multiples') is False:q.para('Le contrôle du moteur n’a trouvé aucune autre solution optimale distincte : optimum unique à la tolérance utilisée.')
            else:q.para('L’unicité de l’optimum n’a pas pu être établie.')
        elif stat=='irrealisable':
            w=None
            if hist and hist[-1]['phase'] in ('Phase I','Grand M'):w=-hist[-1]['tableau'][len(hist[-1]['base'])][-1]
            q.heading('4.1  Pourquoi aucune solution n’existe')
            q.para('Le problème auxiliaire minimise la somme W des variables artificielles. Une solution du modèle initial exigerait que toutes ces variables soient nulles. Or le moteur conclut que le minimum est strictement positif : aucun point ne satisfait simultanément toutes les contraintes.')
            if w is not None:q.para('W minimum = '+num(w)+' > 0. La phase auxiliaire ne permet donc pas de passer à une optimisation admissible de Z.',12,RED,True)
            # Try a transparent, sufficient incompatibility certificate from two original rows.
            certificat=False
            for i,(a,si,bi) in enumerate(zip(A,signes,b)):
                if signe(si)!='≥' or any(v<0 for v in a):continue
                for j,(c,sj,bj) in enumerate(zip(A,signes,b)):
                    if signe(sj)!='≤' or bj<0 or any(v<0 for v in c) or any(v>0 and w==0 for v,w in zip(a,c)):continue
                    alpha=max([v/w for v,w in zip(a,c) if w>0]+[0])
                    if alpha*bj < bi-1e-8*max(1,abs(bi)):
                        q.heading('Vérification indépendante des contraintes')
                        q.para(f'Comme les variables sont non négatives, le membre gauche de C{i+1} est majoré par {num(alpha)} fois celui de C{j+1}. Or C{j+1} impose une borne de {num(bj)} : on obtient donc {eq(a,names)} ≤ {num(alpha)} × {num(bj)} = {num(alpha*bj)}. Mais C{i+1} exige {eq(a,names)} ≥ {num(bi)}. Contradiction : ces deux contraintes suffisent à rendre le système irréalisable.')
                        certificat=True;break
                if certificat:break
            q.para('Les valeurs du dernier tableau appartiennent au problème auxiliaire. Elles ne constituent ni une solution réalisable ni une valeur optimale de la fonction objectif initiale.')
        elif stat=='non_borne':
            q.heading('4.1  Pourquoi l’objectif n’est pas borné')
            q.para('Une direction admissible permet d’améliorer indéfiniment la fonction objectif. Le test des rapports ne fournit aucune ligne sortante pour la colonne entrante : il n’existe donc pas d’optimum fini.')
            if r.get('point_admissible') is not None and r.get('rayon') is not None:
                d=r['rayon'];q.para('Point de départ x₀ = '+point(r['point_admissible'])+' ; direction d = '+point(d)+'.');q.para('Pour t ≥ 0, x(t) = x₀ + t d. Variation de Z par unité de t : C · d = '+num(produit(C,d))+'. L’objectif tend vers '+('−∞' if sens=='MIN' else '+∞')+'.',11,PURPLE,True)
        else:q.para('La résolution ne permet pas de certifier un optimum. Il faut corriger la méthode ou examiner les limites numériques et d’itérations avant de conclure.')
        if r.get('message') and stat!='irrealisable':q.para('Diagnostic : '+r['message'])
        if r.get('degenerescence'):q.para('Dégénérescence rencontrée : au moins une variable de base a été nulle ou un rapport admissible nul. Un pivot peut alors laisser la valeur de l’objectif inchangée ; cela ne signifie pas à lui seul que le problème a plusieurs solutions.')
        if r.get('contraintes_redondantes'):q.para(f'{r["contraintes_redondantes"]} ligne(s) redondante(s) éliminée(s) lors du nettoyage des artificielles.')
        q.new('05  Analyse graphique et conclusion')
        v=r.get('vues_graphiques') or {}
        if n==2 and v.get('domaine'):
            q.heading('5.1  Domaine admissible et droite objectif')
            q.figure(v['domaine'],'Figure 1. Frontières des contraintes et région admissible visible dans le plan (x₁, x₂).')
            # Legend uses exact server labels and colors, including coincident constraints.
            q.v329_legend(v.get('legende',[]))
            q.heading('Lecture des frontières')
            for i,(a,sg,vv) in enumerate(zip(A,signes,b)):
                parts=[]
                if a[0]!=0:parts.append('intersection avec l’axe x₁ : '+point([vv/a[0],0]))
                if a[1]!=0:parts.append('intersection avec l’axe x₂ : '+point([0,vv/a[1]]))
                if not parts:parts.append('contrainte constante, sans droite propre')
                q.para(f'C{i+1} : '+eq(a,names)+' = '+num(vv)+' ; '+ ' ; '.join(parts)+'.'+(' Les intersections négatives sont hors du premier quadrant.' if any(vv/k<0 for k in a if k) else ''),9.5)
            q.para('Chaque droite est obtenue en remplaçant une inégalité par une égalité. Le côté autorisé est déterminé par le signe de la contrainte. La zone colorée représente uniquement leur intersection visible avec x₁ ≥ 0 et x₂ ≥ 0 ; la fenêtre ne prouve pas à elle seule que le domaine est borné.')
            if stat=='optimal':q.para('Le point '+point(r['x'])+' appartient au domaine. La droite objectif C · x = '+num(r['z'])+' passe par ce point. Pour une fonction linéaire non constante, les droites de niveau se déplacent parallèlement jusqu’à atteindre la meilleure valeur admissible ; la pente seule ne suffit pas à prouver l’optimalité.')
            elif stat=='irrealisable':q.para('Aucune zone commune n’est admissible : les demi-plans imposés sont incompatibles. Le diagnostic W > 0 du solveur confirme l’absence de solution ; le dessin seul ne constitue pas une preuve générale.')
            elif stat=='non_borne':q.para('La fenêtre ne montre qu’une partie de l’ensemble. La direction d’amélioration certifiée par le tableau et le rayon explique l’absence d’optimum fini.')
        elif n==3 and v.get('domaine3d'):
            q.heading('5.1  Domaine admissible en trois dimensions')
            q.figure(v['domaine3d'],'Figure 1. Plans des contraintes et domaine admissible visible dans la fenêtre positive.')
            q.para('La fenêtre affichée ne constitue pas une preuve de bornitude. Les couleurs identifient les plans des contraintes du modèle.')
            q.v329_legend((v.get('geometrie3d') or {}).get('legend',[]))
        elif n!=2:q.para('Le modèle possède '+str(n)+' variable(s). La représentation du domaine en deux dimensions n’est pas fournie, afin de ne pas donner une projection trompeuse.')
        else:q.para('La figure du domaine admissible n’est pas disponible.')
        if v.get('evolution'):
            q.ensure(380);q.heading('5.2  Évolution de la fonction objectif')
            q.figure(v['evolution'],('Figure 2.' if (n==2 and v.get('domaine')) or (n==3 and v.get('domaine3d')) else 'Figure 1.')+' Valeur C · x de chaque base enregistrée, dans l’ordre des tableaux (et non le seul nombre de pivots).')
            q.para('L’abscisse correspond à l’indice du tableau ; l’ordonnée représente la fonction objectif originale. Pendant la phase I ou Grand M, les points intermédiaires peuvent ne pas satisfaire le modèle initial et la courbe n’est pas nécessairement monotone. Dans la phase finale, les pivots améliorants font évoluer Z dans le sens demandé ; un pivot dégénéré peut laisser Z inchangé.')
            if hist:
                values=[]
                for s in hist:
                    x=[0.0]*n
                    for k,j in enumerate(s['base']):
                        if s['noms'][j] in names:x[names.index(s['noms'][j])]=s['tableau'][k][-1]
                    values.append(produit(C,x))
                if len(values)<=16:
                    q.para('Valeurs successives de C · x : '+ ' → '.join(num(vv) for vv in values)+'.',10,PURPLE,True)
                q.para('Lecture des données : premier tableau C · x = '+num(values[0])+' ; dernier tableau C · x = '+num(values[-1])+'.'+(' Cette dernière valeur n’est pas un optimum admissible du problème initial.' if stat!='optimal' else ' Cette dernière valeur correspond à Z*.'))
        q.heading('Conclusion générale')
        q.para({'optimal':'Le problème est résolu : la solution est admissible et la valeur optimale est Z* = '+num(r.get('z'))+'.','irrealisable':'Le modèle est irréalisable. Il faut revoir les contraintes incompatibles avant de chercher un optimum.','non_borne':'Le modèle permet une amélioration sans borne de l’objectif. Examiner notamment les limites de ressources ou contraintes manquantes.'}.get(stat,'Aucun optimum n’est certifié ; reprendre le diagnostic avant de tirer une conclusion.'))
        q.para('Note méthodologique : les nombres sont arrondis pour la lecture ; les calculs utilisent la précision du moteur NumPy. Les conclusions se fondent sur le statut numérique retourné, non sur l’apparence du graphique.',9,MUTED)
        q.flush()
    buf.seek(0);return buf
