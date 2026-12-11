"""Rapport académique dynamique, indépendant du solveur. Matplotlib uniquement."""
import base64
import io
import math
from pathlib import Path
import re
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
METHODES = {'classique': 'Classical simplex', 'grand_m': 'Symbolic Big M', 'deux_phases': 'Two-phase method'}
STATUTS = {'optimal': 'Optimal solution found', 'irrealisable': 'Infeasible problem', 'non_borne': 'Unbounded problem', 'limite_iterations': 'Iteration limit reached', 'methode_incompatible': 'Incompatible method', 'erreur_numerique': 'Numerical difficulty'}
SUB = str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉')

def nom(s):
    s = str(s)
    return s[0] + s[1:].translate(SUB) if len(s) > 1 and s[0] in 'xseaC' and s[1:].isdigit() else s

def num(v):
    if v is None:
        return '—'
    if isinstance(v, (int, float)):
        if not math.isfinite(v):
            return '∞'
        return format(0 if v == 0 else v, '.8g').replace('-', '−')
    return str(v)

def signe(s):
    return {'<=': '≤', '>=': '≥'}.get(s, s)

def eq(coefs, names):
    parts = []
    for a, n in zip(coefs, names):
        if a == 0:
            continue
        term = ('' if abs(a) == 1 else num(abs(a)) + ' ') + nom(n)
        parts.append(('− ' if a < 0 else '+ ' if parts else '') + term)
    return ' '.join(parts) or '0'

def produit(a, x):
    return math.fsum((v * w for v, w in zip(a, x)))

def point(x):
    return '(' + ' ; '.join((num(v) for v in x)) + ')'

