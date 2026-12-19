"""Route named nets between symbol anchors. Coordinates are integer routing tracks."""
from collections import defaultdict,Counter
from heapq import heappop,heappush
import random
import schemdraw as sd
import schemdraw.elements as el
import matplotlib.pyplot as plt

INK="#152f45"
def need(ok,msg):
    if not ok:raise ValueError(msg)

def path(start,tree,blocked,bounds):
    # Dijkstra, with a bend penalty. Every wire occupies every unit along it.
    q=[(0,start,(0,0),None)]
    prev={}
    while q:
        cost,p,heading,parent=heappop(q)
        state=(p,heading)
        if state in prev:continue
        prev[state]=parent
        if p in tree:
            result=[]
            while state:
                result.append(state[0])
                state=prev[state]
            return result
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            x,y=v=p[0]+dx,p[1]+dy
            if v in blocked or not(bounds[0]<=x<=bounds[1] and bounds[2]<=y<=bounds[3]):continue
            delta=1+6*(heading!=(0,0) and heading!=(dx,dy))
            heappush(q,(cost+delta,v,(dx,dy),state))
    return None

def route(nets,walls,bounds):
    rng=random.Random(31)
    order=sorted(nets,key=lambda n:len(nets[n]))
    sockets={p for pins in nets.values() for p in pins}
    for _ in range(12):
        blocked=set(walls)
        wires=[]
        dots=[]
        for net in order:
            pins=nets[net]
            pins=sorted(pins);tree={pins[0]};degree=Counter(pins)
            remaining=set(pins[1:])
            while remaining:
                p=min(remaining,key=lambda r:(min(abs(r[0]-x)+abs(r[1]-y) for x,y in tree),r))
                chain=path(p,tree,blocked|(sockets-tree-{p}),bounds)
                if chain is None:break
                remaining.remove(p)
                tree.update(chain)
                degree.update(chain[1:]);degree.update(chain[:-1])
                wires.append(chain)
            if remaining:break
            dots.extend(p for p,d in degree.items() if d>=3)
            blocked.update(tree)
        else:return wires,dots
        rng.shuffle(order)
    raise ValueError("无法无交叉布线，请调整元件列行或将复杂图按功能拆分。检查网络 "+str(net))

def basic_stage(parts):
    """Use native symbols for a follower or a two-element passive stage."""
    kinds=Counter(p[0].rstrip('|') for p in parts)
    if kinds not in [Counter(k.split()) for k in ('IN OUT OP','IN OUT GND R R','IN OUT GND R C')]:
        return
    devices={k:(ref,ns) for k,ref,ns,_,_ in parts}
    vi,(signal,)=devices['IN']
    vo,(output,)=devices['OUT']
    if len({signal,output,'0'})!=3:
        return
    d=sd.Drawing(show=False)
    d.config(color=INK,lw=1.8,fontsize=15)
    def line(a,b):
        d.add(el.Line().at(a).to(b))
    def port(pt,label,side):
        d.add(el.Dot(open=True).at(pt).label(label,loc=side,ofst=.18))
    if 'OP' in devices:
        ref,nets=devices['OP']
        if nets!=[output,signal,output]:
            return
        op=d.add(el.Opamp().right().anchor('in1').at((0,0)))
        left=(-1.65,op.in2.y)
        right=(4,op.out.y)
        port(left,vi,'left')
        line(left,op.in2)
        line(op.out,right)
        port(right,vo,'right')
        tap=(3,op.out.y)
        path=[op.in1,(-.75,0),(-.75,1.4),(3,1.4),tap]
        for a,b in zip(path,path[1:]):line(a,b)
        d.add(el.Dot().at(tap))
        fig,ax=plt.subplots(figsize=(7,4))
        d.draw(show=False,canvas=ax)
        ax.text(*op.center,ref,ha='center',va='center',fontsize=13,color=INK)
        ax.set(xlim=(-2.65,5),ylim=(-2,2),aspect='equal')
    else:
        if devices['GND'][1]!=['0']:return
        edges={frozenset(ns):(k.rstrip('|'),ref) for k,ref,ns,_,_ in parts if k.rstrip('|') in ('R','C')}
        series=edges.get(frozenset((signal,output)))
        shunt=edges.get(frozenset((output,'0')))
        if not series or not shunt:return
        symbols={'R':el.ResistorIEC,'C':el.Capacitor}
        port((0,0),vi,'left')
        d.add(symbols[series[0]]().at((0,0)).to((3,0)).label(series[1]))
        line((3,0),(5,0))
        port((5,0),vo,'right')
        d.add(el.Dot().at((3,0)))
        d.add(symbols[shunt[0]]().at((3,0)).down().length(2.1))
        d.add(el.Ground().at((3,-2.1)))
        fig,ax=plt.subplots(figsize=(7,4))
        d.draw(show=False,canvas=ax)
        ax.text(3.5,-1.05,shunt[1],ha='left',va='center',fontsize=15,color=INK)
        ax.set(xlim=(-1,6),ylim=(-3.15,1.1),aspect='equal')
    ax.axis('off')
    return checked(fig,d)


