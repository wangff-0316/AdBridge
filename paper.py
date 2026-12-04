"""Warm paper / clay Qt components and the update page."""
import os, sys, webbrowser
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QVBoxLayout,QHBoxLayout,QPushButton,QTextEdit,QProgressBar,QMessageBox)
from core import ROOT
from updates import VERSION,RELEASES,latest,update_info,download,verify_file

def section(title=None):
    frame=QFrame(); frame.setObjectName("paperCard")
    layout=QVBoxLayout(frame); layout.setContentsMargins(20,16,20,16); layout.setSpacing(10)
    if title:
        label=QLabel(title); label.setObjectName("sectionTitle"); layout.addWidget(label)
    return frame,layout

def stat(title):
    frame=QWidget(); layout=QVBoxLayout(frame); layout.setContentsMargins(8,6,8,6); layout.setSpacing(3)
    value=QLabel("—"); value.setObjectName("statValue"); label=QLabel(title); label.setObjectName("muted")
    layout.addWidget(value); layout.addWidget(label); return frame,value

def apply_paper_theme(app,index):
    dark=index==2 or (index==0 and app.styleHints().colorScheme()==Qt.ColorScheme.Dark)
    c=dict(zip(("bg","surface","raised","text","muted","border","control","accent","hover","on","soft"),("#201F1B","#2A2823","#34312A","#F3EFE4","#C4BEAF","#554F45","#A29A89","#F0A68B","#FFD0BB","#252420","#4C3028") if dark else ("#FAF9F5","#FFFDF8","#F0EEE5","#252420","#615D53","#D4D0C3","#817B70","#A4472E","#863722","#FFFDF8","#F3E0D6")))
    app.setStyle("Fusion"); palette=app.style().standardPalette()
    for role,key in ((QPalette.ColorRole.Window,"bg"),(QPalette.ColorRole.WindowText,"text"),(QPalette.ColorRole.Base,"surface"),(QPalette.ColorRole.AlternateBase,"raised"),(QPalette.ColorRole.Text,"text"),(QPalette.ColorRole.Button,"surface"),(QPalette.ColorRole.ButtonText,"text"),(QPalette.ColorRole.Highlight,"accent"),(QPalette.ColorRole.HighlightedText,"on"),(QPalette.ColorRole.PlaceholderText,"muted")): palette.setColor(role,QColor(c[key]))
    app.setPalette(palette)
    app.setStyleSheet(f"""
    QWidget {{font-family:'Microsoft YaHei UI','Segoe UI';font-size:13px;color:{c['text']};}}
    QMainWindow,QScrollArea,QTabWidget::pane {{background:{c['bg']};border:none;}}
    QFrame#paperCard {{background:{c['surface']};border:1px solid {c['border']};border-radius:16px;}}
    QLabel#hero {{font-family:Georgia;font-size:34px;font-weight:400;}}
    QLabel#eyebrow,QLabel#muted {{color:{c['muted']};}}
    QLabel#sectionTitle {{font-size:17px;font-weight:600;}}
    QLabel#statValue {{font-size:24px;font-weight:600;}}
    QLineEdit,QComboBox,QTextEdit {{background:{c['surface']};border:1px solid {c['control']};border-radius:8px;padding:8px;}}
    QLineEdit:focus,QComboBox:focus,QTextEdit:focus,QPushButton:focus {{border:2px solid {c['accent']};}}
    QLineEdit:disabled {{color:{c['muted']};background:{c['raised']};border-color:{c['border']};}}
    QPushButton {{background:{c['surface']};border:1px solid {c['control']};border-radius:8px;padding:10px 15px;}}
    QPushButton:hover {{background:{c['raised']};}}
    QPushButton#primary {{background:{c['accent']};color:{c['on']};border-color:{c['accent']};font-weight:600;}}
    QPushButton#primary:hover {{background:{c['hover']};}}
    QPushButton:disabled,QPushButton#primary:disabled {{color:{c['muted']};background:{c['raised']};border-color:{c['border']};}}
    QTabBar::tab {{color:{c['muted']};padding:11px 24px;border-radius:8px;margin:2px;}}
    QTabBar::tab:selected {{background:{c['soft']};color:{c['accent']};font-weight:600;}}
    QHeaderView::section {{background:{c['raised']};border:none;border-bottom:1px solid {c['border']};padding:9px;}}
    QTableWidget {{background:{c['surface']};border:1px solid {c['border']};gridline-color:{c['border']};}}
    QTableWidget::item:selected {{background:{c['soft']};color:{c['text']};}}
    QProgressBar {{background:{c['raised']};border:1px solid {c['border']};border-radius:6px;min-height:12px;text-align:center;}}
    QProgressBar::chunk {{background:{c['accent']};border-radius:5px;}}
    """)

