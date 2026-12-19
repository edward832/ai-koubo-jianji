"""本地合成样例，不需要原素材、模型或网络。运行 20-工具/py 20-工具/检查/剪辑回归测试.py。"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS/'项目'))
import 当前版本 as active
import 步骤
import 复听


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False))


class EditingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve()
        self.pj = {'成片单名':'当前', '素材类型':'访谈', '原素材':[{'路径':str(self.p/'src.mp4')}]}
        self.files = active.paths(self.p, self.pj)
        write(self.p/'项目.json', self.pj)

    def rough(self, words, *args):
        write(self.p/'01-预处理/转写/字级.json',
              {'words':[dict(w=w,s=t,e=t+.15) for t,w in words]})
        return subprocess.run([sys.executable, TOOLS/'A_roll/自动粗剪.py', self.p,
                               '--不用剪点规矩', *args], capture_output=True, text=True, check=True)

    def test_conversation(self):
        a = self.p/'02-A_roll'
        write(a/'A_roll方案.json', {'已核定':True})
        write(a/'口误.json', [{'时间':'00:01','删':'不能'}, {'时间':'00:02','删':'至少'}])
        write(a/'保留.json', [{'时间':'00:02','留':'至少'}])
        self.rough([(0,'好了'),(.7,'就OK了'),(1,'不能'),(2,'至少'),(2.2,'看看'),(2.4,'看看'),(5,'对')])
        plan = active.load(a/'自动初筛.json')
        self.assertEqual(active.load(a/'A_roll方案.json'), {'已核定':True})
        self.assertEqual((plan['建议倍速'],len(plan['片段'])), (1,1))
        self.assertEqual((plan['片段'][0]['s'],plan['片段'][0]['e']), (0,5.15))

    def test_cues(self):
        write(self.p/'项目.json', dict(self.pj,素材类型='单人口播'))
        self.rough([(0,'一'),(.2,'开始'),(.5,'讲'),(.8,'就'),(1,'OK'),(1.2,'了')])
        a=self.p/'02-A_roll'
        self.assertEqual(active.load(a/'A_roll方案.json')['片段'][0]['s'],0)
        self.rough([(0,'开始'),(1,'讲正文')])
        self.assertGreater(active.load(a/'自动初筛.json')['片段'][0]['s'],.8)

    def test_sensitive(self):
        for text in ('不能','三万','15%'):
            review, _ = 复听.triage({'paraformer':复听.diffs(text,''),
                                  'whisper':复听.diffs(text,text)})
            self.assertTrue(review)

    def test_coverage(self):
        items=[dict(start=0,end=2,视觉类型='逻辑文字'),dict(start=2,end=4,视觉类型='透明小图'),
               dict(start=3,end=5,视觉类型='局部动画')]
        self.assertEqual(active.coverage(items,10,active.profile_for(self.pj)),.3)

    def test_version(self):
        write(self.files['草稿'],{})
        write(self.files['成片'].with_name('更旧_预览.mp4'),{})
        with self.assertRaises(ValueError):
            active.video(self.p,self.pj)
        write(self.files['成片'],{})
        self.assertEqual(active.video(self.p,self.pj),self.files['成片'])
        write(self.p/'项目.json',dict(self.pj,关卡={'成片放行':{'决定':'通过','成片单名':'旧版'}}))
        self.assertIn('成片放行',[r[1] for r in 步骤.check(self.p) if r[2]=='没做'])

    def test_batch(self):
        root = self.p/'父项目'
        write(root/'项目.json', {'编号':'P001'})
        for n in ('A', 'B', 'C'):
            write(self.p/('P001'+n+'_候选')/'项目.json', {})
        write(root/'02-A_roll/切条方案.json', {'条':[{'号':'A'}, {'号':'B','状态':'不要'}]})
        self.assertEqual([c['号'] for d,c in active.selected(root)], ['A'])

    def test_track(self):
        draft={'duration':5000000,'materials':{'videos':[{'id':'a','path':str(self.p/'a.mov')}]},
               'tracks':[{'name':'B-roll_贴片','segments':[]}]}
        point=dict(id='S01',no='01',start=1,end=3,form='贴片',视觉类型='局部动画',path=str(self.p/'a.mov'))
        write(self.files['点位'],{'segments':[point]})
        write(self.files['分镜'],[point])
        write(self.files['草稿'],draft)
        self.assertEqual(步骤.summary(步骤.check(self.p))[8][0],'没做')
        segment={'material_id':'a','target_timerange':{'start':1000000,'duration':2000000}}
        draft['tracks'][0]['segments'].append(segment)
        write(self.files['草稿'],draft)
        with self.assertRaises(ValueError):
            active.check_tracks(self.files,self.pj)
        (self.p/'a.mov').write_bytes(b'test')
        self.assertEqual(len(active.check_tracks(self.files,self.pj)[0]),1)
        for change in ({'visible':False},{'target_timerange':{'start':1100000,'duration':2000000}}):
            draft['tracks'][0]['segments']=[dict(segment,**change)]
            write(self.files['草稿'],draft)
            with self.assertRaises(ValueError):
                active.check_tracks(self.files,self.pj)


if __name__ == '__main__':
    unittest.main()
