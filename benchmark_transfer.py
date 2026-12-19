"""Additional blind checks on different circuit families, no prompt changes."""
from benchmark_vision import diagnosis_ok, io, Image, plt, circuit, analyze_image, endpoint, json, re, sys
from propose_circuit import tasks

def main():
    catalog=list(tasks())
    checks=[(1,''),(0,'text'),(3,'break'),(2,''),(1,'bypass'),(3,'')]
    count=0
    for i,fault in checks:
        title,parts,joins=catalog[i]
        fig=circuit(parts,joins)
        ax=fig.axes[0]
        if fault=='text':
            ax.text(3.52,-1.03,'R8',fontsize=16,va='center',color='#152f45')
        if fault=='break':
            ax.add_patch(plt.Rectangle((.2,1.24),1.1,.32,fc='white',ec='none',zorder=20))
        if fault=='bypass':
            ax.plot([.42,.42,2.64,2.64],[0,-.74,-.74,0],lw=2,color='#152f45')
        buf=io.BytesIO()
        fig.savefig(buf,dpi=160,bbox_inches='tight',pad_inches=.2)
        plt.close(fig)
        try:
            result=analyze_image(Image.open(buf),title,endpoint())
            ok=diagnosis_ok(result,fault)
        except Exception as exc:
            result=str(exc)
            ok=False
        count+=ok
        print(json.dumps(dict(title=title,case=fault or 'normal',ok=ok,result=result),ensure_ascii=False),flush=True)
    print(f'{count}/{len(checks)}')
    return int(count!=len(checks))
if __name__=='__main__':sys.exit(main())