class UpdateWorker(QThread):
    ready=Signal(object); failed=Signal(str); progress=Signal(int,int)
    def __init__(self,info=None): super().__init__(); self.info=info
    def run(self):
        try:
            if self.info is None: self.ready.emit(latest())
            else: self.ready.emit(download(self.info,ROOT/"updates",lambda a,b:self.progress.emit(a,b)))
        except Exception as exc: self.failed.emit(str(exc))

class UpdatePage(QWidget):
    def __init__(self,window):
        super().__init__(); self.window=window; self.worker=None; self.info=None; self.verified=None
        l=QVBoxLayout(self); l.setContentsMargins(8,16,8,8); l.setSpacing(14)
        card,c=section("软件更新"); version=QLabel("AdBridge "+VERSION); version.setObjectName("statValue"); c.addWidget(version)
        self.status=QLabel("尚未检查更新。仅在点击检查时连接 GitHub，不发送广告数据。"); self.status.setWordWrap(True); self.status.setTextFormat(Qt.TextFormat.PlainText); c.addWidget(self.status)
        self.progress=QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(0); self.progress.hide(); c.addWidget(self.progress)
        row=QHBoxLayout(); self.check=QPushButton("检查更新"); self.get=QPushButton("下载更新"); self.get.setEnabled(False); self.get.setObjectName("primary"); self.check.clicked.connect(self.check_update); self.get.clicked.connect(self.download_update)
        self.install=QPushButton("安装更新"); self.install.setEnabled(False); self.install.clicked.connect(self.install_update); releases=QPushButton("发布页面"); releases.clicked.connect(lambda:webbrowser.open(RELEASES))
        for b in (self.check,self.get,self.install,releases): row.addWidget(b)
        c.addLayout(row); l.addWidget(card)
        notes,n=section("更新说明"); self.notes=QTextEdit(); self.notes.setReadOnly(True); self.notes.setPlaceholderText("正式版本的发布说明将在此显示。"); n.addWidget(self.notes); l.addWidget(notes,1)
        warn=QLabel("更新安装包尚无数字签名；安装可能需要管理员权限。便携版请从发布页面下载完整压缩包。"); warn.setObjectName("muted"); warn.setWordWrap(True); l.addWidget(warn)
    def busy(self): return bool(self.worker and self.worker.isRunning())
    def allowed(self):
        if self.busy() or (self.window.worker and self.window.worker.isRunning()):
            QMessageBox.information(self,"正在处理","请先完成当前任务。"); return False
        return True
    def start(self,info,callback):
        self.check.setEnabled(False); self.get.setEnabled(False); self.install.setEnabled(False)
        self.worker=UpdateWorker(info); self.worker.ready.connect(callback); self.worker.failed.connect(self.fail); self.worker.progress.connect(self.on_progress); self.worker.finished.connect(self.finished); self.worker.start()
    def check_update(self):
        if not self.allowed(): return
        self.info=None; self.verified=None; self.progress.hide(); self.status.setText("正在检查 GitHub Releases…"); self.start(None,self.checked)
    def checked(self,data):
        self.notes.setPlainText(str(data.get("body") or "无更新说明。"))
        try:
            self.info=update_info(data)
            self.status.setText("发现新版本 "+self.info["tag"] if self.info else "没有比当前版本更新的正式版本。")
        except ValueError as e: self.fail(str(e))
    def download_update(self):
        if self.info and self.allowed():
            self.verified=None; self.progress.show(); self.progress.setValue(0); self.status.setText("正在下载并校验安装包…"); self.start(self.info,self.downloaded)
    def on_progress(self,a,b): self.progress.setValue(int(100*a/b))
    def downloaded(self,value):
        self.verified=value; self.status.setText("下载完成，SHA-256 校验通过。可以确认安装。")
    def fail(self,error): self.status.setText("更新失败："+error)
    def finished(self):
        self.check.setEnabled(True); self.get.setEnabled(bool(self.info)); self.install.setEnabled(bool(self.verified))
    def install_update(self):
        if not self.verified or not self.allowed(): return
        path,digest=self.verified
        if not getattr(sys,"frozen",False) or not hasattr(os,"startfile"):
            QMessageBox.information(self,"安装更新",f"请手动安装：{path}"); return
        try:
            valid=verify_file(path,digest)
        except OSError: valid=False
        if not valid:
            self.verified=None; self.install.setEnabled(False); self.fail("安装文件缺失或已变更，请重新下载。"); return
        if not (Path(sys.executable).parent/"unins000.exe").exists():
            QMessageBox.information(self,"便携版","便携版请下载发布页面的便携压缩包并解压替换原目录。"); webbrowser.open(RELEASES); return
        if QMessageBox.question(self,"确认覆盖安装","即将关闭 AdBridge 并启动未签名安装程序。请遵守公司软件政策，继续？") != QMessageBox.StandardButton.Yes: return
        try:
            self.window.persist(); os.startfile(str(path)); self.window.close()
        except OSError as exc: self.fail(str(exc))
