import unittest
from run import empirical,forecast,losses,FACTORS,HERE,rows
class RiskTest(unittest.TestCase):
    def test_tail(self):
        self.assertEqual(empirical(list(range(1,9)),.75),(6,7.5))
        self.assertAlmostEqual(empirical([1,2,3,4,5],.7)[1],(5+.5*4)/1.5)
    def test_no_current_data(self):
        a=[(str(i),float(i)) for i in range(12)]
        r=forecast(a,10)
        a[10]=('10',9999.0)
        self.assertEqual(r[0]['historical_VaR'],forecast(a,10)[0]['historical_VaR'])
        self.assertNotEqual(r[1]['historical_VaR'],forecast(a,10)[1]['historical_VaR'])
    def test_duplicate(self):
        r={'date':'2024-01-01',**dict.fromkeys(FACTORS,4)}
        with self.assertRaises(ValueError):list(losses([r,r]))
    def test_release(self):
        a=list(losses(list(rows((HERE/'source.csv').read_bytes())))); f=forecast(a)
        self.assertGreater(len(f),1200);self.assertEqual(f[-1]['date'],'2024-12-31')
        self.assertTrue(all(r['historical_ES']>=r['historical_VaR'] for r in f))
