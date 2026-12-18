"""White teaching diagrams. python lesson.py spec.json | --check image.png ..."""
import json, sys, warnings, io, re
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import numpy as np
from PIL import Image

warnings.filterwarnings("error", message="Glyph .*missing.*")
mpl.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],
    "font.size":15,"axes.unicode_minus":False,"savefig.transparent":False,
    "figure.facecolor":"white","axes.facecolor":"white","text.color":"#173047"})
ink, blue, orange = "#173047", "#0069a6", "#bc4b13"

def require(ok,msg):
    if not ok: raise ValueError(msg)

def draw(d):
    k=d["kind"]
    q=d["mode"]=="question"
    require(d["mode"] in ("question","teach"),"mode")
    fields={"inv":[],"noninv":[],"follower":[],"divider":[],"rc":[],
            "flow":["steps"],"transfer":["gain","limit"],"sine":["gain","mv","hz"]}
    require(set(d)==set(["mode","kind"]+fields[k]),"字段不匹配 "+k)
    require(not q or k not in ("transfer","sine"),"结果曲线只用于讲解")
    labels=[]
    def wire(*pts,c=ink):
        ax.plot(*zip(*pts),color=c,lw=2.1,solid_capstyle="round",zorder=2)
    def label(x,y,t,c=ink):
        labels.append(ax.text(x,y,t,ha="center",va="center",color=c,zorder=5))
    def dot(x,y,c=ink):
        ax.add_patch(Circle((x,y),.075,color=c,zorder=4))
    def ground(x,y):
        for i,w in enumerate((.29,.18,.07)):
            wire((x-w,y-i*.10),(x+w,y-i*.10))
    def resistor(x,y,t,vertical=False):
        if vertical:
            ax.add_patch(plt.Rectangle((x-.14,y-.59),.28,1.18,ec=ink,fc="white",lw=2,zorder=3))
            label(x+.65,y,t)
        else:
            ax.add_patch(plt.Rectangle((x-.59,y-.14),1.18,.28,ec=ink,fc="white",lw=2,zorder=3))
            label(x,y+.47,t)
    def arrow(x,y):
        ax.annotate("",(x+.56,y),(x-.56,y),arrowprops=dict(arrowstyle="-|>",lw=1.6,color=orange))
        label(x,y-.31,"$I$",orange)
    def canvas(w,h):
        f,a=plt.subplots(figsize=(w,h),dpi=180)
        f.subplots_adjust(0,0,1,1)
        a.set(xlim=(0,w),ylim=(0,h),aspect="equal")
        a.axis("off")
        return f,a
    if k in ("inv","noninv","follower"):
        fig,ax=canvas(9,5)
        # Independent input stubs. Branches are outside the triangle.
        ax.add_patch(Polygon([(4.5,1),(4.5,3.5),(6.7,2.25)],fc="white",ec=ink,lw=2.1))
        wire((3.3,2.85),(4.5,2.85))
        wire((3.3,1.65),(4.5,1.65))
        label(4.79,2.85,"$-$");label(4.79,1.65,"$+$")
        wire((6.7,2.25),(8.25,2.25));label(8.22,2.62,"$V_{out}$")
        wire((3.3,2.85),(3.3,4.05),(7.42,4.05),(7.42,2.25),c=ink if q else blue)
        dot(7.42,2.25)
        if k!="follower":
            resistor(5.35,4.05,"$R_f$")
            wire((.9,2.85),(3.3,2.85));dot(3.3,2.85)
            resistor(2,2.85,"$R_{in}$" if k=="inv" else "$R_g$")
        if k=="inv":
            label(.9,3.32,"$V_i$")
            wire((.9,2.85),(.9,2.07));wire((.9,1.23),(.9,.7))
            ax.add_patch(Circle((.9,1.65),.42,fill=False,ec=ink,lw=2))
            x=np.linspace(-.29,.29,100)
            ax.plot(.9+x,1.65-.13*np.sin(x*np.pi/.29),color=ink,lw=1.7)
            ground(.9,.7);wire((3.3,1.65),(3.3,.7));ground(3.3,.7)
            if not q:
                arrow(2,2.39);arrow(5.42,3.68)
                label(3.83,2.47,"$V_-$",blue)
        else:
            if k=="noninv":
                wire((.9,2.85),(.9,2.4));ground(.9,2.4)
            wire((1.55,1.65),(3.3,1.65));label(1.14,1.65,"$V_i$")
    elif k in ("rc","divider"):
        fig,ax=canvas(7,4)
        wire((1,2.85),(5.9,2.85));resistor(2.55,2.85,"$R$" if k=="rc" else "$R_1$")
        label(.65,2.85,"$V_i$");label(6.35,2.85,"$V_o$");dot(4.3,2.85)
        if k=="rc":
            wire((4.3,2.85),(4.3,1.85));wire((4.3,1.61),(4.3,.6))
            for y in [1.85,1.61]: wire((3.91,y),(4.69,y))
            label(5,1.73,"$C$")
        else:
            wire((4.3,2.85),(4.3,.6));resistor(4.3,1.73,"$R_2$",True)
        ground(4.3,.6)
    elif k=="flow":
        steps=d["steps"]
        require(type(steps)==list and 2<=len(steps)<=5,"2–5 steps")
        fig,ax=canvas(2.65*len(steps),1.65)
        for i,t in enumerate(steps):
            require(type(t)==str and 0<len(t)<=8 and t.isprintable() and "$" not in t,"短标签")
            x=1.325+i*2.65
            ax.add_patch(plt.Rectangle((x-1,.38),2,.89,ec=blue,fc="#eff8ff",lw=1.6))
            label(x,.825,t)
            if i:ax.annotate("",(x-1,.825),(x-1.65,.825),arrowprops=dict(arrowstyle="->",color=ink,lw=2))
    else:
        for key in fields[k]:
            require(type(d[key]) in (float,int) and 1e-9<=abs(d[key])<=1e10 and
                    (d[key]>0 or key=="gain" and k=="sine"),key)
        g=d["gain"]
        if k=="transfer":
            fig,ax=plt.subplots(figsize=(8,4.4),dpi=180,layout="constrained")
            v=d["limit"]; b=v/g*1e6
            x=np.linspace(-2*b,2*b,801)
            ax.plot(x,np.clip(g*x*1e-6,-v,v),color=blue,lw=2.4)
            for sign in (-1,1):
                ax.plot([sign*b]*2,[0,sign*v],"--",color=orange)
                ax.plot(sign*b,sign*v,"o",color=orange)
            ax.set(xticks=[-2*b,-b,0,b,2*b],yticks=[-v,0,v],ylim=(-1.27*v,1.27*v),
                   xlabel="差模输入 $V_+ - V_-$ (µV)",ylabel="输出 (V)")
        else:
            fig,axes=plt.subplots(2,1,sharex=True,figsize=(8,4.7),dpi=180,layout="constrained")
            x=np.linspace(0,2,1001)
            for ax,a,c,t in zip(axes,[d["mv"],g*d["mv"]],[blue,orange],["输入","输出"]):
                ax.plot(x*1000/d["hz"],a*np.sin(2*np.pi*x),color=c,lw=2.2)
                ax.set_ylabel(t+" (mV)")
            ax.set_xlabel("时间 (ms)")
        for ax in fig.axes:
            ax.grid(alpha=.18);ax.axhline(0,color=ink,lw=.8)
            ax.spines[["top","right"]].set_visible(False)
    fig.canvas.draw()
    boxes=[]
    for obj in labels:
        box=obj.get_window_extent().expanded(1.06,1.06)
        require(fig.bbox.contains(*box.min) and fig.bbox.contains(*box.max)
                and not any(box.overlaps(b) for b in boxes),"标签重叠或越界")
        boxes.append(box)
    buf=io.BytesIO()
    fig.savefig(buf,format="png",facecolor="white",transparent=False)
    plt.close(fig)
    return Image.open(buf).convert("RGB")

NAMES={'反相放大器': 'inv', '同相放大器': 'noninv', '电压跟随器': 'follower', '电阻分压': 'divider', 'RC低通': 'rc', '开环传输': 'transfer', '正弦波形': 'sine', '流程': 'flow'}