def amplifier(parts):
    """Compact layout only for the two exact single-stage resistor networks."""
    if Counter(p[0].rstrip('|') for p in parts)!=Counter(['OP','IN','OUT','GND','R','R']):
        return
    devices={k:(ref,ns) for k,ref,ns,_,_ in parts}
    u,(minus,plus,out)=devices['OP']
    vi,(signal,)=devices['IN']
    vo,(output,)=devices['OUT']
    if output!=out or devices['GND'][1]!=['0'] or len({minus,out,signal,'0'})!=4:
        return
    if plus not in ('0',signal):
        return
    inv=plus=='0'
    resistors={frozenset(ns):ref for k,ref,ns,_,_ in parts if k.rstrip('|')=='R'}
    rf=resistors.get(frozenset([minus,out]))
    r=resistors.get(frozenset([minus,signal if inv else '0']))
    if not rf or not r:
        return
    d=sd.Drawing(show=False)
    d.config(color=INK,lw=1.8,fontsize=15)
    op=d.add(el.Opamp().anchor('in1').at((0,0)).right())
    a,b,z=op.in1,op.in2,op.out
    tap=(-.85,a.y)
    branch=(z.x+.75,z.y)
    def line(start,end):
        need(start[0]==end[0] or start[1]==end[1],"运放外部走线应正交")
        d.add(el.Line().at(start).to(end))
    def port(pt,label,side):
        d.add(el.Dot(open=True).at(pt).label(label,loc=side,ofst=.18))
    need(a.y>b.y and tap[0]<a.x and branch[0]>z.x,"运放引脚方向异常")
    line(tap,a)
    line(z,(4,z.y))
    port((4,z.y),vo,'right')
    line(tap,(tap[0],1.6))
    d.add(el.ResistorIEC().at((tap[0],1.6)).to((branch[0],1.6)).label(rf))
    line((branch[0],1.6),branch)
    for pt in (tap,branch):
        d.add(el.Dot().at(pt))
    left=(-3.6,a.y)
    d.add(el.ResistorIEC().at(left).to(tap).label(r))
    if inv:
        port(left,vi,'left')
        line(b,(tap[0],b.y))
        d.add(el.Ground().at((tap[0],b.y)))
    else:
        d.add(el.Ground().at(left))
        line((-3.6,b.y),b)
        port((-3.6,b.y),vi,'left')
    fig,ax=plt.subplots(figsize=(8,4.6))
    d.draw(show=False,canvas=ax)
    ax.text(*op.center,u,ha='center',va='center',fontsize=13,color=INK)
    ax.set(xlim=(-4.6,5),ylim=(-2.25,2.45),aspect='equal')
    ax.axis('off')
    return checked(fig,d)


