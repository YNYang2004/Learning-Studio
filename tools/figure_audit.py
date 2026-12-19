"""Check the actual Matplotlib layout before exporting a circuit."""
import re
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg

def validate_parts(parts, title=''):
    for kind,ref,nets,*_ in parts:
        symbol=kind.rstrip('|')
        prefix=re.fullmatch(r'(R|C|L|D|Q|U)\d+',ref,re.I)
        family={'R':'R Resistor ResistorIEC','C':'C Capacitor Capacitor2 CapacitorPolarized',
                'L':'L Inductor Inductor2','D':'D Diode Zener LED Schottky',
                'Q':'NPN PNP NMOS PMOS','U':'OP'}
        if prefix and symbol not in ('IN','OUT','GND'):
            allowed=family[prefix[1].upper()].split()
            known={k for group in family.values() for k in group.split()}
            if symbol in known and symbol not in allowed:
                raise ValueError(f'{ref} 位号与元件符号 {symbol} 不一致')
        if symbol=='OP':
            if len(nets)!=3 or nets[0]==nets[1]:
                raise ValueError(f'{ref} 运放正负输入缺失或短接')
            inv='反相放大器' in title
            non='同相放大器' in title
            if inv!=non and nets[int(non)]=='0':
                raise ValueError(f'{ref} 信号输入直接接地，请核对正负端')
            if inv!=non and len(parts)==6 and sum(p[0].rstrip('|')=='R' for p in parts)==2:
                if not any(k.rstrip('|')=='R' and set(ns)=={nets[0],nets[2]} for k,_,ns,*_ in parts):
                    raise ValueError(f'{ref} 未找到输出至反相端的反馈电阻')

def validate_geometry(fig,drawing):
    from schemdraw import elements as el
    boxes=[]
    for item in drawing.elements:
        if isinstance(item,(el.Dot,el.Line)):
            continue
        b=item.get_bbox(transform=True,includetext=False)
        # A ground stem may share a resistor lead endpoint. Only test the
        # resistor body, excluding its variable-length straight leads.
        if isinstance(item,el.ResistorIEC):
            x,y=item.center
            dx,dy=(.5,.25) if abs(item.start.y-item.end.y)<.001 else (.25,.5)
            b=type(b)(x-dx,y-dy,x+dx,y+dy)
        name=type(item).__name__
        for other,c in boxes:
            if (min(b.xmax,c.xmax)-max(b.xmin,c.xmin)>.025 and
                min(b.ymax,c.ymax)-max(b.ymin,c.ymin)>.025):
                raise ValueError(f'元件区域重叠 {name} / {other}')
        boxes.append((name,b))
    # Check compact template wiring against resistor bodies and op-amp edges.
    # A wire can terminate at a pin, never travel along the input edge.
    for wire in drawing.elements:
        if not isinstance(wire,el.Line):
            continue
        x,y=wire.start
        u,v=wire.end
        for name,b in boxes:
            if name not in ('Opamp','ResistorIEC'):
                continue
            vertical=abs(x-u)<1e-6
            across=min(max(x,u),b.xmax)-max(min(x,u),b.xmin)
            along=min(max(y,v),b.ymax)-max(min(y,v),b.ymin)
            if ((vertical and b.xmin-.001<=x<=b.xmax+.001 and along>.01) or
                (abs(y-v)<1e-6 and b.ymin-.001<=y<=b.ymax+.001 and across>.01)):
                raise ValueError('导线穿过元件或与轮廓重合 '+name)
    fig.set_dpi(180)
    canvas=FigureCanvasAgg(fig)
    canvas.draw()
    w,h=canvas.get_width_height()
    labels=[]
    for ax in fig.axes:
        for t in ax.texts:
            if not t.get_visible() or not t.get_text().strip():
                continue
            b=t.get_window_extent()
            for other,c in labels:
                if b.overlaps(c):
                    raise ValueError(f'文字重叠 {t.get_text()} / {other.get_text()}')
            labels.append((t,b))
    # Render without labels. Ink inside a label now belongs to a wire or symbol.
    try:
        for t,_ in labels:t.set_visible(False)
        canvas.draw()
        pixels=np.asarray(canvas.buffer_rgba())
        for t,b in labels:
            region=pixels[max(0,h-int(b.y1)):min(h,h-int(b.y0)),
                          max(0,int(b.x0)):min(w,int(b.x1)),:3]
            if region.size and (region.min(axis=2)<160).sum()>3:
                raise ValueError('文字压住导线或符号 '+t.get_text())
    finally:
        for t,_ in labels:t.set_visible(True)
