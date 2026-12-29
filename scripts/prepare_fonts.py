"""Download unmodified, checksum-pinned official open-license fonts for Godot."""
from pathlib import Path
import hashlib
import io
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]/"engine"/"fonts"
PRETENDARD="https://github.com/orioncactus/pretendard/releases/download/v1.3.9/Pretendard-1.3.9.zip"
MARU="https://hangeul.pstatic.net/hangeul_static/webfont/MaruBuri/MaruBuri-Regular.woff2"
PINS={
    "Pretendard-Regular.otf":"3ffbacde6ab8411f1d2db54bb9b1f0b3ee2a738932033722cf0388c06aed1c93",
    "Pretendard-SemiBold.otf":"c89bc43027dc7cde5726e96223376f8eec09302b2fc1f8147fd5b57cfc376118",
    "MaruBuri-Regular.woff2":"4cf1341cf2f23fb3e263712dfde1d8f25eedcc328b696a2e5a2c8add55e5c17b",
}
def digest(data):
    return hashlib.sha256(data).hexdigest()
def fetch(url,sha):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PROJECT-OMNI-Build"}),timeout=90) as res:
        data=res.read()
    if digest(data)!=sha:raise RuntimeError("Font checksum mismatch: "+url)
    return data
def valid(name):
    p=ROOT/name
    return p.is_file() and digest(p.read_bytes())==PINS[name]
def main():
    ROOT.mkdir(exist_ok=True)
    if not all(valid(n) for n in PINS if n.startswith("Pretendard")):
        archive=fetch(PRETENDARD,"04be351a74d6bf7d60c480a3087e51d185485d35a52023142af1df19eb8c428a")
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            for name in PINS:
                if name.startswith("Pretendard"):
                    data=z.read("public/static/"+name)
                    if digest(data)!=PINS[name]:raise RuntimeError("Font entry checksum mismatch")
                    (ROOT/name).write_bytes(data)
    if not valid("MaruBuri-Regular.woff2"):
        (ROOT/"MaruBuri-Regular.woff2").write_bytes(fetch(MARU,PINS["MaruBuri-Regular.woff2"]))
    assert all(valid(n) for n in PINS)
    print("Pretendard 1.3.9 and MaruBuri verified")
if __name__=="__main__":main()
