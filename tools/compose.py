"""Composable graphics for learning-guide. Input is data only."""
import io,json,subprocess,ast,operator
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Polygon
from PIL import Image,ImageOps

colors=["#006da4","#be4d12","#147866","#7b4c9e","#24384d"]
def need(ok,msg):
    if not ok:raise ValueError(msg)

def relation(edges,direction="LR",cycle=False):
    import networkx as nx
    graph=nx.DiGraph()
    for src,dst,*_ in edges:
        need(not graph.has_edge(src,dst),"重复边，请合并标签 "+src+"→"+dst)
        graph.add_edge(src,dst)
    need(len(graph)>0 and nx.is_weakly_connected(graph),"关系有断点，请核对节点名称或拆成多张图")
    if cycle:need(not nx.is_directed_acyclic_graph(graph),"循环缺回路，请逐边核对")
    need(direction in ["LR","TB"] and 0<len(edges)<=40,"方向 LR/TB，复杂图请拆分")
    def quoted(s):
        need(type(s)==str and 0<len(s)<=80,"关系图标签应为短字符串")
        return json.dumps(s,ensure_ascii=False)
    code=['digraph G {graph [bgcolor="white",pad=.22,dpi=190,nodesep=.48,ranksep=.68,rankdir='+direction+
          ']; node [shape=box,margin=".18,.14",style="rounded,filled",fillcolor="#eff7fd",fontcolor="#173047",color="#136694",fontname="Microsoft YaHei",fontsize=15]; edge [fontname="Microsoft YaHei",fontsize=13,arrowsize=.8,color="#365a70",fontcolor="#a5410d"];']
    for a,b,*label in edges:
        need(len(label)<=1,"每条边为起点、终点、可选标签")
        code.append(quoted(a)+" -> "+quoted(b)+(" [label="+quoted(label[0])+"]" if label and label[0] else "")+";")
    proc=subprocess.run(["dot","-Tpng"],input=("\n".join(code)+"}").encode(),capture_output=True,check=True,timeout=15)
    im=Image.open(io.BytesIO(proc.stdout)).convert("RGBA")
    bg=Image.new("RGB",im.size,"white");bg.paste(im,mask=im.getchannel("A"))
    return ImageOps.expand(bg,border=(max(5,(260-bg.width)//2),max(5,(260-bg.height)//2)),fill="white")

def expression(expr,x):
    # No Python execution or access to files, attributes or builtins.
    need(isinstance(expr,str) and len(expr)<400,"表达式太长")
    funcs={k:getattr(np,k) for k in "sqrt exp log log10 sin cos tan abs arctan".split()}
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
    def visit(t):
        if isinstance(t,ast.Name) and t.id in ("x","pi"):return x if t.id=="x" else np.pi
        if isinstance(t,ast.Constant) and type(t.value) in (int,float):return np.float64(t.value)
        if isinstance(t,ast.UnaryOp) and type(t.op) in (ast.UAdd,ast.USub):
            return (-1 if isinstance(t.op,ast.USub) else 1)*visit(t.operand)
        if isinstance(t,ast.BinOp) and type(t.op) in ops:return ops[type(t.op)](visit(t.left),visit(t.right))
        if isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and t.func.id in funcs and len(t.args)==1 and not t.keywords:
            return funcs[t.func.id](visit(t.args[0]))
        raise ValueError("仅支持白名单数学表达式 "+expr)
    with np.errstate(all="raise"):
        return np.broadcast_to(visit(ast.parse(expr,mode="eval").body),x.shape)

def plot(axes,series,domain=None,scale="linear"):
    fig,ax=plt.subplots(figsize=(8,4.8),layout="constrained")
    need(scale in ["linear","logx","logy","loglog"],"未知坐标类型")
    need(len(axes)==2 and all(axes) and 0<len(series)<=6,"标明双轴、单位，每图最多六条线")
    logx=scale in ("logx","loglog")
    if logx:ax.set_xscale("log")
    if scale in ("logy","loglog"):ax.set_yscale("log")
    for i,(name,data) in enumerate(series.items()):
        if isinstance(data,str):
            need(domain and len(domain)==2 and domain[0]<domain[1],"公式须给出递增 domain")
            x=(np.geomspace if logx else np.linspace)(*domain,1201)
            y=expression(data,x)
        else:
            x,y=np.asarray(data,dtype=float).T
            need(len(x)>1,"至少两个点")
        need(np.isfinite([x,y]).all() and (not logx or min(x)>0) and
             (ax.get_yscale()!="log" or min(y)>0),"数值或对数定义域无效")
        ax.plot(x,y,label=name,lw=2.2,color=colors[i%5],marker=None if isinstance(data,str) else "o")
    ax.set(xlabel=axes[0],ylabel=axes[1])
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(alpha=.17,which="both");ax.legend(loc="best",framealpha=.95,fontsize=12)
    return fig

def scene(items):
    fig,ax=plt.subplots(figsize=(8,5))
    need(1<=len(items)<=100,"请拆分复杂示意图")
    ax.set_aspect("equal");ax.axis("off")
    texts=[]
    for i,(kind,coords,*style) in enumerate(items):
        color=colors[style[0] if style else 4]
        if kind=="angle":
            a,b,c,r,t=coords
            b=np.array(b,float)
            v,w=np.array(a)-b,np.array(c)-b
            need(0<r<min(np.linalg.norm(v),np.linalg.norm(w)),"角半径须短于两边")
            start,end=np.arctan2(v[1],v[0]),np.arctan2(w[1],w[0])
            sweep=(end-start+np.pi)%(2*np.pi)-np.pi
            phi=np.linspace(start,start+sweep,60)
            ax.plot(b[0]+r*np.cos(phi),b[1]+r*np.sin(phi),color=color,lw=1.8)
            mid=start+sweep/2
            texts.append(ax.text(*(b+1.52*r*np.array([np.cos(mid),np.sin(mid)])),t,ha="center",va="center",color=color))
        elif kind=="text":
            x,y,t=coords
            texts.append(ax.text(x,y,t,color=color,fontsize=14,ha="center",va="center"))
            ax.update_datalim([(x,y)])
        elif kind=="circle":
            x,y,r=coords;need(r>0,"半径为正")
            ax.add_patch(Circle((x,y),r,ec=color,lw=2,fc=color+"12"))
        elif kind=="polygon":
            ax.add_patch(Polygon(coords,ec=color,lw=2,fc=color+"18"))
        elif kind in ["line","dash","arrow","point"]:
            x,y=zip(*coords)
            if kind=="arrow":
                need(len(x)==2,"箭头需要两点")
                ax.annotate("",coords[1],coords[0],arrowprops=dict(arrowstyle="-|>",color=color,lw=2,shrinkA=0,shrinkB=0))
                ax.update_datalim(coords)
            else:ax.plot(x,y,{"line":"-","dash":"--","point":"o"}[kind],color=color,lw=2)
        else:raise ValueError("未知图元 "+kind)
    ax.autoscale_view();ax.margins(.12)
    fig.canvas.draw()
    boxes=[]
    for t in texts:
        box=t.get_window_extent().expanded(1.05,1.05)
        need(not any(box.overlaps(b) for b in boxes),"文字重叠 "+t.get_text())
        boxes.append(box)
    return fig

def render(spec):
    from nets import circuit
    fields=spec.copy()
    kind=fields.pop("kind")
    need(fields.pop("mode") in ["teach","question"],"mode")
    if kind=="关系":return relation(**fields)
    fig={"电路":circuit,"曲线":plot,"示意":scene}[kind](**fields)
    buf=io.BytesIO()
    fig.savefig(buf,dpi=180,bbox_inches="tight",pad_inches=.2,facecolor="white",transparent=False)
    plt.close(fig)
    return Image.open(buf).convert("RGB")
