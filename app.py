"""AdBridge desktop application. Python 3.11+, Windows for live Power BI."""
import argparse, base64, json, os, sys, tempfile, zipfile
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QColor, QPalette
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QLineEdit,QComboBox,QFileDialog,QTabWidget,QTableWidget,QTableWidgetItem,QHeaderView,QMessageBox,QProgressBar,QTextEdit)
from paper import apply_paper_theme, section, stat, UpdatePage
from updates import VERSION
from PySide6.QtWidgets import QFrame, QScrollArea
from core import ROOT, TABLES, find_dscmd, run_export, package, record, history, read_tables, validate

CONFIG=ROOT/'settings.json'
def load_config():
    try: return json.loads(CONFIG.read_text(encoding='utf-8'))
    except (OSError,ValueError): return {}
def save_config(cfg):
    ROOT.mkdir(parents=True,exist_ok=True); CONFIG.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
def external_path():
    return Path(os.environ.get('CommonProgramFiles(x86)',r'C:\Program Files (x86)\Common Files'))/'Microsoft Shared/Power BI Desktop/External Tools/AdBridge.pbitool.json'
def registration():
    if not getattr(sys,'frozen',False): raise RuntimeError('请使用打包后的 AdBridge.exe 注册外部工具。')
    # Small bundled PNG generated from the application icon.
    icon_path=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'icon.png'
    return {'version':VERSION,'name':'AdBridge','description':'AI广告数据导出助手','path':sys.executable,'arguments':'--server "%server%" --database "%database%"','iconData':'image/png;base64,'+base64.b64encode(icon_path.read_bytes()).decode()}
class Worker(QThread):
    done=Signal(object,object); failed=Signal(str); status=Signal(str)
    def __init__(self,exe,server,db,out,scope,shop,product,fmt,action):
        super().__init__(); self.args=(exe,server,db,out,scope,shop,product,fmt,action)
    def run(self):
        try:
            exe,server,db,out,scope,shop,product,fmt,action=self.args
            with tempfile.TemporaryDirectory(prefix='adbridge-') as folder:
                self.status.emit('正在读取 Power BI 数据模型（17张表）…'); run_export(exe,server,db,folder)
                self.status.emit('正在检查周次、关联键及数据覆盖…')
                if action=='preview':
                    d,h=read_tables(folder); report=validate(d,h)
                    if not report['passed']: raise ValueError('\n'.join(report['errors'][:20]))
                    self.done.emit(None,report); return
                self.status.emit('正在生成标准化数据包…'); p,report=package(folder,out,scope,shop,product,fmt)
                record(p,report); self.done.emit(str(p),report)
        except Exception as e: self.failed.emit(str(e))
