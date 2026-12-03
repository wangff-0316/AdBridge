"""AdBridge desktop application. Python 3.11+, Windows for live Power BI."""
import argparse, base64, json, os, sys, tempfile, zipfile
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QColor, QPalette
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QLineEdit,QComboBox,QFileDialog,QTabWidget,QTableWidget,QTableWidgetItem,QHeaderView,QMessageBox,QProgressBar,QTextEdit)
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
    return {'version':'1.0.0','name':'AdBridge','description':'AI广告数据导出助手','path':sys.executable,'arguments':'--server "%server%" --database "%database%"','iconData':'image/png;base64,'+base64.b64encode(icon_path.read_bytes()).decode()}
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
        super().__init__(); self.cfg=load_config(); self.worker=None; self.setWindowTitle('AdBridge · 广告数据桥'); self.resize(820,660)
        base=QWidget(); layout=QVBoxLayout(base); layout.setContentsMargins(24,22,24,22); layout.setSpacing(12)
        title=QLabel('AdBridge'); title.setStyleSheet('font-size: 30px;font-weight:700;'); layout.addWidget(title)
        layout.addWidget(QLabel('广告数据桥  /  本地读取 · 校验 · 打包 · 不自动上传'))
        tabs=QTabWidget(); layout.addWidget(tabs); self.setCentralWidget(base)
        home=QWidget(); h=QVBoxLayout(home); h.setContentsMargins(20,20,20,20); h.setSpacing(12)
        self.server=QLineEdit(server or self.cfg.get('server','AI广告分析数据中心.pbix')); self.db=QLineEdit(database or ''); self.db.setPlaceholderText('通过 Power BI 启动时自动填写；按文件名连接时留空')
        self.scope=QComboBox(); self.scope.addItems(['全部负责产品','指定店铺','指定产品 / 类目']); self.shop=QLineEdit(); self.shop.setPlaceholderText('请输入真实店铺名称'); self.product=QLineEdit(); self.product.setPlaceholderText('类目、管理分组或 ASIN（精确匹配）'); self.scope.currentIndexChanged.connect(self.scope_changed)
        self.out=QLineEdit(self.cfg.get('out',str(Path.home()/'Documents'/'AdBridge'))); self.fmt=QComboBox(); self.fmt.addItems(['CSV','Parquet（字符串列）']); self.fmt.setCurrentIndex(int(self.cfg.get('fmt',0)))
        form=QFormLayout(); form.addRow('本地模型',self.server); form.addRow('数据库名称',self.db); form.addRow('导出范围',self.scope); form.addRow('店铺',self.shop); form.addRow('产品 / 类目',self.product); form.addRow('保存位置',self.picker(self.out,True)); form.addRow('格式',self.fmt); h.addLayout(form); self.scope_changed(0)
        self.info=QLabel('尚未验证连接。请先打开并刷新 AI 广告分析数据中心。'); self.info.setWordWrap(True); h.addWidget(self.info)
        self.status=QLabel('就绪'); self.status.setWordWrap(True); h.addWidget(self.status)
        self.progress=QProgressBar(); self.progress.setRange(0,1); self.progress.setValue(0); h.addWidget(self.progress)
        row=QHBoxLayout(); self.preview=QPushButton('检查模型'); self.export=QPushButton('一键导出 AI 数据包'); self.export.setObjectName('primary'); row.addWidget(self.preview); row.addWidget(self.export,2); h.addLayout(row); h.addStretch()
        self.preview.clicked.connect(lambda:self.start('preview')); self.export.clicked.connect(lambda:self.start('export')); tabs.addTab(home,'首页')
        hist=QWidget(); l=QVBoxLayout(hist); self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(['导出时间','周次','产品数','文件']); self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch); self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); l.addWidget(self.table)
        buttons=QHBoxLayout();
        for label,fn in [('刷新记录',self.reload_history),('打开文件位置',self.open_location),('移除记录',self.remove_history)]:
            b=QPushButton(label); b.clicked.connect(fn); buttons.addWidget(b)
        l.addLayout(buttons); tabs.addTab(hist,'导出记录')
        settings=QWidget(); s=QVBoxLayout(settings); self.exe=QLineEdit(self.cfg.get('exe') or find_dscmd()); f=QFormLayout(); f.addRow('DSCMD 路径',self.picker(self.exe,False)); self.theme=QComboBox(); self.theme.addItems(['跟随系统','浅色','深色']); self.theme.setCurrentIndex(self.cfg.get('theme',0)); self.theme.currentIndexChanged.connect(self.apply_theme); f.addRow('主题',self.theme); s.addLayout(f)
        for label,fn in [('检测 DAX Studio',self.detect),('注册 Power BI 外部工具',self.register),('保存设置',self.persist)]:
            b=QPushButton(label); b.clicked.connect(fn); s.addWidget(b)
        note=QLabel('外部工具注册可能需要管理员权限；直接启动时需 DAX Studio 3.3+，并且 Power BI 文件已打开。所有导出及历史记录保留在本机。'); note.setWordWrap(True); s.addWidget(note); s.addStretch(); tabs.addTab(settings,'设置')
        self.reload_history(); self.apply_theme(self.theme.currentIndex())
    def picker(self,edit,folder):
        w=QWidget(); l=QHBoxLayout(w); l.setContentsMargins(0,0,0,0); l.addWidget(edit); b=QPushButton('浏览'); l.addWidget(b)
        def choose():
            value=QFileDialog.getExistingDirectory(self,'选择文件夹',edit.text()) if folder else QFileDialog.getOpenFileName(self,'选择 dscmd.exe','','可执行文件 (*.exe)')[0]
            if value: edit.setText(value)
        b.clicked.connect(choose); return w
    def scope_changed(self,i): self.shop.setEnabled(i>0); self.product.setEnabled(i==2)
    def apply_theme(self,i):
        app=QApplication.instance(); app.setStyle('Fusion'); palette=app.style().standardPalette()
        if i==2:
            for role,color in [(QPalette.ColorRole.Window,'#181d25'),(QPalette.ColorRole.WindowText,'#f0f3f8'),(QPalette.ColorRole.Base,'#222b36'),(QPalette.ColorRole.Text,'#f0f3f8'),(QPalette.ColorRole.Button,'#283545'),(QPalette.ColorRole.ButtonText,'#f0f3f8'),(QPalette.ColorRole.Highlight,'#3975bb'),(QPalette.ColorRole.HighlightedText,'#ffffff')]: palette.setColor(role,QColor(color))
        elif i==0: palette=SYSTEM_PALETTE
        app.setPalette(palette); app.setStyleSheet('QWidget {font-family: "Microsoft YaHei UI", "Segoe UI"; font-size: 13px;} QLineEdit,QComboBox {padding:7px;border-radius:5px;border:1px solid palette(mid);} QPushButton {padding:9px 14px;border-radius:5px;border:1px solid palette(mid);} QPushButton#primary {background:#3168aa;color:white;font-weight:600;} QPushButton:disabled {color:palette(mid);} QTabBar::tab {padding:10px 24px;}')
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
        self.persist(); i=self.scope.currentIndex(); shop=self.shop.text().strip() if i else ''; product=self.product.text().strip() if i==2 else ''
        if action=='export' and ((i and not shop) or (i==2 and not product)):
            QMessageBox.warning(self,'信息不完整','请填写导出范围。'); return
        if not self.exe.text().strip(): QMessageBox.warning(self,'缺少 DSCMD','请在设置中定位 DAX Studio 的 dscmd.exe。'); return
        if action=='export' and not self.out.text().strip(): QMessageBox.warning(self,'保存位置','请选择保存位置。'); return
        self.preview.setEnabled(False); self.export.setEnabled(False); self.progress.setRange(0,0)
        self.worker=Worker(self.exe.text().strip(),self.server.text().strip(),self.db.text().strip(),self.out.text().strip(),['all','shop','product'][i],shop,product,['csv','parquet'][self.fmt.currentIndex()],action)
        self.worker.status.connect(self.status.setText); self.worker.done.connect(self.success); self.worker.failed.connect(self.fail); self.worker.finished.connect(self.finished); self.worker.start()
    def success(self,path,report):
        self.info.setText(f"已验证 · {report['latest_week']} · {len(report['weeks'])}周 · {report['shops']}店铺 · {report['products']}产品\n刷新时间：{', '.join(report['refresh_utc'])}")
        self.status.setText('核查通过' if path is None else '导出完成：'+path); self.reload_history()
        if path: QMessageBox.information(self,'导出完成',path+'\n\n'+ '\n'.join(report['warnings']))
    def fail(self,msg): self.status.setText('操作失败：'+msg); QMessageBox.warning(self,'操作失败',msg)
    def finished(self): self.preview.setEnabled(True); self.export.setEnabled(True); self.progress.setRange(0,1); self.progress.setValue(1)
    def reload_history(self):
        self.items=history(); self.table.setRowCount(len(self.items))
        for row,(_,created,path,week,products) in enumerate(self.items):
            for col,value in enumerate((created,week,str(products),path)): self.table.setItem(row,col,QTableWidgetItem(value))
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
        if self.worker and self.worker.isRunning(): QMessageBox.information(self,'正在导出','请等待当前操作完成后关闭。'); event.ignore()
        else: self.persist(); event.accept()
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--server',default=''); parser.add_argument('--database',default=''); parser.add_argument('--register',action='store_true'); args=parser.parse_args()
    if args.register:
        p=external_path(); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(registration(),ensure_ascii=False),encoding='utf-8'); sys.exit(0)
    app=QApplication(sys.argv[:1]); SYSTEM_PALETTE=app.palette(); icon=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'icon.png'; app.setWindowIcon(QIcon(str(icon))); w=Window(args.server,args.database); w.show(); sys.exit(app.exec())
