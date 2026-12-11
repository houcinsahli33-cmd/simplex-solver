import unittest
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from models.simplex import resoudre, graphique
from models.presentation import style_graphique

class TestGraphV324(unittest.TestCase):
    def test_large_graph_exact_geometry(self):
        C=[40,50]; A=np.repeat([[3,1],[1,2],[1,1],[2,1],[1,3]],10,axis=0)
        b=np.array([base+i for base in (300,300,200,250,450) for i in range(10)])
        signs=['<=']*50
        R=resoudre(C,A,b,signs)
        np.testing.assert_allclose(R.x,[60,120]);self.assertAlmostEqual(R.z,8400)
        fig=graphique(C,A,b,signs,R,afficher=False)
        try:
            style_graphique(fig,C,R);fig.canvas.draw();ax=fig.axes[0]
            lines=[l for l in ax.lines if l.get_label().startswith('C') and ' :' in l.get_label()]
            self.assertEqual(len(lines),50);self.assertEqual(ax._v322_active,{1,11})
            self.assertGreater(ax.bbox.width/ax.bbox.height,1.4)
            self.assertGreater(len({str(l.get_color()) for l in lines}),40)
            for l,(a,c),rhs in zip(lines,A,b):
                np.testing.assert_allclose(a*np.asarray(l.get_xdata())+c*np.asarray(l.get_ydata()),rhs,atol=1e-7)
            self.assertEqual(len(ax.get_legend().get_texts()),len(ax.get_legend_handles_labels()[1]))
        finally:plt.close(fig)
