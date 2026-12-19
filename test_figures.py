"""Regression cases for the lesson image gate. All work is temporary."""
from pathlib import Path
import sys, tempfile, unittest, json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'tools'))
import lesson
from review_lesson import review
from vision_review import inspect_image
from figure_audit import validate_geometry
from nets import circuit, sd, el, plt
from PIL import Image

def amplifier(inv):
    parts=[['OP','U1',2,1],['R','Rf',2,0],['OUT','Vo',3,1],['IN','Vi',0,1],['GND','G',1,2],['R','Ra',1,1]]
    joins=[['U1.OUT','Rf.2','Vo'],['U1.-','Rf.1','Ra.2'],['U1.+','GND' if inv else 'Vi'],['Ra.1','Vi' if inv else 'GND']]
    return dict(parts=parts,joins=joins)

class Review(unittest.TestCase):
    def tearDown(self):
        plt.close('all')

    def test_supported_networks(self):
        from propose_circuit import tasks,canonical
        cases=list(tasks())
        self.assertEqual(len(cases),6)
        for topic,parts,joins in cases:
            with self.subTest(topic=topic):
                circuit(parts,joins,context=topic)
                self.assertEqual(canonical(joins),canonical([g[::-1] for g in joins[::-1]]))

    @patch('propose_circuit.propose')
    def test_bad_generation_never_repaired(self,model):
        from propose_circuit import generate,tasks
        topic,parts,joins=next(tasks())
        model.return_value={'joins':[['Vi','Vo']],'caption':'测试'}
        with self.assertRaisesRegex(ValueError,'连接不符'):
            generate(topic,parts,joins,{})
        model.assert_called_once_with(topic,parts)

    def test_classification(self):
        from benchmark_vision import diagnosis_ok
        issue=dict(code='SHORT',location='反相端',description='垂直导线直接接地',suggestion='移除多余导线')
        result=dict(verdict='fail',issues=[issue])
        self.assertTrue(diagnosis_ok(result,'short'))
        self.assertFalse(diagnosis_ok(result,'text'))
        result['issues'].append(dict(issue,location='输出端'))
        self.assertFalse(diagnosis_ok(result,'short'))
        self.assertFalse(diagnosis_ok(dict(verdict='uncertain',issues=[]),'normal'))

    def test_topology(self):
        for inv in (True,False):
            circuit(**amplifier(inv))
        with self.assertRaisesRegex(ValueError,'接地'):
            circuit(**amplifier(True),context='同相放大器')
        spec=amplifier(False)
        spec['joins'][1].append('U1.+')
        spec['joins'][2]=['Vi','Ra.1']
        spec['joins'].pop()
        with self.assertRaisesRegex(ValueError,'短接'):
            circuit(**spec)
        with self.assertRaisesRegex(ValueError,'位号与元件'):
            circuit([['C','R1',['a','b'],0,1]])

    def test_collisions(self):
        for error in ('元件区域重叠','文字重叠','文字压住'):
            drawing=sd.Drawing(show=False)
            drawing.add(el.ResistorIEC().at((0,0)).right())
            if error.startswith('元件'):
                drawing.add(el.ResistorIEC().at((0.1,0)).right())
            fig,ax=plt.subplots()
            drawing.draw(show=False,canvas=ax)
            ax.text(1.5,.25,'R1',ha='center',va='center')
            if error=='文字重叠':
                ax.text(1.5,.25,'R2')
            with self.assertRaisesRegex(ValueError,error):
                validate_geometry(fig,drawing)

    def test_wire_on_input_edge(self):
        drawing=sd.Drawing(show=False)
        op=drawing.add(el.Opamp().right().at((0,0)))
        drawing.add(el.Line().at(op.in1).to(op.in2))
        fig,ax=plt.subplots()
        drawing.draw(show=False,canvas=ax)
        with self.assertRaisesRegex(ValueError,'轮廓重合'):
            validate_geometry(fig,drawing)

    def test_final_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            md=root/'lesson.md'
            md.write_text('![amp](amp-01.png)',encoding='utf8')
            data=[dict(before='反相放大器',caption='省略供电',spec=dict(kind='电路',mode='teach',**amplifier(True)))]
            spec=root/'amp.json'
            spec.write_text(json.dumps(data),encoding='utf8')
            lesson.batch(spec)
            self.assertEqual(review(md)[1],1)
            pic=root/'amp-01.png'
            with Image.open(pic) as im:
                altered=im.copy()
            altered.putpixel((60,60),(0,0,0))
            altered.save(pic)
            with self.assertRaisesRegex(ValueError,'不一致'):
                review(md)
            pic.unlink()
            with self.assertRaises(ValueError):
                review(md)

    @patch('vision_review.requests.Session')
    def test_vision(self,session):
        client=session.return_value.__enter__.return_value
        client.get.return_value.json.return_value={'data':[{'id':'test'}]}
        for verdict in ('pass','fail','uncertain'):
            text=json.dumps(dict(verdict=verdict,issues=[],summary='两电阻反馈'))
            client.post.return_value.json.return_value={'choices':[{'message':{'content':text}}]}
            args=Image.new('RGB',(10,10)),'amp','http://127.0.0.1:19500/v1/'
            if verdict=='pass':
                self.assertEqual(inspect_image(*args),'两电阻反馈')
            else:
                with self.assertRaises(ValueError):inspect_image(*args)

if __name__=='__main__':unittest.main()