class Rapport:
    W, H = (595.28, 841.89)
    L, R = (43, 552)
    B = 53

    def __init__(self, pdf):
        self.pdf = pdf
        self.f = None
        self.page = 0
        self.y = 0
        self.section = ''
        self.measure = TextToPath()

    def txt(self, x, y, text, size=10.5, color=NAVY, bold=False, ha='left'):
        self.f.text(x / self.W, y / self.H, str(text), fontsize=size, color=color, weight='bold' if bold else 'normal', ha=ha, va='top', family='DejaVu Sans', parse_math=False)

    def rect(self, x, y, w, h, fc, ec=None):
        self.f.add_artist(Rectangle((x / self.W, y / self.H), w / self.W, h / self.H, transform=self.f.transFigure, facecolor=fc, edgecolor=ec or fc, linewidth=0.5))

    def width(self, text, size, bold=False):
        return self.measure.get_text_width_height_descent(str(text), FontProperties(family='DejaVu Sans', size=size, weight='bold' if bold else 'normal'), ismath=False)[0]

    def wrap(self, text, size, w, bold=False):
        lines = []
        for para in str(text).split('\n'):
            line = ''
            for word in para.split():
                while self.width(word, size, bold) > w and len(word) > 1:
                    k = max(1, int(len(word) * w / self.width(word, size, bold)) - 1)
                    if line:
                        lines.append(line)
                        line = ''
                    lines.append(word[:k])
                    word = word[k:]
                new = (line + ' ' + word).strip()
                if line and self.width(new, size, bold) > w:
                    lines.append(line)
                    line = word
                else:
                    line = new
            lines.append(line)
        return lines

    def flush(self):
        if self.f is not None:
            self.pdf.savefig(self.f)
            self.f.clear()
            self.f = None

    def _v329_original_new(self, section):
        self.flush()
        self.section = section
        self.page += 1
        self.f = Figure(figsize=(self.W / 72, self.H / 72), facecolor='white')
        self.rect(0, self.H - 7, self.W, 7, PURPLE)
        logo = Path(__file__).resolve().parent.parent / 'static/images/v4/brand.png'
        if logo.is_file():
            ax = self.f.add_axes([self.L / self.W, (self.H - 65) / self.H, 32 / self.W, 32 / self.H])
            ax.imshow(imread(logo))
            ax.axis('off')
            x = self.L + 41
        else:
            x = self.L
        self.txt(x, self.H - 33, 'SIMPLEX SOLVER', 12, PURPLE, True)
        self.txt(x, self.H - 50, 'LINEAR PROGRAMMING REPORT', 8.1, MUTED)
        self.txt(self.R, self.H - 35, date.today().strftime('%d/%m/%Y'), 8.5, MUTED, ha='right')
        self.rect(self.L, self.H - 78, self.R - self.L, 0.8, GRID)
        self.txt(self.L, self.H - 94, section, 19, NAVY, True)
        self.rect(self.L, 41, self.R - self.L, 0.7, GRID)
        self.txt(self.L, 31, 'Simplex Solver  |  Solution report', 8, MUTED)
        self.txt(self.R, 31, f'Page {self.page}', 8, MUTED, ha='right')
        self.y = self.H - 133

    def ensure(self, h):
        if self.y - h < self.B:
            self.new(self.section)

    def para(self, text, size=10.5, color=NAVY, bold=False, indent=0):
        for line in self.wrap(text, size, self.R - self.L - indent, bold):
            self.ensure(size + 5)
            self.txt(self.L + indent, self.y, line, size, color, bold)
            self.y -= size + 4.5
        self.y -= 5

    def heading(self, text):
        self.ensure(43 if getattr(self, "adaptive_pdf", False) else 55)
        self.y -= 4
        self.para(text, 12.2, PURPLE, True)

    def callout(self, title, text, color=PURPLE):
        lines = self.wrap(text, 10.5, self.R - self.L - 24)
        h = 35 + len(lines) * 15
        self.ensure(h + 8)
        self.rect(self.L, self.y - h, self.R - self.L, h, PALE)
        self.rect(self.L, self.y - h, 3, h, color)
        self.txt(self.L + 12, self.y - 9, title, 11.5, color, True)
        for i, l in enumerate(lines):
            self.txt(self.L + 12, self.y - 28 - i * 15, l, 10.5)
        self.y -= h + 12

    def _v329_original_table(self, headers, rows, highlight=None, objective_from=None):
        n = len(headers)
        w = (self.R - self.L) / n
        fs = 9 if n <= 7 else 8.1
        rowh = 23
        for start in range(0, len(rows), 16):
            block = rows[start:start + 16]
            h = (len(block) + 1) * rowh
            self.ensure(h + 12)
            for i, row in enumerate([headers] + block):
                for j, v in enumerate(row):
                    k = start + i - 1
                    fc = PURPLE if i == 0 else '#e7d7fa' if highlight == (k, j) else '#eee7f8' if objective_from is not None and k >= objective_from else 'white' if k % 2 else PALE
                    self.rect(self.L + j * w, self.y - (i + 1) * rowh, w, rowh, fc, GRID)
                    t = str(v)
                    sz = fs
                    while sz > 5.2 and self.width(t, sz, i == 0) > w - 7:
                        sz -= 0.4
                    self.txt(self.L + (j + 0.5) * w, self.y - i * rowh - 6, t, sz, 'white' if i == 0 else NAVY, i == 0 or highlight == (k, j), ha='center')
            self.y -= h + 12

    def figure(self, data, caption):
        img = imread(io.BytesIO(base64.b64decode(data.split(',', 1)[1])), format='png')
        w = self.R - self.L
        h = min(310, w * img.shape[0] / img.shape[1])
        self.ensure(h + 48)
        ax = self.f.add_axes([self.L / self.W, (self.y - h) / self.H, w / self.W, h / self.H])
        ax.imshow(img)
        ax.axis('off')
        self.y -= h + 8
        self.para(caption, 9, MUTED)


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



_DISPLAY = {
    'Grand M : objectif final': 'Big M: final objective',
    'Grand M (sans artificielle)': 'Big M (no artificial variable)',
    'Phase II (phase I inutile)': 'Phase II (phase I unnecessary)',
    'Grand M': 'Big M', 'Classique': 'Classical simplex', 'Nettoyage': 'Cleanup',
    'Limite de pivots': 'Pivot limit', 'Aucun coefficient positif': 'No positive coefficient',
    'Pivot trop petit pour la tolerance': 'Pivot too small for tolerance',
    'Regle de Bland (anti-cyclage)': 'Bland’s rule (anti-cycling)',
    'Sortie d’une artificielle nulle': 'Zero artificial variable leaves the basis',
    'Utiliser Grand M ou deux phases : des artificielles sont necessaires.': 'Use Big M or the two-phase method: artificial variables are necessary.',
    'Controle de faisabilite final non satisfait.': 'Final feasibility check failed.',
    'Domaine admissible (segment visible)': 'Feasible region (visible segment)',
    'Domaine admissible visible': 'Visible feasible region',
    'Domaine admissible': 'Feasible region', 'Point admissible visible': 'Visible feasible point',
    'Droite objectif optimale': 'Optimal objective line', 'Autre optimum': 'Alternative optimum',
    'Direction non bornee': 'Unbounded direction', 'Optimum :': 'Optimum:', '(constante)': '(constant)',
}
def display(text):
    if not isinstance(text, str): return text
    text = re.sub(r'Ligne (\d+) redondante', r'Redundant row \1', text)
    for fr,en in _DISPLAY.items(): text=text.replace(fr,en)
    return text


