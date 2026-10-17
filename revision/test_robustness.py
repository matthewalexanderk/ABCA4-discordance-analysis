"""Tests of scientific rules, including unequal position multiplicity."""
import json
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import run_robustness as r

class Rules(unittest.TestCase):
    def setUp(self):
        self.c = json.loads((Path(__file__).parent/'robustness_parameters_2026-10-16.json').read_text())
    def test_scenarios_and_boundaries(self):
        ss = r.scenarios(self.c)
        self.assertEqual(len(ss), 44)
        self.assertEqual(len({s['scenario'] for s in ss}),44)
        s = next(s for s in ss if s['scope']=='B0' and s['kind']=='grid' and s['am']==.564 and s['esm']==-7.5)
        data = pd.DataFrame(dict(Variant=list('abcde'), Position=[1,2,3,4,5],
                                Source=['ClinVar']*5, Significance=['Benign']*5,
                                am=[.564,.563,.34,.339,.1], esm1b=[-7.499,-7.5,-7.5,-7.5,-7.499]))
        _, disc = r.select(data,s,self.c)
        self.assertEqual(disc.Variant.tolist(),list('abcd'))
        self.assertEqual(disc.y.tolist(),[1,0,0,0])
        _, band = r.select(data,{**s,'ambiguous':True},self.c)
        self.assertEqual(band.Variant.tolist(),list('ad'))
    def test_scope_rules(self):
        data = pd.DataFrame(dict(Variant=list('abcd'), Position=[1,2,3,4], Source=['ClinVar','gnomAD','ClinVar','COSMIC'],Significance=['Benign','Benign','VUS','Benign'],am=[.9]*4,esm1b=[0]*4))
        for scope,n in [('B0',1),('B1',2),('B2',2),('B3',3)]:
            e,d=r.select(data,dict(scope=scope,am=.564,esm=-7.5,ambiguous=False),self.c)
            self.assertEqual(len(d),n)
    def test_position_weights_mixed_and_bootstrap_multiplicity(self):
        first=pd.DataFrame(dict(Position=[1]*9+[2],y=[1]*8+[0,0]))
        second=pd.DataFrame(dict(Position=[3,4],y=[0,1]))
        self.assertAlmostEqual(r.counts(first)['variant_share'],.8)
        self.assertAlmostEqual(r.counts(first)['position_share'],4/9)
        self.assertEqual(r.counts(first)['mixed_positions'],1)
        self.c['bootstrap']['min_positions_per_region_for_interval']=1
        self.c['bootstrap']['min_positions_per_outcome_across_contrast_for_interval']=1
        out=r.contrast(first,second,self.c)
        self.assertEqual(out['draws_usable'],2000)
        rng=np.random.default_rng(42)
        i=rng.integers(0,2,size=(2000,2));j=rng.integers(0,2,size=(2000,2))
        expected=np.array([8,0])[i].sum(1)/np.array([9,1])[i].sum(1)-np.array([0,1])[j].mean(1)
        self.assertEqual(out['variant_ci_low'],np.quantile(expected,.025))
        self.assertEqual(out['variant_ci_high'],np.quantile(expected,.975))
        self.assertNotEqual(out['variant_difference'],out['position_difference'])
    def test_sparse_and_zero_cells(self):
        a=pd.DataFrame(dict(Position=[1],y=[1]));b=pd.DataFrame(dict(Position=[2],y=[0]))
        out=r.contrast(a,b,self.c)
        self.assertEqual(out['interval_status'],'sparse_withheld')
        self.assertTrue(np.isinf(out['odds_ratio']))
        self.assertTrue(np.isnan(out['variant_ci_low']))
        self.assertTrue(np.isnan(r.odds_ratio(0,0,0,0)))
        self.assertEqual(r.odds_ratio(0,1,1,1),0)
    def test_regions_and_constant_score(self):
        f=pd.DataFrame(dict(Position=[42,43,344,345,646,647],y=[0,1,0,1,0,1]))
        m=r.masks(f,self.c)
        self.assertEqual(m['ECD1'].tolist(),[False,True,True,True,True,False])
        self.assertEqual(m['ECD1_N_terminal'].sum(),2)
        self.assertEqual(m['ECD1_C_terminal'].sum(),2)
        z=r.metrics([0,1,1],[1,1,1])
        self.assertEqual(z['auc'],.5);self.assertEqual(z['ap'],2/3)
        self.assertTrue(np.isnan(r.metrics([1,1],[0,1])['auc']))

if __name__=='__main__':unittest.main()
