import unittest
from research import *
class Checks(unittest.TestCase):
 def test_threshold(self):
    r=pd.Series([-.01]*10+[.03]*10)
    exact=np.sqrt(252*.0001)
    self.assertTrue(signal(r,20,exact+1e-12).iloc[-1])
    self.assertFalse(signal(r,20,exact-1e-12).iloc[-1])
    self.assertTrue(signal(pd.Series([0.]*20),20,0).iloc[-1])
 def test_signal_lag(self):
    f=pd.DataFrame(dict(l3=[0,.9,.1,-.5],safe=[0.]*4))
    r,a,s=sleeve(f,pd.Series([True,False,False,False]),0)
    np.testing.assert_allclose(r,[0,0,.1,0])
 def test_cashflows(self):
    x=np.zeros(6); yes=x==0
    o,*_=core(x,x,x,yes,yes,yes,np.arange(6))
    self.assertEqual(o['ending'],6000)
    self.assertEqual(o['mdd'],0)
 def test_reentry(self):
    z=np.zeros(4); b=np.array([0.,4.,0.,0.])
    out,e,tr,_=core(b,z,z,[True,False,False,True],[True]*4,[False]*4,range(4),log=True,initial=100,deposit=0)
    self.assertEqual(tr,[3])
    self.assertAlmostEqual(out['w'],.6)
 def test_pending_and_fill(self):
    from execution import reentry
    self.assertEqual(reentry(70,0,30,70,.7,pending=True)["amount"],0)
    self.assertAlmostEqual(reentry(70,0,30,70,.7)["amount"],10)
    self.assertEqual(reentry(60,0,40,35,.6)["amount"],35)
 def test_missing(self):
    from execution import reentry
    with self.assertRaises(ValueError): reentry(np.nan,0,30,70,.7)
 def test_drawdown(self):
    self.assertAlmostEqual(stats([1,-.5,1])['mdd'],-.5)
    self.assertEqual(stats([1,-.5,1])['recovery_from_peak'],2)
if __name__=='__main__':unittest.main()
