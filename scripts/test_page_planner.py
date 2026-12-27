"""Run on throwaway, equal-sized evidence panels. No office program or research files."""
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from page_planner import compile_plan


class PlannerTests(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.brief = self.d/'input.json'
        for index in range(6):
            Image.new('RGB', (600,360), (index,10,20)).save(self.d/f'{index}.png')
        self.p = dict(id='a', question='如何比较？', title='时刻对照', chapter='结果',
                      source='自制', analysis=[['限制','仅作测试。']], timeUnit='ms',
                      images=[dict(file=f'{i}.png', time=i) for i in [0,4,3,2,1,5]])
        self.m = deepcopy(self.p)
        self.m['id'] = 'b'
        self.m['group'] = '同量程'
        self.m['images'] = [dict(file=f'{i}.png', row='AB'[i//3], column=str(i%3))
                            for i in range(6)]

    def compile(self, *pages, fix=None):
        self.brief.write_text(json.dumps(dict(pages=pages)), encoding='utf-8')
        return compile_plan(self.brief,self.d,fix)['pages']

    def test_same_images_different_questions(self):
        t, m = self.compile(self.p,self.m)
        self.assertEqual([i['time'] for i in t['images']],list(range(6)))
        self.assertNotEqual(t['kind'],m['kind'])
        self.assertEqual(t['options']['curves'],0)
        self.assertEqual(m['options']['sideItems'],['analysis'])
        self.assertEqual((m['rows'],m['columns']), (['A','B'],['0','1','2']))

    def test_missing_and_ambiguous(self):
        for key, page in [('time', self.p),('row', self.m),('column', self.m)]:
            broken = deepcopy(page)
            del broken['images'][0][key]
            with self.assertRaises(ValueError):
                self.compile(broken)
        self.m['images'][-1]['unknown'] = '方案不明'
        with self.assertRaises(ValueError):
            self.compile(self.m)

    def test_followup_retains_positions(self):
        other = deepcopy(self.m)
        other['id'] = 'c'
        other['images'].reverse()
        a,b = self.compile(self.m,other, fix={'b':dict(options={'matrixShare':.65},reason='图内文字较小')})
        self.assertEqual(b['options']['matrixShare'],.65)
        self.assertEqual(a['images'],b['images'])
        other['range'] = '更换量程'
        with self.assertRaises(ValueError):
            self.compile(self.m,other)

    def test_geometry_and_provenance(self):
        Image.new('RGB',(100,60)).save(self.d/'thumb.png')
        self.p['images'] = [dict(file='thumb.png', role='geometry')]
        geom = self.compile(self.p)[0]
        self.assertTrue(geom['warnings'])
        self.p['images'][0]['equivalents'] = ['0.png']
        better = self.compile(self.p)[0]
        self.assertEqual(better['images'][0]['pixels'],[600,360])
        self.assertFalse(better['warnings'])
        self.p.update(composition='hero-figure', basis='本次指定单图')
        self.assertEqual(self.compile(self.p)[0]['options']['rail'],[])

    def test_no_module_can_be_silently_deleted(self):
        with self.assertRaises(ValueError):
            self.compile(self.p,fix={'a': {'reason':'测试','options':{'gridCols':1,'gridRows':1}}})
        self.p.update(images=[],stages=['读图','核对'],lanes=[['A','图','表','交付']])
        with self.assertRaises(ValueError):
            self.compile(self.p,fix={'a': {'reason':'测试','options':{'stages':1}}})
        self.p.pop('stages')
        self.p['papers'] = True
        with self.assertRaises(ValueError):
            self.compile(self.p)

    def test_unknown_pair(self):
        self.p['images'] = [dict(file=f'{i}.png', pair='尺寸', side=str(i)) for i in range(2)]
        self.p['images'][0]['unknown'] = '来源不明'
        with self.assertRaises(ValueError):
            self.compile(self.p)

    def test_axis_and_encoding(self):
        (self.d/'x.csv').write_text('t,p\n0,5\n5,10\n', encoding='utf-8')
        self.p['charts'] = [dict(title='量',csv='x.csv', x=dict(key='t',label='t', unit='s',min=0,max=5),
                                 y=dict(label='p',min=0,max=10), series=[dict(name='A',key='p',color='#004EA2')])]
        with self.assertRaises(ValueError):
            self.compile(self.p)
        self.p['charts'][0]['x']['unit'] = 'ms'
        self.assertEqual(self.compile(self.p)[0]['options']['curves'],1)
        other = deepcopy(self.p)
        other['id'] = 'second'
        other['charts'][0]['series'][0]['color'] = '#000000'
        with self.assertRaises(ValueError):
            self.compile(self.p,other)


if __name__ == '__main__':
    unittest.main()
