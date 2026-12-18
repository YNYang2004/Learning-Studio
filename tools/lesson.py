"""White teaching diagrams. python lesson.py spec.json | --check image.png ..."""
import json, sys, warnings, re
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

import numpy as np
from PIL import Image

warnings.filterwarnings("error", message="Glyph .*missing.*")
mpl.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],
    "font.size":15,"axes.unicode_minus":False,"savefig.transparent":False,
    "figure.facecolor":"white","axes.facecolor":"white","text.color":"#173047"})
ink, blue, orange = "#173047", "#0069a6", "#bc4b13"

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check(im):
    a=np.asarray(im.convert("RGBA"))
    require(a[:,:,3].min()==255,"透明像素")
    rgb=a[:,:,:3]
    require(min(im.size)>=240,"分辨率太低")
    require((rgb[:4]==255).all() and (rgb[-4:]==255).all() and
            (rgb[:,:4]==255).all() and (rgb[:,-4:]==255).all(),"边缘非白或裁切")
    require((rgb==255).all(2).mean()>.38,"白底不足")
    require((rgb.min(2)<180).mean()>.001,"图像近乎空白")

from compose import render

def batch(path):
    require(path.suffix==".json","请提供 JSON")
    rows=json.loads(path.read_text(encoding="utf-8-sig"))
    require(type(rows)==list and rows,"需要非空 JSON 数组")
    outputs=[]
    for i,row in enumerate(rows,1):
        before,caption=row["before"].strip(),row["caption"].strip()
        require(before and caption,f"图 {i} 缺题干或图注")
        spec=row["spec"].copy()
        kind=spec["kind"]
        text=re.sub(r"\s+","",before+caption)
        if kind=="关系" and re.search("循环|闭环|回路",text) and "cycle" not in spec:spec["cycle"]=True
        if kind=="示意" and spec["mode"]=="question":
            for item in spec["items"]:
                if item[0]=="angle" and re.search("锐角|斜面倾角|斜面.*倾角",before):
                    a,b,c=item[1][:3]
                    require(np.dot(np.subtract(a,b),np.subtract(c,b))>0,"应标锐角，检查顶点是否选在两条指定边的交点")
                if item[0] in ("text","angle"):
                    for number in re.findall(r"\d+(?:\.\d+)?",item[1][-1]):
                        require(number in re.findall(r"\d+(?:\.\d+)?",before),"题图出现题干未给的数字 "+number)
        if kind=="电路" and all(len(part)==5 for part in spec["parts"]):
            for k,ref,ns,col,r in spec["parts"]:
                if k=="OP" and len(ns)==3:
                    if "反相放大器" in text and "同相放大器" not in text:
                        require(ns[0]!="0","反相放大器负端直接接地，请复核")
                    if "同相放大器" in text and "反相放大器" not in text:
                        require(ns[1]!="0","同相放大器正端直接接地，请复核")
        if spec["mode"]=="question":
            require(not re.search("虚地|虚短|答案是|解得|因此可得",caption),"题图包含解题提示")
        if kind in ("电路","曲线","关系","示意"):
            im=render(spec)
        else:
            from legacy import NAMES,draw
            require(kind in NAMES,"请选择电路、曲线、关系、示意，详见 visuals.md")
            if kind in ("反相放大器","同相放大器","电压跟随器","电阻分压","RC低通"):
                for other in list(NAMES)[:5]:
                    require(kind==other or other not in text,"旧版图名和正文冲突")
            spec["kind"]=NAMES[kind]
            im=draw(spec)
        check(im)
        dest=path.with_name(f"{path.stem}-{i:02}.png")
        link=f"{path.parent.resolve().name}/{dest.name}".replace(" ","%20")
        outputs.append((im,dest,f"{before}\n\n![图 {i}](<{link}>)\n\n{caption}\n"))
    for im,dest,_ in outputs:
        im.save(dest)
        check(Image.open(dest))
        print("PNG OK",dest)
    path.with_suffix(".figures.md").write_text("\n".join(x[2] for x in outputs),encoding="utf8")

if __name__=="__main__":
    verify=sys.argv[1:2]==["--check"]
    args=sys.argv[2:] if verify else sys.argv[1:]
    require(args,"请提供 JSON 或 --check PNG")
    for path in map(Path,args):
        if verify:
            check(Image.open(path))
            print("PNG OK",path)
        else:
            batch(path)
