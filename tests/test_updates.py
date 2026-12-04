import unittest, io, hashlib, tempfile
from pathlib import Path
from unittest.mock import patch
from updates import update_info,version_tuple,checksum_from_text,trusted,RELEASES,SETUP,CHECKSUM,download
class UpdateTest(unittest.TestCase):
    def make(self,tag="v1.10.0",size=123):
        return dict(tag_name=tag,assets=[dict(name=n,browser_download_url=f"{RELEASES}/download/{tag}/{n}",size=size) for n in (SETUP,CHECKSUM)])
    def test_numeric_order(self):
        self.assertGreater(version_tuple("v1.10.0"),version_tuple("1.9.0"))
        self.assertIsNone(update_info(self.make("v1.0.0"),"1.1.0"))
        self.assertIsNone(update_info(self.make("v1.1.0"),"1.1.0"))
        self.assertEqual(update_info(self.make(),"1.1.0")["tag"],"v1.10.0")
    def test_reject_wrong_asset(self):
        d=self.make();d["assets"][0]["browser_download_url"]="https://example.org/a.exe"
        with self.assertRaises(ValueError): update_info(d,"1.1.0")
    def test_missing_checksum(self):
        d=self.make();d["assets"].pop()
        with self.assertRaises(ValueError): update_info(d,"1.1.0")
    def test_hash(self):
        self.assertEqual(checksum_from_text(b"a"*64+b"  AdBridge-Setup-x64.exe\n"),"a"*64)
        with self.assertRaises(ValueError): checksum_from_text(b"bad")
    def test_trust(self):
        with self.assertRaises(ValueError): trusted("http://github.com/")
        with self.assertRaises(ValueError): trusted("https://github.com.example.com/")
    def test_download(self):
        payload=b"simulated installer"; digest=hashlib.sha256(payload).hexdigest()
        info=update_info(self.make("v999.0.0",len(payload)))
        with tempfile.TemporaryDirectory() as t,patch("updates.request",side_effect=[io.BytesIO(digest.encode()),io.BytesIO(payload)]):
            path,actual=download(info,t)
            self.assertEqual(path.read_bytes(),payload); self.assertEqual(actual,digest)
        with tempfile.TemporaryDirectory() as t,patch("updates.request",side_effect=[io.BytesIO(b"a"*64),io.BytesIO(payload)]):
            with self.assertRaises(ValueError): download(info,t)
            self.assertFalse(list(Path(t).rglob("*.exe")))
