"""Présentation uniquement : ne modifie pas le solveur ni la géométrie calculée."""
import base64
import io
import math
import textwrap

NAVY = '#101638'
PURPLE = '#7428e8'
BG = '#faf8ff'
GRID = '#e1d8f7'
PALETTE = ['#7528ed', '#f28b22', '#009c86', '#2483e5', '#e04a8b', '#94712a', '#5964ae']


def style_graphique(fig, C, R):
    from matplotlib.ticker import MaxNLocator
    from matplotlib.colors import to_rgba
    from matplotlib.collections import PathCollection
    import matplotlib.patheffects as pe
    fig.set_facecolor(BG)
    fig.suptitle('Simplex Solver | Représentation graphique', color=NAVY,
                 fontsize=15, fontweight='bold')
    for ax in fig.axes:
        ax.set_facecolor(BG)
        ax.set_axisbelow(True)
        ax.grid(True, color=GRID, linewidth=.7, alpha=.95)
        ax.tick_params(colors=NAVY, labelsize=9, length=3)
        ax.xaxis.label.set_color(NAVY); ax.yaxis.label.set_color(NAVY)
        ax.title.set_color(NAVY); ax.title.set_fontweight('bold')
        for side in ('top','right'): ax.spines[side].set_visible(False)
        for side in ('bottom','left'):
            ax.spines[side].set_color(NAVY); ax.spines[side].set_linewidth(1.2)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=7))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=7))
        ax.margins(x=.06, y=.12)
    if len(C)==2:
        ax=fig.axes[0]
        ax.set(xlabel=r'$x_1$', ylabel=r'$x_2$', title='Domaine admissible')
        for i,line in enumerate(ax.lines):
            label=line.get_label()
            if label.startswith('C') and ' :' in label:
                line.set_color(PALETTE[i%len(PALETTE)]); line.set_linewidth(2)
                line.set_zorder(3)
            elif label.startswith('Droite objectif'):
                line.set_color('#33334f'); line.set_alpha(.95); line.set_linewidth(1.5); line.set_linestyle('--')
            elif label.startswith('Domaine'):
                line.set_color(PURPLE); line.set_linewidth(4.5)
                line.set_solid_capstyle('round'); line.set_zorder(5)
                # A feasible segment has no area: a halo emphasizes the exact line.
                line.set_path_effects([pe.Stroke(linewidth=9, foreground=to_rgba(PURPLE,.24)), pe.Normal()])
        for patch in ax.patches:
            if patch.get_label().startswith('Domaine'):
                patch.set_alpha(None);patch.set_facecolor(to_rgba(PURPLE,.32));patch.set_edgecolor(to_rgba(PURPLE,.90));patch.set_linewidth(1.7);patch.set_zorder(2)
        for item in ax.collections:
            if not isinstance(item,PathCollection):continue
            label=item.get_label()
            if label.startswith(('Optimum','Point admissible')):
                item.set_facecolor(PURPLE);item.set_edgecolor('white');item.set_linewidth(1.6);item.set_sizes([105]);item.set_zorder(7);item.set_clip_on(False)
        # Axis tips are decoration only; original numeric limits remain unchanged.
        for xy,xytext in [((1.025,0),(.985,0)),((0,1.035),(0,.98))]:
            ax.annotate('',xy=xy,xytext=xytext,xycoords='axes fraction',annotation_clip=False,
                        arrowprops={'arrowstyle':'-|>','color':NAVY,'lw':1.2,'mutation_scale':12})
        if R.x is not None and R.statut=='optimal':
            x,y=R.x; xlim=ax.get_xlim(); ylim=ax.get_ylim()
            dx=-13 if x>xlim[1]*.58 else 13; dy=-18 if y>ylim[1]*.73 else 17
            ax.annotate(f'Solution optimale\n({x:.5g} ; {y:.5g})', (x,y),xytext=(dx,dy),textcoords='offset points',
                        ha='right' if dx<0 else 'left',va='top' if dy<0 else 'bottom',fontsize=9,color='#4611aa',fontweight='bold',
                        bbox={'boxstyle':'round,pad=.42','fc':'#f4ebff','ec':PURPLE,'lw':1.1},
                        arrowprops={'arrowstyle':'->','color':PURPLE,'lw':1.2},zorder=10,annotation_clip=False)
        ax.legend(loc='best',fontsize=7,facecolor=BG,edgecolor=GRID,framealpha=.96)
    ax=fig.axes[-1]
    ax.set_title('Évolution de la valeur objectif')
    ax.set_xlabel('Tableaux successifs'); ax.set_ylabel('Objectif original C · x')
    ax.xaxis.set_major_locator(MaxNLocator(integer=True,nbins=8))
    for line in ax.lines:
        if line.get_label()=='C · x de la base':
            line.set_color(PURPLE);line.set_linewidth(2.4);line.set_markerfacecolor(PURPLE);line.set_markeredgecolor('white');line.set_markersize(7)
        else:line.set_color('#b8a2e8')
    if ax.get_legend_handles_labels()[0]:ax.legend(facecolor=BG,edgecolor=GRID,fontsize=8)
    fig.tight_layout(rect=(0,0,1,.93))



def rapport_pdf(*args, **kwargs):
    from models.rapport_academique import rapport_pdf as generate
    return generate(*args, **kwargs)
