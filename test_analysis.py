import unittest
import analyze as a
import evaluate as e


class Analysis(unittest.TestCase):
    def test_mcnemar(self):
        for x,y,target in [(0,0,1),(4,4,1),(0,5,.0625),(6,0,.03125),(1,4,.375)]:
            self.assertEqual(a.exact(x,y),target)
            self.assertEqual(a.exact(y,x),target)

    def test_wilson(self):
        self.assertEqual(a.wilson(0,20), [0,16.11])
        self.assertEqual(a.wilson(20,20), [83.89,100])
        self.assertIsNone(a.wilson(0,0))

    def test_removing_faulty_pair(self):
        rows = [dict(case_id=k,arm=x,external_failure=int(k=='F1' and x=='B'),
                     contaminated=0,passed=int(x=='A' or k!='F1')) for k in e.CASES for x in 'AB']
        self.assertEqual(a.pairs(rows,'B','A')['losses'],['F1'])
        clean = a.pairs(rows,'B','A',clean=True)
        self.assertEqual((clean['n'],clean['delta_pp']),(19,0))

    def test_rebuild(self):
        sm, csv_text = a.build()
        self.assertEqual(len(csv_text.splitlines()),81)
        self.assertEqual(sm['comparisons']['B-A']['n'],20)
        self.assertEqual((a.ROOT/'observations.csv').read_bytes(),csv_text.encode())
        self.assertEqual(e.read(a.ROOT/'summary.json'),sm)