class Window(QMainWindow):
    def __init__(self,server='',database=''):
        super().__init__(); self.cfg=load_config(); self.worker=None; self.setWindowTitle('AdBridge · 广告数据桥'); self.resize(1080,790); self.setMinimumSize(800,560)
        base=QWidget(); layout=QVBoxLayout(base); layout.setContentsMargins(24,22,24,22); layout.setSpacing(12)
        hero, hl=section()
        heading=QLabel('POWER BI  /  AI 广告分析'); heading.setObjectName('eyebrow'); hl.addWidget(heading)
        title=QLabel('AdBridge'); title.setObjectName('hero'); hl.addWidget(title)
        sub=QLabel('广告数据桥  ·  本地读取、校验与打包，不自动上传'); sub.setObjectName('muted'); hl.addWidget(sub)
        layout.addWidget(hero)
        tabs=QTabWidget(); tabs.setDocumentMode(True); layout.addWidget(tabs,1); self.setCentralWidget(base)
        home=QWidget(); outer=QVBoxLayout(home); outer.setContentsMargins(0,12,0,0)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame); outer.addWidget(scroll)
        body=QWidget(); scroll.setWidget(body); h=QVBoxLayout(body); h.setContentsMargins(2,2,2,2); h.setSpacing(12)
        summary, sl=section('数据概览'); stats=QHBoxLayout(); self.stat_values=[]
        for label in ('最新周次','覆盖店铺','产品数量','数据表'):
            w,v=stat(label); stats.addWidget(w,1); self.stat_values.append(v)
        sl.addLayout(stats); h.addWidget(summary)
        columns=QHBoxLayout(); columns.setSpacing(12); h.addLayout(columns)
        task, task_layout=section('导出任务'); columns.addWidget(task,3)
        side=QVBoxLayout(); side.setSpacing(12); columns.addLayout(side,2)
        self.server=QLineEdit(server or self.cfg.get('server','AI广告分析数据中心.pbix')); self.db=QLineEdit(database or ''); self.db.setPlaceholderText('通过 Power BI 启动时自动填写；按文件名连接时留空')
        self.scope=QComboBox(); self.scope.addItems(['全部负责产品','指定店铺','指定产品 / 类目']); self.shop=QLineEdit(); self.shop.setPlaceholderText('请输入真实店铺名称'); self.product=QLineEdit(); self.product.setPlaceholderText('类目、管理分组或 ASIN（精确匹配）'); self.scope.currentIndexChanged.connect(self.scope_changed)
        self.out=QLineEdit(self.cfg.get('out',str(Path.home()/'Documents'/'AdBridge'))); self.fmt=QComboBox(); self.fmt.addItems(['CSV','Parquet（字符串列）']); self.fmt.setCurrentIndex(int(self.cfg.get('fmt',0)))
        form=QFormLayout(); form.addRow('本地模型',self.server); form.addRow('数据库名称',self.db); form.addRow('导出范围',self.scope); form.addRow('店铺',self.shop); form.addRow('产品 / 类目',self.product); form.addRow('保存位置',self.picker(self.out,True)); form.addRow('格式',self.fmt); task_layout.addLayout(form); self.scope_changed(0)
        model, ml=section('模型状态'); self.info=QLabel('尚未验证连接。请先打开并刷新 AI 广告分析数据中心。'); self.info.setWordWrap(True); self.info.setTextFormat(Qt.TextFormat.PlainText); ml.addWidget(self.info); side.addWidget(model)
        contents, cl=section('数据包内容')
        for line in ('17 张业务与核查表','数据字典、manifest 与质量报告','完整性校验与 ZIP 打包','本地处理，不自动上传'):
            label=QLabel(line); label.setWordWrap(True); label.setObjectName('muted'); cl.addWidget(label)
        side.addWidget(contents)
        recent, rl=section('最近一次导出'); self.recent=QLabel('暂无记录'); self.recent.setWordWrap(True); self.recent.setTextFormat(Qt.TextFormat.PlainText); rl.addWidget(self.recent)
        self.recent_button=QPushButton('打开所在文件夹'); self.recent_button.clicked.connect(self.open_recent); rl.addWidget(self.recent_button); side.addWidget(recent); side.addStretch(1)
        self.status=QLabel('就绪'); self.status.setWordWrap(True); self.status.setTextFormat(Qt.TextFormat.PlainText); self.status.setObjectName('muted'); task_layout.addWidget(self.status)
        self.progress=QProgressBar(); self.progress.setRange(0,1); self.progress.setValue(0); task_layout.addWidget(self.progress)
        row=QHBoxLayout(); self.preview=QPushButton('检查模型'); self.export=QPushButton('一键导出 AI 数据包'); self.export.setObjectName('primary'); row.addWidget(self.preview); row.addWidget(self.export,2); task_layout.addLayout(row); task_layout.addStretch(1); h.addStretch(1)
        self.preview.clicked.connect(lambda:self.start('preview')); self.export.clicked.connect(lambda:self.start('export')); tabs.addTab(home,'首页')
        hist=QWidget(); l=QVBoxLayout(hist); l.setContentsMargins(8,16,8,8); self.history_summary=QLabel('暂无记录'); self.history_summary.setObjectName('sectionTitle'); l.addWidget(self.history_summary); self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(['导出时间','周次','产品数','文件']); self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch); self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); l.addWidget(self.table)
        buttons=QHBoxLayout();
        for label,fn in [('刷新记录',self.reload_history),('打开文件位置',self.open_location),('移除记录',self.remove_history)]:
            b=QPushButton(label); b.clicked.connect(fn); buttons.addWidget(b)
        l.addLayout(buttons); tabs.addTab(hist,'导出记录'); self.update_page=UpdatePage(self); tabs.addTab(self.update_page,'更新中心')
        settings=QWidget(); s=QVBoxLayout(settings); s.setContentsMargins(16,20,16,16); s.setSpacing(12); title=QLabel('环境与偏好'); title.setObjectName('sectionTitle'); s.addWidget(title); self.exe=QLineEdit(self.cfg.get('exe') or find_dscmd()); f=QFormLayout(); f.addRow('DSCMD 路径',self.picker(self.exe,False)); self.theme=QComboBox(); self.theme.addItems(['跟随系统','浅色','深色']); self.theme.setCurrentIndex(self.cfg.get('theme',0)); self.theme.currentIndexChanged.connect(self.apply_theme); f.addRow('主题',self.theme); s.addLayout(f)
        for label,fn in [('检测 DAX Studio',self.detect),('注册 Power BI 外部工具',self.register),('保存设置',self.persist)]:
            b=QPushButton(label); b.clicked.connect(fn); s.addWidget(b)
        note=QLabel('外部工具注册可能需要管理员权限；直接启动时需 DAX Studio 3.3+，并且 Power BI 文件已打开。所有导出及历史记录保留在本机。'); note.setWordWrap(True); s.addWidget(note); about=QLabel('AdBridge '+VERSION+'  ·  本地数据导出工具'); about.setObjectName('muted'); s.addWidget(about); s.addStretch(); tabs.addTab(settings,'设置')
        self.reload_history(); self.apply_theme(self.theme.currentIndex())
    def picker(self,edit,folder):
        w=QWidget(); l=QHBoxLayout(w); l.setContentsMargins(0,0,0,0); l.addWidget(edit); b=QPushButton('浏览'); l.addWidget(b)
        def choose():
            value=QFileDialog.getExistingDirectory(self,'选择文件夹',edit.text()) if folder else QFileDialog.getOpenFileName(self,'选择 dscmd.exe','','可执行文件 (*.exe)')[0]
            if value: edit.setText(value)
        b.clicked.connect(choose); return w
    def scope_changed(self,i): self.shop.setEnabled(i>0); self.product.setEnabled(i==2)
    def apply_theme(self,i):
        apply_paper_theme(QApplication.instance(),i)
    def persist(self):
        save_config({'server':self.server.text(),'out':self.out.text(),'exe':self.exe.text(),'fmt':self.fmt.currentIndex(),'theme':self.theme.currentIndex()}); self.status.setText('设置已保存')
    def detect(self):
        p=find_dscmd()
        if p:self.exe.setText(p)
        QMessageBox.information(self,'环境检查','已找到：'+p if p else '未自动找到 dscmd.exe，请手动定位 DAX Studio 安装目录。')
    def register(self):
        try:
            p=external_path(); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(registration(),ensure_ascii=False),encoding='utf-8'); QMessageBox.information(self,'注册成功','请重新启动 Power BI Desktop。')
        except Exception as e: QMessageBox.warning(self,'注册失败',str(e)+'\n如无写入权限，请使用安装程序或联系管理员。')
    def start(self,action):
        if self.update_page.busy(): QMessageBox.information(self,'正在更新','请完成更新操作后再导出。'); return
        self.persist(); i=self.scope.currentIndex(); shop=self.shop.text().strip() if i else ''; product=self.product.text().strip() if i==2 else ''
        if action=='export' and ((i and not shop) or (i==2 and not product)):
            QMessageBox.warning(self,'信息不完整','请填写导出范围。'); return
        if not self.exe.text().strip(): QMessageBox.warning(self,'缺少 DSCMD','请在设置中定位 DAX Studio 的 dscmd.exe。'); return
        if action=='export' and not self.out.text().strip(): QMessageBox.warning(self,'保存位置','请选择保存位置。'); return
        self.preview.setEnabled(False); self.export.setEnabled(False); self.progress.setRange(0,0)
        self.worker=Worker(self.exe.text().strip(),self.server.text().strip(),self.db.text().strip(),self.out.text().strip(),['all','shop','product'][i],shop,product,['csv','parquet'][self.fmt.currentIndex()],action)
        self.worker.status.connect(self.status.setText); self.worker.done.connect(self.success); self.worker.failed.connect(self.fail); self.worker.finished.connect(self.finished); self.worker.start()
    def success(self,path,report):
        self.info.setText(f"核查通过 · {len(report['weeks'])} 个完整周\n刷新时间：{', '.join(report['refresh_utc'])}")
        for label,value in zip(self.stat_values,[report['latest_week'],report['shops'],report['products'],len(report['rows'])]): label.setText(str(value))
        self.status.setText('核查通过' if path is None else '导出完成：'+path); self.reload_history()
        if path: QMessageBox.information(self,'导出完成',path+'\n\n'+ '\n'.join(report['warnings']))
    def fail(self,msg):
        self.status.setText('操作失败：'+msg); self.info.setText('当前核查未通过。'); self.progress.setValue(0)
        for v in self.stat_values: v.setText('—')
        QMessageBox.warning(self,'操作失败',msg)
    def finished(self): self.preview.setEnabled(True); self.export.setEnabled(True); self.progress.setRange(0,1); self.progress.setValue(1)
    def reload_history(self):
        self.items=history(); self.table.setRowCount(len(self.items)); self.history_summary.setText(f'共 {len(self.items)} 条导出记录'); self.recent_button.setEnabled(bool(self.items)); self.recent.setText(f'{Path(self.items[0][2]).name}\n{self.items[0][1]} · {self.items[0][4]} 个产品' if self.items else '暂无记录')
        for row,(_,created,path,week,products) in enumerate(self.items):
            for col,value in enumerate((created,week,str(products),path)): self.table.setItem(row,col,QTableWidgetItem(value))
    def open_recent(self):
        if self.items:
            p=Path(self.items[0][2]).parent
            if p.exists(): os.startfile(str(p))
            else: QMessageBox.information(self,'文件夹不存在','该导出目录已移动或删除。')
    def open_location(self):
        row=self.table.currentRow()
        if row>=0:
            p=Path(self.items[row][2]);
            if p.parent.exists(): os.startfile(str(p.parent))
    def remove_history(self):
        import sqlite3
        row=self.table.currentRow()
        if row>=0 and QMessageBox.question(self,'移除记录','仅删除历史记录，不删除实际文件。继续？')==QMessageBox.StandardButton.Yes:
            with sqlite3.connect(ROOT/'history.sqlite') as db: db.execute('DELETE FROM exports WHERE id=?',(self.items[row][0],))
            self.reload_history()
    def closeEvent(self,event):
        if (self.worker and self.worker.isRunning()) or self.update_page.busy(): QMessageBox.information(self,'正在处理','请等待当前导出或更新操作完成后关闭。'); event.ignore()
        else: self.persist(); event.accept()
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--server',default=''); parser.add_argument('--database',default=''); parser.add_argument('--register',action='store_true'); args=parser.parse_args()
    if args.register:
        p=external_path(); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(registration(),ensure_ascii=False),encoding='utf-8'); sys.exit(0)
    app=QApplication(sys.argv[:1]); SYSTEM_PALETTE=app.palette(); icon=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'icon.png'; app.setWindowIcon(QIcon(str(icon))); w=Window(args.server,args.database); w.show(); sys.exit(app.exec())
