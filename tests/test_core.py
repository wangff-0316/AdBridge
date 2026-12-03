import csv, tempfile, unittest, zipfile
from pathlib import Path
from core import *

class CoreTest(unittest.TestCase):
    def test_command(self):
        c=command('dscmd.exe','localhost:1234','db','tmp'); self.assertEqual(c[-1],','.join(TABLES)); self.assertIn('--database',c)
    def test_no_remote(self):
        for s in ['https://example.org','server:1234','localhost:99999']:
            with self.assertRaises(ValueError): safe_server(s)
    def test_filename(self): self.assertEqual(safe_server('Report.pbix'),'Report.pbix')
    def test_missing_table(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError): read_tables(t)
    def test_synthetic_package(self):
        # No corporate records. Minimal structurally valid data.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); folder=p/'input'; folder.mkdir(); week='2026-W01'; shop='demo'; product='demo|TEST'; camp='demo|SP|1'; cw=camp+'|'+week
            d={t:[] for t in TABLES}; d['产品维度表']=[dict(product_key=product,shop=shop,asin='TEST',category='demo',management_group='')]; d['店铺维度表']=[dict(shop_key=shop,shop=shop)]; d['周次维度表']=[dict(year_week=week,day_count='7')]; d['AI店铺取数状态']=[dict(shop_key=shop,export_end_week=week,latest_week_key='202601',common_week_key='202601',actual_weeks='1',refresh_utc='demo')]; d['AI数据覆盖核查']=[dict(shop_key=shop,year_week=week,**{k:'0' for k in FACTS})]
            for table,rows in d.items():
                cols=list(rows[0]) if rows else list(KEYS.get(table,('shop_key','year_week')))
                with (folder/(table+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
                    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
            result,r=package(folder,p/'out'); self.assertTrue(r['passed']); self.assertEqual(result.name,'2026-W01.zip');
            with zipfile.ZipFile(result) as z: self.assertIn('manifest.json',z.namelist()); self.assertEqual(len(z.namelist()),20)
            # Same week must not overwrite prior package.
            second,_=package(folder,p/'out'); self.assertNotEqual(result,second)
if __name__=='__main__': unittest.main()
