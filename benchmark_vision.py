"""Live blind benchmark. No answer labels, history or feedback go to the model."""
import io, json, re, sys, random

from test_figures import amplifier, circuit, plt, Image
from vision_review import analyze_image
from ports import endpoint

def sample(inv, defect):
    fig=circuit(**amplifier(inv))
    ax=fig.axes[0]
    if defect=='text':
        ax.text(1.1,2.04,'R2',fontsize=17,ha='center',va='center',color='#152f45')
    if defect=='short':
        ax.plot([-.85,-.85],[0,-1.25],lw=2,color='#152f45')
    if defect=='symbol':
        ax.add_patch(plt.Rectangle((.43,1.27),1.2,.66,fc='white',zorder=20))
        for x in (.9,1.16):
            ax.plot([x,x],[1.28,1.92],color='#152f45',lw=2,zorder=21)
            ax.plot([x,.38 if x<1 else 1.68],[1.6,1.6],color='#152f45',lw=2,zorder=21)
    if defect=='overlap':
        ax.add_patch(plt.Rectangle((-2.45,-.46),.48,1,fill=False,ec='#152f45',lw=2,zorder=20))
        ax.text(-1.8,-.48,'R3',fontsize=15)
    if defect=='break':
        ax.add_patch(plt.Rectangle((2.65,.18),.53,.88,fc='white',ec='none',zorder=21))
    if defect=='bypass':
        ax.plot([-.85,-.85,2.915,2.915],[1.6,2.24,2.24,1.6],lw=2,color='#152f45')
    buf=io.BytesIO()
    fig.savefig(buf,dpi=180,bbox_inches='tight',pad_inches=.2,facecolor='white')
    plt.close(fig)
    return Image.open(buf).convert('RGB')

def diagnosis_ok(result,fault):
    expected={'text':'TEXT_COLLISION','overlap':'BODY_COLLISION','short':'SHORT',
              'symbol':'SYMBOL_WRONG','break':'OPEN','bypass':'SHORT'}
    problems=result.get('issues')
    if not fault:
        return result.get('verdict')=='pass' and problems==[] and bool(result.get('summary'))
    if result.get('verdict')!='fail' or not isinstance(problems,list) or not problems:
        return False
    for item in problems:
        if item.get('code')!=expected[fault]:
            return False
        if not all(isinstance(item.get(k),str) and item[k].strip() for k in ('location','description','suggestion')):
            return False
        evidence=item['location']+' '+item['description']
        if fault=='short' and (re.search('输出端|Vo|U1[.]OUT',evidence) or
                               not re.search('反相|负端|输入|同相',evidence)):
            return False
    return True

def main():
    cases=[(True,'text'),(False,''),(True,'symbol'),(False,'short'),(True,''),(False,'overlap')]
    cases.extend([(False,'text'),(True,'break'),(False,'symbol'),(True,'overlap'),(False,'bypass'),(True,'short')])
    random.Random(17).shuffle(cases)
    good=0
    for inv,fault in cases:
        context=('反相' if inv else '同相')+'放大器，U1、输入 Vi、输出 Vo、反馈电阻 Rf 和电阻 Ra，省略电源引脚。'
        try:
            result=analyze_image(sample(inv,fault),context,endpoint())
            ok=diagnosis_ok(result,fault)
        except Exception as e:
            result=str(e)
            ok=False
        print(json.dumps(dict(case=fault or 'normal',inv=inv,ok=ok,result=result),ensure_ascii=False),flush=True)
        good+=ok
    print(f'{good}/{len(cases)}')
    return int(good!=len(cases))

if __name__=='__main__':sys.exit(main())
