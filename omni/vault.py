"""Windows user-bound DPAPI credential files; no plaintext fallback."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import tempfile
from .core import data_dir

class Blob(ctypes.Structure):
    _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]

def _crypt(data,encrypt):
    if os.name!="nt":raise OSError("Windows DPAPI required")
    crypt=ctypes.WinDLL("crypt32",use_last_error=True)
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    blobptr=ctypes.POINTER(Blob)
    # DPAPI user scope (no LOCAL_MACHINE flag), never show UI.
    flag=1 # CRYPTPROTECT_UI_FORBIDDEN
    source=ctypes.create_string_buffer(data)
    input_blob=Blob(len(data),ctypes.cast(source,ctypes.POINTER(ctypes.c_ubyte)))
    output=Blob()
    crypt.CryptProtectData.argtypes=[blobptr,wintypes.LPCWSTR,blobptr,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,blobptr]
    crypt.CryptProtectData.restype=wintypes.BOOL
    crypt.CryptUnprotectData.argtypes=[blobptr,ctypes.c_void_p,blobptr,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,blobptr]
    crypt.CryptUnprotectData.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    if encrypt:
        ok=crypt.CryptProtectData(ctypes.byref(input_blob),"PROJECT-OMNI",None,None,None,flag,ctypes.byref(output))
    else:
        ok=crypt.CryptUnprotectData(ctypes.byref(input_blob),None,None,None,None,flag,ctypes.byref(output))
    if not ok:raise ctypes.WinError(ctypes.get_last_error())
    try:return ctypes.string_at(output.pbData,output.cbData)
    finally:
        if output.pbData:
            if not encrypt:ctypes.memset(output.pbData,0,output.cbData)
            kernel.LocalFree(ctypes.cast(output.pbData,ctypes.c_void_p))

def protect(data):return _crypt(data,True)
def unprotect(data):return _crypt(data,False)

def record_path(account,root=None):
    root=Path(root) if root is not None else data_dir()/"credentials"
    return root/(hashlib.sha256(account.encode("utf-8")).hexdigest()+".dpapi")

def read(account,root=None):
    path=record_path(account,root)
    try:encrypted=path.read_bytes()
    except FileNotFoundError:return None
    value=json.loads(unprotect(encrypted).decode("utf-8"))
    if not isinstance(value,dict):raise ValueError("Invalid credential record")
    return value

def write(account,value,root=None):
    path=record_path(account,root)
    encrypted=protect(json.dumps(value,ensure_ascii=False).encode("utf-8"))
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".omni-",suffix=".tmp",delete=False) as f:
            tmp=Path(f.name);f.write(encrypted);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path);tmp=None
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
