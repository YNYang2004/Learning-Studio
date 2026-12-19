"""Ask the configured local model for a circuit netlist without exposing reference answers."""
import json
import requests
from ports import endpoint

def propose(topic,parts):
    inventory={}
    for kind,ref,*_ in parts:
        kind=kind.rstrip('|')
        inventory[ref]=([ref] if kind in ('IN','OUT') else ['GND'] if kind=='GND'
            else [ref+'.'+terminal for terminal in (['+','-','OUT'] if kind=='OP' else ['1','2'])])
    prompt="""为教材生成电路连接表。按题意独立推导连接，清单为[器件类型,位号,列,行]，布局不决定电路连接。合法引脚表列出各元件唯一允许的引脚字符串，请逐字复制，不可改名。
IN 和 OUT 的引脚名就是位号。GND 的引脚名固定为 GND。电阻、电容端子名为位号加 .1 或 .2。运放引脚名为位号加 .-、.+ 和 .OUT，省略供电。
只输出 JSON 对象，含 joins 和 caption 两个字段。joins 为二维字符串数组，每个内层数组列出同一电气节点的全部引脚，至少两个，每个引脚恰好出现一次。禁止增加元件和网络名。caption 是一句简明中文观察提示，依据生成的 joins 逐项核对后写出，禁止杜撰信号路径。
题目："""+topic+'。元件：'+json.dumps(parts,ensure_ascii=False)+"。合法引脚："+json.dumps(inventory,ensure_ascii=False)
    with requests.Session() as s:
        s.trust_env=False
        url=endpoint()
        model=s.get(url+'models',timeout=5,allow_redirects=False).json()['data'][0]['id']
        response=s.post(url+'chat/completions',json=dict(model=model,temperature=0,max_tokens=4000,
            messages=[dict(role='user',content=prompt)],chat_template_kwargs=dict(enable_thinking=True)),
            timeout=(5,90),allow_redirects=False)
        response.raise_for_status()
        raw=response.json()['choices'][0]['message']['content']
        data=json.loads(raw[raw.index('{'):raw.rindex('}')+1])
        return data

def tasks():
    ports=[['IN','Vi',0,0],['OUT','Vo',2,0]]
    ground=['GND','G',2,2]
    op=['OP','U1',1,0]
    for title,a,b in [('电阻分压器','R1','R2'),('一阶无源RC低通','R1','C1'),('一阶无源RC高通','C1','R1')]:
        yield title+'，'+a+' 为输入侧元件',ports+[[a[0],a,1,0],[b[0]+'|',b,2,1],ground], [['Vi',a+'.1'],['Vo',a+'.2',b+'.1'],['GND',b+'.2']]
    yield '电压跟随器',ports+[op],[['Vi','U1.+'],['Vo','U1.-','U1.OUT']]
    for inv in [True,False]:
        yield ('反相' if inv else '同相')+'放大器，Rf 为反馈电阻',ports+[op,ground,['R','Rf',1,-1],['R','Ra',0,1]], [['Vi' if inv else 'GND','Ra.1'],['U1.+','GND' if inv else 'Vi'],['Ra.2','Rf.1','U1.-'],['Rf.2','U1.OUT','Vo']]

def canonical(joins):
    # Passive terminals are interchangeable. Preserve multiplicity.
    def pin(s):
        return s[:-2] if s.startswith(('R','C')) and s.endswith(('.1','.2')) else s
    return sorted(sorted(pin(p) for p in group) for group in joins)


def generate(topic,parts,reference,log):
    """Fail closed. Reference connections never enter either model request."""
    from compose import render
    from lesson import check
    from vision_review import inspect_image
    data=propose(topic,parts)
    log['generation']=data
    if canonical(data['joins'])!=canonical(reference):
        raise ValueError('连接不符')
    caption=data['caption']
    if not isinstance(caption,str) or not caption.strip() or any(c in caption for c in ('<','>','![','\n')):
        raise ValueError('图注格式不符')
    spec=dict(kind='电路',mode='teach',parts=parts,joins=data['joins'])
    image=render(dict(spec,context=topic))
    check(image)
    log['review']=inspect_image(image,topic+'。'+caption,endpoint())
    return dict(before=topic,caption=caption,spec=spec),image
