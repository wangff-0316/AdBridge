"""Local-only read/export/validation. Never calls a cloud service."""
from __future__ import annotations
import csv, hashlib, json, os, re, shutil, sqlite3, subprocess, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

TABLES = ('产品维度表','店铺维度表','周次维度表','Campaign维度表','Campaign周次维度表','Targeting维度表','ASIN广告汇总周数据','AD广告商品周数据','CAM广告活动周数据','TR广告投放周数据','PL广告位周数据','ST搜索词周数据','SD匹配目标周数据','产品Campaign周次桥接表','AI广告投放范围','AI店铺取数状态','AI数据覆盖核查')
FACTS = dict(zip(('asin_rows','ad_rows','cam_rows','tr_rows','pl_rows','st_rows','sd_rows','scope_rows'), ('ASIN广告汇总周数据','AD广告商品周数据','CAM广告活动周数据','TR广告投放周数据','PL广告位周数据','ST搜索词周数据','SD匹配目标周数据','AI广告投放范围')))
KEYS = {'产品维度表':('product_key',),'店铺维度表':('shop_key',),'周次维度表':('year_week',),'Campaign维度表':('campaign_key',),'Campaign周次维度表':('campaign_week_key',),'Targeting维度表':('target_key',),'产品Campaign周次桥接表':('product_key','campaign_week_key'),'AI广告投放范围':('campaign_week_key',),'AI店铺取数状态':('shop_key',),'AI数据覆盖核查':('shop_key','year_week')}
REFS = {'product_key':('产品维度表','product_key'),'campaign_key':('Campaign维度表','campaign_key'),'campaign_week_key':('Campaign周次维度表','campaign_week_key'),'target_key':('Targeting维度表','target_key'),'year_week':('周次维度表','year_week'),'shop_key':('店铺维度表','shop_key')}
ROOT=Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.local/share')))/'AdBridge'

def find_dscmd():
    path=shutil.which('dscmd.exe') or shutil.which('dscmd')
    if path: return path
    for root in (os.environ.get('ProgramFiles'),os.environ.get('ProgramFiles(x86)'),os.environ.get('LOCALAPPDATA')):
        if root:
            for rel in ('DAX Studio/dscmd.exe','Programs/DAX Studio/dscmd.exe','DAX Studio/bin/dscmd.exe'):
                p=Path(root)/rel
                if p.is_file(): return str(p)
    return ''

def safe_server(server):
    # No remote URLs, usernames or passwords are accepted.
    if re.fullmatch(r'(localhost|127\.0\.0\.1):\d{1,5}',server,re.I):
        if 0<int(server.rsplit(':',1)[1])<=65535: return server
    if not re.search(r'[/\\:]',server) and server.lower().endswith(('.pbix','.pbip')): return server
    raise ValueError('仅支持本地 localhost:端口 或已打开的 PBIX/PBIP 文件名。')

def command(exe,server,database,destination):
    cmd=[str(exe),'export','csv',str(destination),'--server',safe_server(server)]
    if database: cmd+=['--database',database]
    return cmd+['--tables',','.join(TABLES)]

