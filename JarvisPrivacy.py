"""Local protection for Jarvis on Windows. No cloud dependencies."""
import os,sys,ctypes,secrets,ssl,datetime,subprocess
from pathlib import Path
from ctypes import wintypes
ROOT=Path.home()/"AppData/Local/JarvisVoiceConsole/Privacy22"
KEY=ROOT/"gemini.dpapi"

class Blob(ctypes.Structure):
    _fields_=[("size",wintypes.DWORD),("data",ctypes.c_void_p)]

def protect(data,decode=False):
    buf=ctypes.create_string_buffer(data)
    src=Blob(len(data),ctypes.addressof(buf))
    dst=Blob()
    call=ctypes.windll.crypt32.CryptUnprotectData if decode else ctypes.windll.crypt32.CryptProtectData
    if not call(ctypes.byref(src),None,None,None,None,1,ctypes.byref(dst)):
        raise OSError("Windows account protection unavailable")
    try:
        return ctypes.string_at(dst.data,dst.size)
    finally:
        ctypes.memset(dst.data,0,dst.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dst.data))

def save(value):
    value=value.strip().strip("\"'").strip()
    if len(value)<16 or any(c.isspace() for c in value):
        raise ValueError("Invalid key format")
    ROOT.mkdir(parents=True,exist_ok=True)
    data=protect(value.encode())
    if protect(data,True)!=value.encode(): raise ValueError("Storage check failed")
    tmp=ROOT/("save-"+secrets.token_hex(6))
    tmp.write_bytes(data)
    os.replace(tmp,KEY)

def read():
    return protect(KEY.read_bytes(),True).decode() if KEY.exists() else ""

def generate():
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    from ipaddress import ip_address
    folder=ROOT/"tls"
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/"server.cer").exists(): return
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"127.0.0.1")])
    now=datetime.datetime.now(datetime.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5))
          .not_valid_after(now+datetime.timedelta(days=89))
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
          .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]),critical=False)
          .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
          .add_extension(x509.KeyUsage(True,False,True,False,False,False,False,False,False),critical=True)
          .sign(key,hashes.SHA256()))
    password=secrets.token_urlsafe(32).encode()
    (folder/"unlock.dpapi").write_bytes(protect(password))
    (folder/"server.key").write_bytes(key.private_bytes(serialization.Encoding.PEM,
         serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password)))
    (folder/"server.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder/"server.cer").write_bytes(cert.public_bytes(serialization.Encoding.DER))

def context(test=False):
    folder=ROOT/"tls"
    if not (folder/"server.cer").exists():
        if (folder/"enabled").exists(): raise RuntimeError("Missing Jarvis TLS certificate.")
        return None
    der=(folder/"server.cer").read_bytes()
    if not test and (folder/"enabled").exists():
        import hashlib
        if (folder/"enabled").read_text(encoding="utf-8-sig").strip().lower()!=hashlib.sha1(der).hexdigest():
            raise RuntimeError("Local certificate fingerprint changed.")
    if not test and not any(entry[0]==der for entry in ssl.enum_certificates("ROOT")):
        if (folder/"enabled").exists(): raise RuntimeError("Jarvis HTTPS trust missing. Run Enable-Jarvis-HTTPS.cmd.")
        return None
    if ssl.PEM_cert_to_DER_cert((folder/"server.pem").read_text())!=der: raise RuntimeError("Certificate mismatch")
    from cryptography import x509
    if x509.load_der_x509_certificate(der).not_valid_after_utc<=datetime.datetime.now(datetime.timezone.utc):
        raise RuntimeError("Local certificate expired. Remove the old trust and renew with Enable-Jarvis-HTTPS.cmd.")
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(folder/"server.pem",folder/"server.key",password=protect((folder/"unlock.dpapi").read_bytes(),True))
    return ctx

if __name__=="__main__":
    import getpass
    if sys.argv[1:]==["--certificate"]:
        generate()
        assert context(True)
        print("Local certificate prepared.")
    else:
        print("Gemini key storage for this Windows account.")
        choice=input("1 Save new key   2 Copy existing environment key   3 Remove protected copy   Enter Exit > ").strip()
        if choice in ("1","2"):
            value=getpass.getpass("Paste Gemini key (hidden): ") if choice=="1" else os.getenv("GEMINI_API_KEY","")
            save(value)
            print("Protected copy saved. Restart Jarvis. Existing Windows environment entries remain unchanged.")
        elif choice=="3" and input("Type REMOVE to delete only the protected copy: ")=="REMOVE":
            KEY.unlink(missing_ok=True)
            print("Protected copy removed. Jarvis can still use a Windows environment key.")

