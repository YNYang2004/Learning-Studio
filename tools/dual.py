"""Build ordered, local-only Markdown fragments without modifying any lesson.
Manifest is stored inside the lesson's image folder. See visuals.md."""
import json,sys,re,hashlib,shutil,tempfile
from pathlib import Path
from urllib.parse import quote
import lesson,webpic

def check(ok,msg):
    if not ok:raise ValueError(msg)

def render(path):
    path=path.resolve()
    rows=json.loads(path.read_text(encoding="utf-8-sig"))
    check(path.suffix==".json" and isinstance(rows,list) and rows,"需要图片文件夹内的非空 JSON 数组")
    folder=path.parent
    check(re.fullmatch(r"[\w.-]+",path.stem),"清单文件名请用不含空格的短名称")
    report=[];sections=[]
    for i,row in enumerate(rows,1):
        mode=row.get("mode",row.get("spec",{}).get("mode"))
        check(mode in ("teach","question"),"mode 为 teach 或 question")
        name=f"{path.stem}-{i:02}"
        before=row["before"].strip()
        caption=row.get("caption","").strip()
        check(before and "![" not in before+caption,"正文写在 before，不要手写图片链接")
        spec=row.get("spec")
        web=row.get("web")
        live=None
        if "modelCircuit" in row:
            from propose_circuit import tasks,generate
            check(mode=="teach" and not spec and not web,"本机生成仅适用于独立讲解图")
            options={title.split("，")[0]:(title,parts,nets) for title,parts,nets in tasks()}
            check(row["modelCircuit"] in options,"请选择 "+str(list(options)))
            live={}
            generated,verified=generate(*options[row["modelCircuit"]],live)
            spec=generated["spec"]
            caption=generated["caption"]
            if any(p[0]=="OP" for p in spec["parts"]):caption+=" 图中省略供电引脚。"

        reason=None
        if web and not spec and re.search(r"原理图|逻辑框图|响应曲线|函数曲线|电路接线图|[Ss]chematic|[Bb]lock diagram",str(web.get("topic",""))):
            reason="精确图必须调用程序绘图"
        if web and not spec and re.search(r"(?m)^#{1,5} *(练习|例题|摸底题|读图题|习题)",before):
            check(mode=="question","练习必须使用 question 并自绘")
        if web and mode=="teach" and not spec and not reason and web.get("type") in ("实物","结构","直觉","界面"):
            check(len(web["topic"])<=135,"topic 请简短具体")
            # Only reuse a result for the same visual criterion and paragraph.
            criterion=web["topic"]+"。教学上下文："+before[:75]+"。期望图注："+caption[:65]
            key=hashlib.sha256(json.dumps([web,criterion],sort_keys=True).encode()).hexdigest()[:12]
            prefix=name+"-"+key
            info=None
            for meta in folder.glob(prefix+"-*.source.json"):
                saved=json.loads(meta.read_text(encoding="utf8"))
                img=meta.with_name(meta.name.replace(".source.json",".png"))
                if img.exists() and saved.get("png_sha256")==hashlib.sha256(img.read_bytes()).hexdigest():
                    info=dict(status="ok",image=img.name,metadata=meta.name,source=saved["foreign_landing_url"],
                        creator=saved["creator"],license=saved["license_url"],seen=saved["seen"])
                    break
            if not info:info=webpic.obtain(web["queries"],criterion,folder,prefix,limit=4)
            if info["status"]=="ok":
                report.append(dict(index=i,route="web",**info))
                sections.append(before+"\n\n"+webpic.snippet(info,folder,caption or info["seen"]))
                print("WEB",name,info["seen"],flush=True)
                continue
            reason=info["reason"]
            print("FALLBACK",name,reason,flush=True)
        elif web and not reason:
            reason="题图或精确图禁止联网"
        if not spec:
            alt=row.get("fallback") or (web or {}).get("fallback",{})
            check(alt.get("spec") and alt.get("before") and alt.get("caption"),f"第{i}图需自绘。补充 fallback 的 before、caption、spec 或换成程序配图后重跑。")
            spec=alt["spec"]
            before,caption=alt["before"].strip(),alt["caption"].strip()
        check(not spec.get("mode") or mode==spec["mode"],"题图模式冲突")
        item=dict(before=before,caption=caption,spec=dict(spec,mode=mode))
        raw=json.dumps([item],ensure_ascii=False,indent=2).encode()
        stem=name+"-"+hashlib.sha256(raw+Path(lesson.__file__).with_name("nets.py").read_bytes()).hexdigest()[:10]
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/(stem+".json");f.write_bytes(raw)
            lesson.batch(f)
            pic=Path(tmp)/(stem+"-01.png")
            if live is not None:
                from PIL import Image, ImageChops
                with Image.open(pic) as final:
                    check(final.size==verified.size and ImageChops.difference(final.convert("RGB"),verified).getbbox() is None,"模型审核后图片发生变化")
            for source in [f,pic]:
                dest=folder/source.name
                if dest.exists():
                    check(dest.read_bytes()==source.read_bytes(),"文件同名但内容不同，请改清单名 "+dest.name)
                else:shutil.copyfile(source,dest)
        link=quote(folder.name+"/"+pic.name)
        sections.append(f"{before}\n\n![图 {i}]({link})\n\n{caption}")
        report.append(dict(index=i,route="draw",mode=mode,image=pic.name,reason=reason,modelReview=live))
    md="\n\n".join(sections)+"\n"
    check(not re.search(r"!\[.*?\]\(<?https?://|<img",md,re.I),"禁止外链图片")
    for suffix,content in [(".report.json",json.dumps(report,ensure_ascii=False,indent=2)),(".sections.md",md)]:
        path.with_suffix(suffix).write_text(content,encoding="utf8")
    # Resolve the same links the reader will use, relative to the lesson directory.
    from review_lesson import review
    key,count=review(path.with_suffix('.sections.md'),base=folder.parent)
    check(count==len(rows),"配图条目数与输出不一致")
    print("配图清单复核",count,key)
    print("配图已生成，插入正文后须运行 tools/review_lesson.py 并逐图复核",path.with_suffix(".sections.md"))
    return report
if __name__=="__main__":
    for f in sys.argv[1:]:render(Path(f))
