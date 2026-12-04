"""Public release metadata and verified installer download; no business data leaves this module."""
import hashlib, json, re, tempfile, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit
from version import VERSION

REPO = "wangff-0316/AdBridge"
RELEASES = f"https://github.com/{REPO}/releases"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
SETUP = "AdBridge-Setup-x64.exe"
CHECKSUM = SETUP + ".sha256"
MAX_BYTES = 512 * 1024 * 1024
HOSTS = {"api.github.com","github.com","release-assets.githubusercontent.com","objects.githubusercontent.com"}

def version_tuple(s):
    m = re.fullmatch(r"v?(\d{1,5})\.(\d{1,5})\.(\d{1,5})",str(s))
    if not m: raise ValueError("不支持的正式版本号："+str(s))
    return tuple(map(int,m.groups()))

def trusted(url):
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname not in HOSTS or p.username or p.password or p.port not in (None,443):
        raise ValueError("不受信任的更新地址")
    return url

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return super().redirect_request(req,fp,code,msg,headers,trusted(newurl))

def request(url):
    opener=urllib.request.build_opener(Redirect())
    return opener.open(urllib.request.Request(trusted(url),headers={"User-Agent":"AdBridge/"+VERSION,"Accept":"application/vnd.github+json" if url==API else "application/octet-stream"}),timeout=40)

def latest():
    try:
        with request(API) as r: raw=r.read(2_000_001)
    except urllib.error.HTTPError as e:
        if e.code==404: raise ValueError("GitHub 尚未发布正式版本。") from e
        raise
    if len(raw)>2_000_000: raise ValueError("更新信息过大")
    return json.loads(raw)

def update_info(data,current=VERSION):
    tag=data.get("tag_name","")
    v=version_tuple(tag)
    if data.get("draft") or data.get("prerelease") or v<=version_tuple(current): return None
    prefix=f"{RELEASES}/download/{tag}/"
    assets={a.get("name"):a for a in data.get("assets",[])}
    result={"tag":tag,"body":str(data.get("body") or "无更新说明。")}
    for key,name in (("setup",SETUP),("sha",CHECKSUM)):
        a=assets.get(name)
        if not a or a.get("browser_download_url")!=prefix+name: raise ValueError("发布缺少正式安装包或校验文件："+name)
        result[key]=a["browser_download_url"]
    size=assets[SETUP].get("size")
    if not isinstance(size,int) or not 0<size<=MAX_BYTES: raise ValueError("安装包大小异常")
    result["size"]=size
    return result

def checksum_from_text(raw):
    m=re.fullmatch(rb"([0-9a-fA-F]{64})(?:[ \t]+\*?AdBridge-Setup-x64\.exe)?[ \t\r\n]*",raw)
    if not m: raise ValueError("SHA-256 校验文件格式无效")
    return m.group(1).decode().lower()

def download(info,root,progress=lambda a,b:None):
    if version_tuple(info["tag"])<=version_tuple(VERSION): raise ValueError("拒绝安装旧版本")
    prefix=f"{RELEASES}/download/{info['tag']}/"
    if info["setup"]!=prefix+SETUP or info["sha"]!=prefix+CHECKSUM: raise ValueError("更新地址不匹配")
    with request(info["sha"]) as r: expected=checksum_from_text(r.read(1024))
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=info["tag"]+"-",dir=root))
    part=folder/(SETUP+".part"); dest=folder/SETUP
    try:
        h=hashlib.sha256(); size=0
        with request(info["setup"]) as r, part.open("wb") as f:
            while True:
                chunk=r.read(256*1024)
                if not chunk: break
                size+=len(chunk)
                if size>info["size"] or size>MAX_BYTES: raise ValueError("下载大小超出预期")
                h.update(chunk); f.write(chunk); progress(size,info["size"])
        if size!=info["size"] or h.hexdigest()!=expected: raise ValueError("安装包不完整或 SHA-256 校验失败")
        part.replace(dest)
        return dest,expected
    except BaseException:
        part.unlink(missing_ok=True)
        raise

def verify_file(path,expected):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(256*1024),b""): h.update(chunk)
    return h.hexdigest()==expected