def run_export(exe,server,database,destination):
    if not Path(exe).is_file(): raise FileNotFoundError('请先定位 DAX Studio 的 dscmd.exe')
    # No shell, no command injection, no credential storage.
    result=subprocess.run(command(exe,server,database,destination),capture_output=True,timeout=1800,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode: raise RuntimeError(f'DSCMD 导出失败（退出码 {result.returncode}）。请检查 Power BI 是否已打开、DAX Studio 版本和连接参数。')

def read_tables(folder):
    data={}; headers={}
    for t in TABLES:
        p=Path(folder)/(t+'.csv')
        if not p.is_file(): raise ValueError('缺少数据表：'+t)
        with p.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if not reader.fieldnames: raise ValueError('无表头：'+t)
            headers[t]=reader.fieldnames; rows=list(reader)
            if any(None in r or any(v is None for v in r.values()) for r in rows): raise ValueError('CSV 列数不一致：'+t)
            data[t]=rows
    return data,headers

def number(v): return int(float(v or 0))

def validate(data,headers):
    from collections import Counter
    errors=[]; warnings=[]; stats={t:len(data[t]) for t in TABLES}
    def add_error(s): errors.append(s)
    for t,cols in KEYS.items():
        if not set(cols)<=set(headers[t]): add_error(f'{t} 缺少主键字段'); continue
        keys=[tuple(r[c] for c in cols) for r in data[t]]
        if any(not all(k) for k in keys): add_error(f'{t} 存在空主键')
        if len(keys)!=len(set(keys)): add_error(f'{t} 存在重复主键')
    for k,(dim,col) in REFS.items():
        allowed={r.get(col) for r in data[dim]}
        for t in TABLES:
            if t==dim or k not in headers[t]: continue
            bad=sum(not r[k] or r[k] not in allowed for r in data[t])
            if bad: add_error(f'{t}.{k} 有 {bad} 条空值或未匹配')
    weeks=data['周次维度表']; status=data['AI店铺取数状态']
    if not weeks or not status or not data['产品维度表']: add_error('产品、周次或店铺状态表为空')
    for r in weeks:
        if number(r.get('day_count'))!=7: add_error('非完整周：'+r.get('year_week',''))
    wk=sorted({r.get('year_week','') for r in weeks}); latest=wk[-1] if wk else ''
    if not re.fullmatch(r'\d{4}-W\d{2}',latest): add_error('无法识别最新周次')
    for r in status:
        if r.get('export_end_week')!=latest: add_error('店铺取数截止与周次维度不一致')
        if r.get('latest_week_key')!=r.get('common_week_key'): warnings.append(f"{r.get('shop_key')} 有更新周次但被共同截止周限制")
        if number(r.get('actual_weeks'))!=len(wk): add_error('实际取数周数与周次维度不一致')
    cov={(r['shop_key'],r['year_week']):r for r in data['AI数据覆盖核查']}
    expected={(r['shop_key'],w) for r in status for w in wk}
    if set(cov)!=expected: add_error('数据覆盖表的店铺周次组合不完整')
    for col,t in FACTS.items():
        counts=Counter((r.get('shop_key'),r.get('year_week')) for r in data[t])
        for k in expected|set(counts):
            if k not in cov or number(cov[k].get(col))!=counts[k]: add_error(f'{t} 覆盖行数与核查表不一致：{k}')
        if not data[t]: warnings.append(f'{t} 无数据；对应分析不可用')
    warnings += ['CAM/TR、AD、PL、ST 统计覆盖不同，不可跨表相加。','合集 Campaign 指标属于广告活动整体，不等于单个 ASIN。','核查为导出文件内部一致性检查，不能证明源数据库无误。']
    return {'passed':not errors,'errors':errors,'warnings':warnings,'rows':stats,'latest_week':latest,'weeks':wk,'shops':len(status),'products':len(data['产品维度表']),'refresh_utc':sorted({r.get('refresh_utc','') for r in status})}

def subset(data,scope,shop='',product=''):
    """Filter only after validating complete source. Preserve original campaign scope metrics."""
    if scope=='all': return data
    products=[r for r in data['产品维度表'] if r.get('shop','').casefold()==shop.casefold()]
    if scope=='product':
        products=[r for r in products if product.casefold() in {r.get(x,'').casefold() for x in ('category','management_group','asin')}]
    if not products: raise ValueError('没有匹配的产品，请使用真实店铺、类目、管理分组或 ASIN。')
    pkeys={r['product_key'] for r in products}
    bridge=[r for r in data['产品Campaign周次桥接表'] if r['product_key'] in pkeys]
    cw={r['campaign_week_key'] for r in bridge}; ck={r['campaign_key'] for r in bridge}
    if scope=='shop':
        cw={r['campaign_week_key'] for r in data['AI广告投放范围'] if r['shop_key'].casefold()==shop.casefold()}; ck={r['campaign_key'] for r in data['AI广告投放范围'] if r['campaign_week_key'] in cw}
    out={}
    for t,rows in data.items():
        if t=='产品维度表': out[t]=products; continue
        if t=='周次维度表': out[t]=rows; continue
        if t=='AI数据覆盖核查': out[t]=[]; continue
        out[t]=[r for r in rows if ('product_key' not in r or r['product_key'] in pkeys) and ('campaign_week_key' not in r or r['campaign_week_key'] in cw) and ('campaign_key' not in r or r['campaign_key'] in ck) and ('shop_key' not in r or r['shop_key'].casefold()==shop.casefold()) and ('shop' not in r or r['shop'].casefold()==shop.casefold())]
    from collections import Counter
    counts={col:Counter((r['shop_key'],r['year_week']) for r in out[t]) for col,t in FACTS.items()}
    out['AI数据覆盖核查']=[{'shop_key':s['shop_key'],'year_week':w['year_week'],**{col:str(c[(s['shop_key'],w['year_week'])]) for col,c in counts.items()}} for s in out['AI店铺取数状态'] for w in out['周次维度表']]
    return out

def package(folder,output,scope='all',shop='',product='',fmt='csv'):
    data,headers=read_tables(folder); source=validate(data,headers)
    if not source['passed']: raise ValueError('数据核查未通过：\n'+'\n'.join(source['errors'][:20]))
    data=subset(data,scope,shop,product); report=validate(data,headers)
    if not report['passed']: raise ValueError('筛选后数据核查未通过：\n'+'\n'.join(report['errors'][:20]))
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    suffix='' if scope=='all' else '-'+re.sub(r'[^\w\-]','_',shop+('-'+product if product else ''))[:80]
    name=report['latest_week']+suffix; destination=output/(name+'.zip')
    if destination.exists(): destination=output/(name+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.zip')
    with tempfile.TemporaryDirectory(dir=output,prefix='.adbridge-') as temp:
        root=Path(temp); manifest={'schema_version':'1.0','created_utc':datetime.now(timezone.utc).isoformat(),'scope':scope,'shop':shop,'product':product,'latest_week':report['latest_week'],'history_weeks':len(report['weeks']),'shop_count':report['shops'],'product_count':report['products'],'format':fmt,'validation_passed':True,'tables':{}}
        for t,rows in data.items():
            p=root/(t+'.csv')
            with p.open('w',encoding='utf-8-sig',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=headers[t]); writer.writeheader(); writer.writerows(rows)
            if fmt=='parquet':
                import pyarrow as pa, pyarrow.parquet as pq
                # Preserve all original textual identifiers and precision, no inferred numeric coercion.
                q=p.with_suffix('.parquet'); pq.write_table(pa.table({k:pa.array([r[k] for r in rows],type=pa.string()) for k in headers[t]}),q); p.unlink(); p=q
            manifest['tables'][t]={'rows':len(rows),'columns':headers[t],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
        (root/'数据质量报告.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        (root/'数据说明.md').write_text('# 广告分析数据包\n\n只读导出；指标字段为原始值，Parquet 列为字符串，计算时显式转换。\n\n- 周次以公司周次维度为准。\n- 按店铺+单品或类目分析，不跨币种合并金额。\n- campaign_week_key 关联广告周维度；product_key 关联产品；target_key 关联投放；合集通过桥接表关联，禁止重复计入。\n- CAM/TR 属于整个活动；AD 属于负责商品；PL/ST 覆盖可能不同。\n- 筛选导出时 AI广告投放范围 仍是原始负责范围的统计，并非当前子集的 ASIN 归因；覆盖核查已按当前文件重算。\n- 未提供价格历史、库存或操作日志时不得推断实际调整原因。\n- 目标 ACOS 空值表示未知，不自动填充。\n',encoding='utf-8')
        ztmp=root/'package.tmp'
        with zipfile.ZipFile(ztmp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in root.iterdir():
                if p!=ztmp: z.write(p,p.name)
        os.replace(ztmp,destination)
    return destination,report

def record(path,report):
    ROOT.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(ROOT/'history.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS exports (id INTEGER PRIMARY KEY,created TEXT,path TEXT,week TEXT,products INTEGER)')
        db.execute('INSERT INTO exports(created,path,week,products) VALUES(?,?,?,?)',(datetime.now().isoformat(timespec='seconds'),str(path),report['latest_week'],report['products']))

def history():
    ROOT.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(ROOT/'history.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS exports (id INTEGER PRIMARY KEY,created TEXT,path TEXT,week TEXT,products INTEGER)')
        return db.execute('SELECT id,created,path,week,products FROM exports ORDER BY id DESC').fetchall()