def circuit(parts,joins=None,context=""):
    from figure_audit import validate_parts
    # Verify independent pin constraints before choosing a layout.
    names={"OP":["-","+","OUT"],"NPN":["B","C","E"],"PNP":["B","C","E"],
           "NMOS":["G","D","S"],"PMOS":["G","D","S"]}
    if all(len(a)==4 for a in parts):
        # A partition of pins defines every net once, without redundant names.
        mapping={"GND":"0"}
        for i,group in enumerate(joins or []):
            need(type(group)==list and len(group)>=2,"每个网络列出至少两个引脚")
            for pinname in group:
                if pinname=="GND":continue
                need(pinname not in mapping,"相同引脚只出现一次，请将其所在两组合并："+pinname)
                mapping[pinname]="0" if "GND" in group else "net"+str(i)
        full=[]
        for k,ref,c,r in parts:
            ids=[ref+"."+a for a in names.get(k,["1","2"])]
            if k in ("IN","OUT"):ids=[ref]
            if k=="GND":ids=["GND"]
            need(all(a in mapping for a in ids),"遗漏引脚 "+str([a for a in ids if a not in mapping]))
            full.append([k,ref,[mapping[a] for a in ids],c,r])
        parts=full
    need(all(len(a)==5 for a in parts),"统一用 [符号,位号,列,行]")
    pins={"GND":"0"}
    for k,ref,ns,c,r in parts:
        if k in ("IN","OUT"):pins[ref]=ns[0]
        for pinid,n in zip(names.get(k,["1","2"]),ns):pins[ref+"."+pinid]=n
    for group in joins or []:
        need(type(group)==list and len(group)>1 and all(p in pins for p in group),"核对引脚名 "+str(group))
        need(len({pins[p] for p in group})==1,"题意要求同网，实际不符 "+str({p:pins[p] for p in group}))
    parts=[list(item) for item in parts]
    need(len({tuple(o[3:]) for o in parts})==len(parts),"网格重叠，每格只放一个元件")
    need(len({p[1] for p in parts if p[0]!="GND"})==sum(p[0]!="GND" for p in parts),"非地元件位号不能重复")
    for kind,ref,ns,c,r in parts:
        need(isinstance(ref,str) and 0<len(ref)<=7 and ref.isprintable(),f"短位号 {ref}")
        need(type(ns)==list and len(ns)==(1 if kind in ("IN","OUT","GND") else len(names.get(kind,["1","2"]))),f"{ref} 引脚数量不符")
        need(all(type(i)==int and -12<=i<=12 for i in [c,r]),"列行须为 -12 到 12 的整数")
    validate_parts(parts,context)
    compact=basic_stage(parts) or amplifier(parts)
    if compact is not None:return compact
    # Place bridges across an amplifier above it, orient their ends toward the nodes.
    for k,ref,ns,c,r in parts:
        if k!="OP" or len(ns)!=3:continue
        for item in parts:
            tag,_,ends,u,v=item
            if tag.rstrip("|") not in ("R","C","L") or len(ends)!=2:continue
            if ns[2] in ends and ns[0] in ends and ns[0]!=ns[2] and ns[0]!="0":
                if v>=r or u!=c:
                    row=r-1
                    while any(o[3:]==[c,row] for o in parts):row-=1
                    item[3:]=[c,row]
                item[0]=tag.rstrip("|")
                # Passive device is symmetric. Preserve electrical pin identity in the source.
                item[2]=[ns[0],ns[2]]

    # Align isolated ground and passive load with their single active device.
    def vacant(c,r):
        return not any(o[3:]==[c,r] for o in parts)
    for item in parts:
        k,ref,ns,c,r=item
        if k=="GND":
            links=[o for o in parts if o[0]!="GND" and "0" in o[2]]
            if len(links)==1:
                u,v=links[0][3:]
                if vacant(u,v+1):item[3:]=[u,v+1]
        if k in ("R","C","L"):
            for ends in (ns,ns[::-1]):
                supply=[o for o in parts if o[0]=="IN" and o[2]==[ends[0]]]
                devices=[o for o in parts if o[0] in ("NPN","NMOS") and o[2][1]==ends[1]]
                if len(supply)==len(devices)==1:
                    u,v=devices[0][3:]
                    if vacant(u,v-1) and vacant(u,v-2) and v>=-10:
                        item[0]=k+"|";item[2]=ends;item[3:]=[u,v-1]
                        supply[0][3:]=[u,v-2]
    # Remove empty tracks.
    for axis in (3,4):
        index={v:i for i,v in enumerate(sorted({o[axis] for o in parts}))}
        for o in parts:
            need(type(o[axis])==int,"列行须为整数")
            o[axis]=index[o[axis]]
    need(1<=len(parts)<=36,"每图 1–36 个元件，必要时拆图")
    d=sd.Drawing(show=False,color=INK,lw=1.8)
    nets=defaultdict(list);walls=set();labels=[];stubs=[];cells=set();refs=set()
    def block(x,y,w,h):
        walls.update((a,b) for a in range(x-w,x+w+1) for b in range(y-h,y+h+1))
    def pin(net,a,u,v):
        need(isinstance(net,str) and net.strip()==net and net,"网络名不可空")
        nets[net].append((u,v))
        need(min(abs(a[0]-u/5),abs(a[1]-v/5))<.001,"引脚朝向与布线不符，请核对 "+ref)
        stubs.append((tuple(a),(u/5,v/5)))
    types={"R":"ResistorIEC","C":"Capacitor","L":"Inductor","D":"Diode","V":"SourceV","I":"SourceI","AC":"SourceSin"}
    for kind,ref,ns,col,row in parts:
        need(all(type(i)==int and -12<=i<=12 for i in [col,row]),"列行须为 -12 到 12 的整数")
        need((col,row) not in cells,f"{ref} 网格重叠")
        cells.add((col,row))
        need(type(ns)==list and all(isinstance(n,str) for n in ns),"网络用字符串数组")
        need(isinstance(ref,str) and 0<len(ref)<=7 and ref.isprintable(),f"短位号 {ref}")
        if kind!="GND":
            need(ref not in refs,"重复位号 "+ref);refs.add(ref)
        x,y=20*col,-18*row
        X,Y=x/5,y/5
        if kind=="GND":
            need(ns==["0"],'地只接 ["0"]')
            d+=el.Ground().at((X,Y))
            pin("0",(X,Y),x,y+3);block(x,y-1,3,3)
            continue
        if kind in ("IN","OUT"):
            need(len(ns)==1,"端口一个网络")
            peers=[o for o in parts if ns[0] in o[2] and o[1]!=ref]
            if len(peers)==1 and peers[0][3]==col and peers[0][4]>row:
                labels.append((X,Y,ref));block(x,y,6,2)
                pin(ns[0],(X,Y-.48),x,y-4)
                d+=el.Dot(open=True,radius=.075).at((X,Y-.48))
                continue
            sign=1 if kind=="IN" else -1
            if peers and all(o[3]<col for o in peers):sign=-1
            if peers and all(o[3]>col for o in peers):sign=1
            block(x,y,6,2)
            labels.append((X,Y,ref))
            pin(ns[0],(X+sign*1.03,Y),x+sign*7,y)
            d+=el.Dot(open=True,radius=.075).at((X+sign*1.03,Y))
            continue
        if kind=="OP":
            need(len(ns)==3,"OP 引脚为负、正、输出")
            a=el.Opamp().right().scale(.96).at((X-1,Y));d+=a
            block(x,y,8,7)
            for n,pt,u,v in zip(ns,[a.in1,a.in2,a.out],[-9,-9,9],[3,-3,0]):
                pin(n,pt,x+u,y+v)
            labels.append((X-.26,Y,ref))
            continue
        if kind in ("NPN","PNP","NMOS","PMOS"):
            need(len(ns)==3,"B,C,E 或 G,D,S")
            fet=kind.endswith("MOS")
            if fet:
                a=(el.NFet if kind=="NMOS" else el.PFet)().right().reverse().at((X+.6,Y+.75))
                d+=a;pts=[a.gate,a.drain,a.source]
            else:
                a=(el.BjtNpn if kind=="NPN" else el.BjtPnp)().right().at((X-.7516666666666667,Y))
                d+=a;pts=[a.base,a.collector,a.emitter]
            if fet:
                labels.extend([(X-1.16,Y-.37,"G"),(X+.98,pts[1].y,"D"),(X+.98,pts[2].y,"S")])
            block(x,y,7,6)
            pin(ns[0],pts[0],x-8,y)
            for n,pt in zip(ns[1:],pts[1:]):
                pin(n,pt,round(pt.x*5),y+(7 if pt.y>Y else -7))
            labels.append((X+(.98 if not fet else -.98),Y+.59,ref))
            continue
        vertical=kind.endswith("|")
        name=kind.rstrip("|")
        cls=getattr(el,types.get(name,name),None)
        need(isinstance(cls,type) and issubclass(cls,el.Element2Term) and not name.startswith("_"),"需要双端元件或专门的多脚符号 "+kind)
        need(len(ns)==2 and ns[0]!=ns[1],f"{ref} 需要两个不同网络")
        a=cls()
        if vertical:
            a.at((X,Y+1.35)).down().length(2.7)
            labels.append((X+1.02,Y,ref));block(x,y,7,7)
            ends=[(x,y+8),(x,y-8)]
        else:
            a.at((X-1.35,Y)).right().length(2.7)
            labels.append((X,Y+.87,ref));block(x,y,7,6)
            ends=[(x-8,y),(x+8,y)]
        d+=a
        for n,pt,(u,v) in zip(ns,[a.start,a.end],ends):pin(n,pt,u,v)
    need(max(x for x,y in cells)-min(x for x,y in cells)<=7 and max(y for x,y in cells)-min(y for x,y in cells)<=6,"网格过大，请拆图")
    need(all(len(p)>1 for p in nets.values()),"每网至少两个端点，电源用 IN，地用 0 加 GND。悬空网络 "+str([n for n,p in nets.items() if len(p)<2]))
    need("0" not in nets or any(p[0]=="GND" for p in parts),"0 网络缺 GND")
    # Multiple ground symbols represent the same electrical reference.
    grounds={(20*c,-18*r+3) for k,_,_,c,r in parts if k=="GND"}
    if len(grounds)>1:
        zero=nets.pop("0")
        groups={g:[g] for g in sorted(grounds)}
        for p in zero:
            if p not in grounds:groups[min(groups,key=lambda g:abs(g[0]-p[0])+abs(g[1]-p[1]))].append(p)
        for g,group in groups.items():
            need(len(group)>1,"多余的地符号，请移除或调整位置")
            nets[g]=group
    xs,ys=zip(*walls)
    bounds=min(xs)-8,max(xs)+8,min(ys)-8,max(ys)+8
    wires,dots=route(nets,walls,bounds)
    fig,ax=plt.subplots(figsize=(10,6),dpi=160)
    d.draw(show=False,canvas=ax)
    for a,b in stubs:ax.plot(*zip(a,b),lw=1.8,color=INK,solid_capstyle="round")
    for chain in wires:
        ax.plot(*zip(*[(x/5,y/5) for x,y in chain]),lw=1.8,color=INK,solid_capstyle="round")
    for x,y in dots:ax.plot(x/5,y/5,"o",ms=6,color=INK)
    for x,y,t in labels:ax.text(x,y,t,ha="center",va="center",fontsize=13,color=INK)
    ax.axis("off");ax.set_aspect("equal")
    ax.relim();ax.autoscale(enable=True,tight=True)
    x1,x2=ax.get_xlim();y1,y2=ax.get_ylim()
    ax.set(xlim=(x1-1.1,x2+1.1),ylim=(y1-1.1,y2+1.1))
    fig.set_size_inches((x2-x1+2.2)*.76,(y2-y1+2.2)*.76)
    return checked(fig,d)


def checked(fig,drawing):
    from figure_audit import validate_geometry
    try:
        validate_geometry(fig,drawing)
        return fig
    except Exception:
        plt.close(fig)
        raise