def rapport_pdf(p, r):
    """Génère un rapport PDF à partir des résultats serveur, jamais de valeurs fictives."""
    C, A, b, signes = (p['C'], p['A'], p['b'], p['signes'])
    n = len(C)
    m = len(b)
    names = [f'x{i + 1}' for i in range(n)]
    sens = r['type_optimisation']
    stat = r['statut']
    method = r['methode']
    hist = r.get('historique', [])
    std = r['standard']
    buf = io.BytesIO()
    with rc_context({'pdf.fonttype': 42}), PdfPages(buf, metadata={'Title': 'Simplex Solver - Academic report', 'Author': 'Simplex Solver', 'Subject': 'Linear programming - simplex method'}) as pdf:
        q = Rapport(pdf)
        q.adaptive_pdf = m > 10 or n > 8
        columns = 16 if q.adaptive_pdf else 6
        row_budget = 27 if q.adaptive_pdf else 16
        q.new('01  Problem modeling')
        q.para('Purpose of the report: determine a solution to the linear program, justify the solution steps and interpret the result.', 11)
        q.callout('Summary', f"{STATUTS.get(stat, stat)}. {METHODES.get(method, method)} ; {n} variable(s), {m} constraint(s), {r['pivots']} pivot(s)." + (f" Optimal value Z = {num(r['z'])}." if stat == 'optimal' else ''), GREEN if stat == 'optimal' else RED)
        q.heading('1.1  Decision variables and objective function')
        q.para('The variables ' + ', '.join(map(nom, names)) + ' represent the quantities to determine. They are assumed to be real and nonnegative; no integrality is imposed.')
        q.para(('Maximize' if sens == 'MAX' else 'Minimize') + ' Z = ' + eq(C, names), 12, PURPLE, True)
        q.para('Each objective coefficient indicates the change in Z when its corresponding variable increases by one unit, with the others fixed.')
        q.heading('1.2  Constraints and feasible region')
        for i, (a, s, v) in enumerate(zip(A, signes, b)):
            q.para(f"{nom('C' + str(i + 1))} : {eq(a, names)} {signe(s)} {num(v)}", indent=10)
        q.para('The feasible region is the intersection of the constraints and nonnegativity conditions. The solution seeks the best Z in this set, if it is nonempty.')
        q.new('02  Conversion to standard form')
        q.para('The simplex method uses a system of equalities. If a right-hand side is negative, multiply the row by −1 and reverse the inequality. The introduced variables remain nonnegative.')
        for i, (a, s, v, row) in enumerate(zip(A, signes, b, std['tableau'])):
            sn = signe(s)
            sn = {'≤': '≥', '≥': '≤', '=': '='}[sn] if v < 0 else sn
            desc = {'≤': 'add a slack variable', '≥': 'subtract a surplus variable and add an artificial variable', '=': 'add an artificial variable'}[sn]
            q.heading(f'Constraint {i + 1} : {desc}')
            if v < 0:
                q.para('Normalization: multiply both sides by −1.')
            q.para(eq(row[:-1], std['noms']) + ' = ' + num(row[-1]), 11.3, PURPLE, True, 8)
        q.heading('2.1  Initial basis and computational objective')
        q.para('Initial basis: ' + ', '.join((nom(std['noms'][j]) for j in std['base'])) + '. Nonbasic variables are set to zero. Any artificial variables construct an initial basis, not a solution to the original model.')
        q.para('The solver maximizes ' + ('F = Z.' if sens == 'MAX' else 'F = −Z; the original Z value is restored at the end.'))
        if std['artificielles']:
            arts = ' + '.join((nom(std['noms'][j]) for j in std['artificielles']))
            if method == 'grand_m':
                q.para('Big M: maximize F − M(' + arts + '), where M is symbolically positive and dominant. Two objective rows represent the coefficient of M and the constant, compared in that order.')
            elif method == 'deux_phases':
                q.para('Phase I: minimize W = ' + arts + ' (equivalent to maximizing −W). If W = 0, artificial variables are removed and phase II optimizes F. If the minimum is strictly positive, no feasible solution to the original problem exists.')
            else:
                q.para('Classical simplex is unsuitable for this basis with artificial variables.')
        else:
            q.para('No artificial variables: the initial basis is feasible and optimization of F can begin directly.')
        q.new('03  Solution and simplex tableaux')
        q.para('Tableau convention: the objective row contains reduced costs Zj − Cj for the maximized objective. A negative coefficient permits improvement. The solver uses Dantzig’s rule: the most negative reduced cost. For MIN, F = −Z: this corresponds to the most positive cost in the direct MIN convention. Big M compares the coefficient of M, then the constant. If a basis repeats, Bland’s rule takes over; ratio ties are broken by the smallest basic index.')
        q.para('The ratio θ = b / a is computed only for strictly positive coefficients a in the entering column. The smallest feasible ratio determines the leaving row. Divide that row by pivot p, then eliminate the other coefficients in the column: Li ← Li − aᵢ Lj. Objective rows are also updated.')
        blocks = [max(1, math.ceil(len(s['noms']) / columns)) * max(1, math.ceil(len(s['tableau']) / row_budget)) for s in hist]
        indices = list(range(len(hist)))
        if sum(blocks) > 70 or len(hist) > 50:
            indices = []
            used = 0
            for i in range(len(hist) - 1):
                if used + blocks[i] + blocks[-1] > 70 or len(indices) >= 35:
                    break
                indices.append(i)
                used += blocks[i]
            if hist:
                indices.append(len(hist) - 1)
            q.callout('Abridged report for a large problem', f'{len(indices)} detailed tableaux out of {len(hist)} recorded, including the last. The others remain available in the application. This limit applies only to export.')
        if not hist:
            q.para('No tableau recorded. The method cannot establish a conclusion for this model with these settings.')
        for idx in indices:
            s = hist[idx]
            T = s['tableau']
            base = s['base']
            ns = s['noms']
            obj = s.get('objectifs', [])
            j = s.get('entrante')
            i = s.get('sortante')
            pivot = s.get('pivot')
            rat = s.get('rapports')
            q.ensure(65 if q.adaptive_pdf else 95 + 23 * (min(len(T), 16) + 1))
            q.heading(f"Tableau {idx}  |  {display(s['phase'])}")
            x = [0.0] * n
            for k, col in enumerate(base):
                if ns[col] in names:
                    x[names.index(ns[col])] = T[k][-1]
            q.para('Basis: ' + ', '.join((nom(ns[col]) for col in base)) + '. Original objective evaluated on decision variables: C · x = ' + num(produit(C, x)) + '.' + (' In an auxiliary phase, this point may not be feasible.' if s['phase'] in ('Phase I', 'Grand M', 'Nettoyage') else ''), 9.8)
            for start in range(0, len(ns), columns):
                cols = list(range(start, min(start + columns, len(ns))))
                rows = []
                for k, row in enumerate(T):
                    label = nom(ns[base[k]]) if k < len(base) else obj[k - len(base)] if k - len(base) < len(obj) else 'Objective'
                    label = {'Z transforme': 'F', 'Coefficient de M': 'M (coef.)', 'Constante': 'Const.'}.get(label, label)
                    rows.append([label] + [num(row[c]) for c in cols] + [num(row[-1])])
                if q.adaptive_pdf: q.ensure(75)
                if len(ns) > columns:
                    q.para(f'Columns {start + 1} to {cols[-1] + 1}; right-hand side repeated.', 9, MUTED)
                q.table(['Basis'] + [nom(ns[c]) for c in cols] + ['b'], rows, highlight=(i, 1 + cols.index(j)) if i is not None and j in cols else None, objective_from=len(base))
            if j is not None:
                if s['phase'] == 'Nettoyage':
                    q.para(f'{nom(ns[j])} enters to remove a zero artificial variable; this is not an ordinary improving pivot.')
                else:
                    q.para(f'Entering variable: {nom(ns[j])}. Coefficient(s) in objective rows: ' + ', '.join((num(T[k][j]) for k in range(len(base), len(T)))) + '. The choice favors the most negative reduced cost (Dantzig), except in Bland anti-cycling mode. In Big M, the coefficient of M takes priority.')
                    if rat is not None:
                        q.table(['Row', 'b', 'Entering a', 'θ'], [[nom(ns[c]), num(T[k][-1]), num(T[k][j]), 'Not eligible' if rat[k] is None else num(rat[k])] for k, c in enumerate(base)], highlight=(i, 3) if i is not None else None)
                        if i is None:
                            q.para('No strictly positive coefficient limits the entering variable: this direction is unbounded in the current tableau.', color=RED)
                if i is not None and pivot is not None:
                    q.para(f'Leaving variable: {nom(ns[base[i]])}. Pivot p = {num(pivot)}. ' + (f'Selected ratio: {num(rat[i])}. ' if rat is not None else '') + f'Normalize L{i + 1} by p, then eliminate the column from the other rows.')
                    if s.get('note') == 'Pivot trop petit pour la tolerance':
                        q.para('Pivot not performed: too small for the numerical tolerance.', color=RED)
                    else:
                        q.para('The column becomes a unit vector. The new basis is obtained by replacing the leaving variable with the entering variable.')
                        if len(ns) <= 6:
                            q.para(f'L{i + 1} new = L{i + 1} / {num(pivot)} = [' + ' ; '.join((num(v / pivot) for v in T[i])) + ']. The last term is the new right-hand side.', 9.5)
                            k = next((k for k in range(len(T)) if k != i and T[k][j] != 0), None)
                            if k is not None:
                                q.para(f'Elimination example: L{k + 1} new = L{k + 1} old − ({num(T[k][j])}) × L{i + 1} new. New right-hand side: {num(T[k][-1])} − ({num(T[k][j])}) × ({num(T[i][-1] / pivot)}) = {num(T[k][-1] - T[k][j] * T[i][-1] / pivot)}.', 9.5)
            elif s.get('note') == 'Tableau optimal de cette phase':
                q.para('No improving reduced cost remains: this tableau ends the current phase. For an auxiliary phase, the sum of artificial variables must still be checked.')
            if s.get('note') and s['note'] != 'Tableau optimal de cette phase':
                q.para('Solver note: ' + display(s['note']), 9.5, MUTED)
        q.new('04  Results and interpretation')
        q.callout(STATUTS.get(stat, stat), f"{METHODES.get(method, method)} · {r['pivots']} pivot(s).", GREEN if stat == 'optimal' else RED)
        if stat == 'optimal':
            x = r['x']
            q.heading('4.1  Reading the optimal solution')
            q.para('Basic decision variables take their right-hand-side values; nonbasic variables equal zero. The solution is:')
            q.para('x* = ' + point(x), 12, PURPLE, True)
            terms = ' + '.join((f'({num(c)}) × ({num(v)})' for c, v in zip(C, x)))
            q.para('Z* = ' + terms + ' = ' + num(r['z']), 12, PURPLE, True)
            q.heading('4.2  Checking constraints')
            q.para('Substitute the optimal value of each variable. For ≤, slack is b − Ax; for ≥, it is Ax − b. An equality must have zero residual within numerical tolerance. Zero slack means the constraint is binding.')
            rows = []
            for i, (a, s, v) in enumerate(zip(A, signes, b)):
                lhs = produit(a, x)
                sn = signe(s)
                gap = v - lhs if sn == '≤' else lhs - v if sn == '≥' else abs(lhs - v)
                tol = 1e-08 * max(1, abs(v))
                ok = gap >= -tol if sn != '=' else gap <= tol
                rows.append([nom('C' + str(i + 1)), num(lhs), sn, num(v), num(0 if abs(gap) <= tol else gap), 'Binding' if ok and abs(gap) <= tol else 'Satisfied' if ok else 'Check required'])
            q.table(['Constraint', 'Ax', 'Sign', 'b', 'Slack', 'Status'], rows)
            q.para('Decision values are nonnegative. The solver checked feasibility and the stopping condition; the last tableau is optimal for transformed objective F. The displayed value is the original Z.')
            if r.get('solutions_multiples') is True:
                q.para('Multiple optimal solutions: a second feasible solution ' + point(r['autre_solution']) + ' yields the same Z. By convexity, all points on the segment between the two solutions are also optimal.')
            elif r.get('solutions_multiples') is False:
                q.para('The solver found no other distinct optimal solution: the optimum is unique within the tolerance used.')
            else:
                q.para('Uniqueness of the optimum could not be established.')
        elif stat == 'irrealisable':
            w = None
            if hist and hist[-1]['phase'] in ('Phase I', 'Grand M'):
                w = -hist[-1]['tableau'][len(hist[-1]['base'])][-1]
            q.heading('4.1  Why no feasible solution exists')
            q.para('The auxiliary problem minimizes the sum W of artificial variables. A solution to the original model requires all these variables to be zero. The solver concludes that the minimum is strictly positive: no point satisfies all constraints simultaneously.')
            if w is not None:
                q.para('Minimum W = ' + num(w) + ' > 0. The auxiliary phase therefore cannot proceed to feasible optimization of Z.', 12, RED, True)
            certificat = False
            for i, (a, si, bi) in enumerate(zip(A, signes, b)):
                if signe(si) != '≥' or any((v < 0 for v in a)):
                    continue
                for j, (c, sj, bj) in enumerate(zip(A, signes, b)):
                    if signe(sj) != '≤' or bj < 0 or any((v < 0 for v in c)) or any((v > 0 and w == 0 for v, w in zip(a, c))):
                        continue
                    alpha = max([v / w for v, w in zip(a, c) if w > 0] + [0])
                    if alpha * bj < bi - 1e-08 * max(1, abs(bi)):
                        q.heading('Independent constraint verification')
                        q.para(f'Since variables are nonnegative, the left-hand side of C{i + 1} is bounded above by {num(alpha)} times that of C{j + 1}. But C{j + 1} imposes a bound of {num(bj)}: therefore {eq(a, names)} ≤ {num(alpha)} × {num(bj)} = {num(alpha * bj)}. However, C{i + 1} requires {eq(a, names)} ≥ {num(bi)}. Contradiction: these two constraints suffice to make the system infeasible.')
                        certificat = True
                        break
                if certificat:
                    break
            q.para('The values in the last tableau belong to the auxiliary problem. They are neither a feasible solution nor an optimal value of the original objective.')
        elif stat == 'non_borne':
            q.heading('4.1  Why the objective is unbounded')
            q.para('A feasible direction improves the objective indefinitely. The ratio test yields no leaving row for the entering column: there is no finite optimum.')
            if r.get('point_admissible') is not None and r.get('rayon') is not None:
                d = r['rayon']
                q.para('Starting point x₀ = ' + point(r['point_admissible']) + ' ; direction d = ' + point(d) + '.')
                q.para('For t ≥ 0, x(t) = x₀ + t d. Change in Z per unit of t: C · d = ' + num(produit(C, d)) + '. The objective tends to ' + ('−∞' if sens == 'MIN' else '+∞') + '.', 11, PURPLE, True)
        else:
            q.para('The solution process cannot certify an optimum. Correct the method or examine numerical and iteration limits before concluding.')
        if r.get('message') and stat != 'irrealisable':
            q.para('Diagnostic: ' + display(r['message']))
        if r.get('degenerescence'):
            q.para('Degeneracy encountered: at least one basic variable or feasible ratio was zero. A pivot may leave the objective unchanged; this alone does not imply multiple solutions.')
        if r.get('contraintes_redondantes'):
            q.para(f"{r['contraintes_redondantes']} redundant row(s) removed during artificial-variable cleanup.")
        q.new('05  Graphical analysis and conclusion')
        v = r.get('vues_graphiques') or {}
        if n == 2 and v.get('domaine'):
            q.heading('5.1  Feasible region and objective line')
            q.figure(v['domaine'], 'Figure 1. Constraint boundaries and the visible feasible region in the (x₁, x₂) plane.')
            q.v329_legend(v.get('legende', []), display)
            q.heading('Reading the boundaries')
            for i, (a, sg, vv) in enumerate(zip(A, signes, b)):
                parts = []
                if a[0] != 0:
                    parts.append('intersection with the x₁ axis: ' + point([vv / a[0], 0]))
                if a[1] != 0:
                    parts.append('intersection with the x₂ axis: ' + point([0, vv / a[1]]))
                if not parts:
                    parts.append('constant constraint, with no proper line')
                q.para(f'C{i + 1} : ' + eq(a, names) + ' = ' + num(vv) + ' ; ' + ' ; '.join(parts) + '.' + (' Negative intersections are outside the first quadrant.' if any((vv / k < 0 for k in a if k)) else ''), 9.5)
            q.para('Each line is obtained by replacing an inequality with an equality. The permitted side is determined by the constraint sign. The colored area represents only their visible intersection with x₁ ≥ 0 and x₂ ≥ 0; the window alone does not prove that the region is bounded.')
            if stat == 'optimal':
                q.para('The point ' + point(r['x']) + ' belongs to the region. The objective line C · x = ' + num(r['z']) + ' passes through this point. For a nonconstant linear function, level lines move in parallel until they reach the best feasible value; slope alone does not prove optimality.')
            elif stat == 'irrealisable':
                q.para('No common region is feasible: the imposed half-planes are incompatible. The solver diagnosis W > 0 confirms infeasibility; the drawing alone is not a general proof.')
            elif stat == 'non_borne':
                q.para('The window shows only part of the set. The improving direction certified by the tableau and ray explains the absence of a finite optimum.')
        elif n == 3 and v.get('domaine3d'):
            q.heading('5.1  Three-dimensional feasible region')
            q.figure(v['domaine3d'], 'Figure 1. Constraint planes and feasible region within the displayed positive box.')
            q.para('The display window does not certify boundedness. Colors identify the constraint planes.')
            q.v329_legend((v.get('geometrie3d') or {}).get('legend', []))
        elif n != 2:
            q.para('The model has ' + str(n) + ' variable(s). A two-dimensional representation of the region is omitted to avoid a misleading projection.')
        else:
            q.para('The feasible-region figure is unavailable.')
        if v.get('evolution'):
            q.ensure(380)
            q.heading('5.2  Evolution of the objective function')
            q.figure(v['evolution'], ('Figure 2.' if (n == 2 and v.get('domaine')) or (n == 3 and v.get('domaine3d')) else 'Figure 1.') + ' Value C · x at each recorded basis, in tableau order (not merely the pivot count).')
            q.para('The horizontal axis is the tableau index; the vertical axis is the original objective. During phase I or Big M, intermediate points may not satisfy the original model and the curve need not be monotonic. In the final phase, improving pivots change Z in the requested direction; a degenerate pivot may leave Z unchanged.')
            if hist:
                values = []
                for s in hist:
                    x = [0.0] * n
                    for k, j in enumerate(s['base']):
                        if s['noms'][j] in names:
                            x[names.index(s['noms'][j])] = s['tableau'][k][-1]
                    values.append(produit(C, x))
                if len(values) <= 16:
                    q.para('Successive values of C · x: ' + ' → '.join((num(vv) for vv in values)) + '.', 10, PURPLE, True)
                q.para('Reading the data: first tableau C · x = ' + num(values[0]) + '; last tableau C · x = ' + num(values[-1]) + '.' + (' This last value is not a feasible optimum of the original problem.' if stat != 'optimal' else ' This last value corresponds to Z*.'))
        q.heading('General conclusion')
        q.para({'optimal': 'The problem is solved: the solution is feasible and the optimal value is Z* = ' + num(r.get('z')) + '.', 'irrealisable': 'The model is infeasible. Review the incompatible constraints before seeking an optimum.', 'non_borne': 'The model permits unbounded improvement of the objective. Examine resource limits or missing constraints in particular.'}.get(stat, 'No optimum is certified; review the diagnosis before drawing a conclusion.'))
        q.para('Methodological note: numbers are rounded for readability; calculations use the precision of the NumPy solver. Conclusions are based on the returned numerical status, not the appearance of the graph.', 9, MUTED)
        q.flush()
    buf.seek(0)
    return buf
