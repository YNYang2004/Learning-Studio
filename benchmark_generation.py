"""Full local model run: generation, netlist checks, independent visual review and file verification."""
import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'tools'))
from propose_circuit import tasks
from dual import render
from review_lesson import review

def main():
    passed=0
    cases=list(tasks())
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        folder=root/'images'
        folder.mkdir()
        for index,(topic,_,_) in enumerate(cases):
            log=dict(topic=topic)
            try:
                manifest=folder/f'case{index}.json'
                task=dict(before=topic,mode='teach',modelCircuit=topic.split('，')[0])
                manifest.write_text(json.dumps([task]),encoding='utf8')
                report=render(manifest)
                log.update(report[0]['modelReview'])
                md=root/'lesson.md'
                md.write_bytes(manifest.with_suffix('.sections.md').read_bytes())
                if review(md)[1]!=1:raise ValueError('成品图片数错误')
                passed+=1
            except Exception as exc:
                log['error']=str(exc)
            print(json.dumps(log,ensure_ascii=False),flush=True)
    print(f'{passed}/{len(cases)}')
    return int(passed!=len(cases))
if __name__=='__main__':sys.exit(main())
