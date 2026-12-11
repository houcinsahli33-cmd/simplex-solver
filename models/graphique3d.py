"""Presentation 3D only. Coordinates are clipped to a declared positive box."""
import base64
import io
from itertools import combinations, product
import numpy as np

COLORS = ['#e85ca8','#3678f5','#36b83d','#ef9137','#13a9bb','#9463dc','#d1a522']
PURPLE = '#7922e6'
EPS = 1e-8

def _unique(p):
    return np.unique(np.round(np.asarray(p,dtype=float).reshape(-1,3),10),axis=0)

def _face(points, normal):
    p=_unique(points)
    if len(p)<3:return p
    center=p.mean(axis=0); u=p[0]-center
    if np.linalg.norm(u)<EPS:return p[:1]
    u=u/np.linalg.norm(u); normal=normal/np.linalg.norm(normal); v=np.cross(normal,u)
    return p[np.argsort(np.arctan2((p-center)@v,(p-center)@u))]

def _plane(n,b):
    corners=np.array(list(product([0.,1.],repeat=3)))
    vals=corners@n-b; pts=list(corners[np.abs(vals)<=EPS])
    for i,j in combinations(range(8),2):
        if np.count_nonzero(corners[i]!=corners[j])==1 and vals[i]*vals[j]<0:
            pts.append(corners[i]+(corners[j]-corners[i])*vals[i]/(vals[i]-vals[j]))
    return _face(pts,n)

def geometry(A,b,signes,R):
    A=np.asarray(A,dtype=float).reshape(-1,3); b=np.asarray(b,dtype=float)
    signs=[str(s).replace('≤','<=').replace('≥','>=') for s in signes]
    # Use positive axis intercepts and known points to select a display box, not to certify boundedness.
    with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
        ratios=np.divide(b[:,None],A,out=np.zeros_like(A),where=A!=0)
    ratios=np.where(np.isfinite(ratios)&(ratios>0),ratios,0.)
    scale=np.maximum(1.,ratios.max(axis=0,initial=0.))
    for point in (getattr(R,'x',None),getattr(R,'point_admissible',None),getattr(R,'autre_solution',None)):
        if point is not None:scale=np.maximum(scale,np.asarray(point,dtype=float))
    original=scale*1.15
    candidate=original.copy()
    for row, rhs, sign in zip(A,b,signs):
        idx=np.flatnonzero(row)
        if len(idx)!=1:continue
        j=int(idx[0]); a=row[j]
        if sign=='=' or (sign=='<=' and a>0) or (sign=='>=' and a<0):
            upper=rhs/a
            if np.isfinite(upper) and upper>=0:
                candidate[j]=min(candidate[j],max(1.,upper*1.15))
    # Keep known feasible/optimal points and every previously intersecting plane.
    for point in (getattr(R,'x',None),getattr(R,'point_admissible',None),getattr(R,'autre_solution',None)):
        if point is not None:candidate=np.maximum(candidate,np.asarray(point,dtype=float)*1.05)
    def intersects(box):
        lo=np.minimum(A*box,0.).sum(axis=1);hi=np.maximum(A*box,0.).sum(axis=1)
        tol=1e-8*np.maximum(1.,np.abs(b))
        return (b>=lo-tol)&(b<=hi+tol)
    scale=candidate if np.all(~intersects(original)|intersects(candidate)) else original
    if not np.isfinite(scale).all():raise ValueError('3D window overflow')
    with np.errstate(over='ignore',invalid='ignore'):
        N=A*scale
    if not np.isfinite(N).all():raise ValueError('3D coefficient overflow')
    norm=np.maximum(np.max(np.abs(N),axis=1,initial=0),np.abs(b));norm=np.where(norm>0,norm,1.)
    N=N/norm[:,None]; B=b/norm
    H=list(-np.eye(3))+list(np.eye(3)); rhs=[0.]*3+[1.]*3
    planes=[]; legend=[]; en=False
    from colorsys import hsv_to_rgb
    from matplotlib.colors import to_hex
    for i,(n,d,sg) in enumerate(zip(N,B,signs)):
        color=COLORS[i] if i<len(COLORS) else to_hex(hsv_to_rgb((i*.61803398875)%1,.72,.84))
        label=f'C{i+1} : '+ ' + '.join(f'{v:g} x{k+1}' for k,v in enumerate(A[i]))+f' {sg} {b[i]:g}'
        pts=_plane(n,d) if np.linalg.norm(n)>EPS else np.empty((0,3))
        planes.append(dict(points=pts.tolist(),color=color,index=i+1))
        legend.append(dict(label=label,couleur=color,type='zone'))
        if sg in ('<=','='):H.append(n);rhs.append(d)
        if sg in ('>=','='):H.append(-n);rhs.append(-d)
    H=np.asarray(H);rhs=np.asarray(rhs)
    vertices=np.empty((0,3))
    if R.statut!='irrealisable':
        # Enumerate all intersections of three independent boundaries in the display box.
        # Equality duplicates are removed before enumeration.
        augmented=np.unique(np.round(np.column_stack((H,rhs)),13),axis=0)
        ids=np.array(list(combinations(range(len(augmented)),3)),dtype=int)
        for start in range(0,len(ids),4096):
            q=augmented[ids[start:start+4096]]; u,v,w=q[:,0,:3],q[:,1,:3],q[:,2,:3]
            vw=np.cross(v,w);wu=np.cross(w,u);uv=np.cross(u,v);det=np.einsum('ij,ij->i',u,vw)
            ok=np.abs(det)>1e-12
            if not ok.any():continue
            q=q[ok];p=(q[:,0,3,None]*vw[ok]+q[:,1,3,None]*wu[ok]+q[:,2,3,None]*uv[ok])/det[ok,None]
            p=p[np.isfinite(p).all(axis=1)];p=p[np.all(p@H.T<=rhs+EPS,axis=1)]
            if len(p):vertices=np.vstack((vertices,p))
        vertices=_unique(np.clip(vertices,0,1))
    faces=[];rank=0
    if len(vertices):
        rank=int(np.linalg.matrix_rank(vertices-vertices[0],tol=EPS))
        seen=set()
        for n,d in zip(H,rhs):
            if np.linalg.norm(n)<=EPS:continue
            mask=np.flatnonzero(np.abs(vertices@n-d)<=EPS*4)
            key=tuple(mask)
            if len(mask)>=3 and key not in seen and np.linalg.matrix_rank(vertices[mask]-vertices[mask[0]],tol=EPS)>=2:
                seen.add(key);faces.append(_face(vertices[mask],n).tolist())
        if rank==1:
            dist=np.sum((vertices[:,None]-vertices[None,:])**2,axis=2);i,j=np.unravel_index(np.argmax(dist),dist.shape)
            faces=[[vertices[i].tolist(),vertices[j].tolist()]]
    optimum=None
    if R.statut=='optimal' and R.x is not None:
        optimum=(np.asarray(R.x)/scale).tolist()
    return dict(scale=scale.tolist(),planes=planes,vertices=vertices.tolist(),faces=faces,rank=rank,optimum=optimum,z=float(R.z) if optimum is not None else None,legend=legend,status=R.statut)

