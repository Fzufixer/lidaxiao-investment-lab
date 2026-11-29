#!/usr/bin/env python3
"""Regression tests for evidence retrieval, arithmetic, and journal integrity."""
import json, pathlib, tempfile, unittest
import book, decision

class Arithmetic(unittest.TestCase):
    def test_unlevered_drawdown_and_recovery(self):
        row=decision.scenario({'equity':100000,'shocks':[-.5]})['scenarios'][0]
        self.assertEqual(row['ending_equity'],50000)
        self.assertEqual(row['recovery_needed'],1)
    def test_borrow_interest_and_cash(self):
        row=decision.scenario({'equity':100000,'debt':50000,'cash':10000,'annual_borrow_rate':.06,'shocks':[-.2]})['scenarios'][0]
        self.assertEqual(row['ending_equity'],69000)
    def test_asymmetric_fee_base(self):
        row=decision.scenario({'equity':100000,'fee_rate_each_side':.01,'shocks':[-.2]})['scenarios'][0]
        self.assertEqual(row['ending_equity'],78200)
    def test_insolvency(self):
        row=decision.scenario({'equity':100,'debt':100,'shocks':[-.6]})['scenarios'][0]
        self.assertTrue(row['negative_or_zero_equity']);self.assertIsNone(row['recovery_needed'])
    def test_bad_numeric_inputs(self):
        for d in [{'equity':0},{'equity':float('nan')},{'equity':100,'cash':101},{'equity':100,'shocks':[-1.1]},{'equity':True}]:
            with self.subTest(d=d),self.assertRaises(ValueError):decision.scenario(d)
    def test_cost_turnover_definition(self):
        self.assertEqual(decision.costs({'capital':100000,'cost_rate_each_side':.001,'annual_one_way_turnover':20})['annual_cost'],4000)

class Journal(unittest.TestCase):
    def test_append_preserves_original_and_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'journal.jsonl';data={'thesis':'A','counterevidence':'B','invalidate_if':'C','review_date':'2027-01-15'}
            a=decision.journal_add(p,data);original=p.read_bytes();b=decision.journal_add(p,data)
            self.assertNotEqual(a['decision_id'],b['decision_id']);self.assertTrue(p.read_bytes().startswith(original))
            with self.assertRaises(ValueError):decision.journal_add(p,{**data,'decision_id':a['decision_id']})
    def test_missing_counterevidence_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):decision.journal_add(pathlib.Path(d)/'j',{'thesis':'a'})

class Retrieval(unittest.TestCase):
    def test_integrity(self):self.assertTrue(book.verify()['ok'])
    def test_known_questions(self):
        cases=[('交易的最高境界', {37,38}),('股市的四大风向标',{57,58,59}),('借钱炒股有什么风险',{25,26,27,28,113,114,115,116,117}),('高息牛',{243,244}),('婴儿底',{144,145})]
        for q,wanted in cases:
            with self.subTest(q=q):
                found={r['pdf_page'] for r in book.search(q,6)['results']}
                self.assertTrue(found&wanted,(q,found))
    def test_literal_phrase(self):
        r=book.search('股市的四大风向标',6,1,9999,False)
        self.assertTrue(r['results'])
        self.assertTrue(all('股市的四大风向标' in x['excerpt_normalized_ocr'] for x in r['results']))
    def test_no_evidence(self):self.assertEqual(book.search('ZXQUNSEEN878999')['status'],'no_results')
    def test_page_scope(self):
        r=book.search('风险',8,25,28)
        self.assertTrue(r['results']);self.assertTrue(all(25<=x['pdf_page']<=28 for x in r['results']))
    def test_page_bounds(self):
        for n in [0,260,-1]:
            with self.assertRaises(ValueError):book.read_page(n)
    def test_printed_page_lookup(self):
        self.assertEqual(book.read_page(15)[0]['pdf_page'],37)
        self.assertIn('第015页',book.read_page(15)[0]['citation'])
        self.assertEqual(book.read_page(1,group='导读（第三版）')[0]['pdf_page'],9)
        self.assertEqual(book.read_page(1,group='目录')[0]['pdf_page'],18)
        self.assertEqual(book.read_page(37,page_system='pdf')[0]['printed_page'],'015')
    def test_no_invented_footer(self):
        for n in [1,32,33,49,71,93,95,143]:
            with self.subTest(n=n),self.assertRaises(ValueError):book.read_page(n)
        p=book.read_page(165,page_system='pdf')[0]
        self.assertIsNone(p['printed_page'])
        self.assertIn('该页未印页码',p['citation'])
    def test_printed_search_bounds_and_citation(self):
        r=book.search('少交易',6,15,16,True,'printed','正文')
        self.assertTrue(r['results'])
        self.assertTrue(all(37<=p['pdf_page']<=38 for p in r['results']))
        self.assertTrue(all('PDF第' not in p['citation'] for p in r['results']))
    def test_normalization(self):self.assertEqual(book.norm('市 盈 率\n１２'),'市盈率12')

if __name__=='__main__':unittest.main(verbosity=2)