def render(A,b,signes,R,langue='fr'):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    g=geometry(A,b,signes,R);en=langue=='en';scale=np.array(g['scale'])
    f=Figure(figsize=(7.8,6.2),facecolor='#faf8ff');FigureCanvasAgg(f)
    ax=f.add_subplot(111,projection='3d');ax.set_facecolor('#faf8ff')
    def draw(points,color,alpha):
        p=np.asarray(points,dtype=float).reshape(-1,3)*scale
        if len(p)>=3:ax.add_collection3d(Poly3DCollection([p],facecolor=color,edgecolor=color,alpha=alpha,linewidth=.8))
        elif len(p)==2:ax.plot(*p.T,color=color,alpha=max(alpha,.7))
        elif len(p)==1:ax.scatter(*p[0],color=color)
    for plane in g['planes']:draw(plane['points'],plane['color'],.17)
    for face in g['faces']:draw(face,PURPLE,.38)
    if g['vertices']:
        p=np.array(g['vertices'])*scale;ax.scatter(*p.T,color=PURPLE,s=13,depthshade=False)
    if g['optimum'] is not None:
        p=np.array(g['optimum'])*scale;ax.scatter(*p,color=PURPLE,edgecolor='white',s=85,depthshade=False)
        ax.text(*p,('Optimal solution' if en else 'Solution optimale')+'\n('+ ' ; '.join(f'{x:.5g}' for x in p)+f')\nZ = {g["z"]:.7g}',color=PURPLE,fontsize=9)
    ax.set(xlim=(0,scale[0]),ylim=(0,scale[1]),zlim=(0,scale[2]),xlabel='$x_1$',ylabel='$x_2$',zlabel='$x_3$')
    ax.set_box_aspect((1,1,1));ax.view_init(elev=24,azim=-55);ax.set_title('Visible feasible region (3D)' if en else 'Domaine admissible visible (3D)')
    f.subplots_adjust(left=.03,right=.95,bottom=.04,top=.92)
    buf=io.BytesIO();f.savefig(buf,format='png',dpi=120,facecolor=f.get_facecolor());f.clear()
    return g,'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
