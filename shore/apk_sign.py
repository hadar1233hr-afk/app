"""APK Signature Scheme v2, with ZIP alignment for stored files."""
import hashlib, struct, zipfile, io
from cryptography.hazmat.primitives.serialization import pkcs12,Encoding,PublicFormat
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
U=lambda n:struct.pack('<I',n)
Q=lambda n:struct.pack('<Q',n)
LP=lambda b:U(len(b))+b
MAGIC=b'APK Sig Block 42'
def align_zip(path):
 old=path.read_bytes(); out=io.BytesIO()
 with zipfile.ZipFile(io.BytesIO(old)) as z,zipfile.ZipFile(out,'w') as w:
  for f in z.infolist():
   data=z.read(f.filename)
   if f.compress_type==zipfile.ZIP_STORED:
    n=(-(out.tell()+30+len(f.filename.encode('utf-8'))+len(f.extra)+4))%4
    f.extra+=struct.pack('<HH',0xd935,n)+bytes(n)
   w.writestr(f,data)
 path.write_bytes(out.getvalue())
def digest(sections):
 chunks=[]
 for section in sections:
  for off in range(0,len(section),1024*1024):
   b=section[off:off+1024*1024];chunks.append(hashlib.sha256(b'\xa5'+U(len(b))+b).digest())
 return hashlib.sha256(b'\x5a'+U(len(chunks))+b''.join(chunks)).digest()
def sign(path,key_path,password):
 align_zip(path);raw=path.read_bytes();e=raw.rfind(b'PK\x05\x06');cd=struct.unpack_from('<I',raw,e+16)[0];assert e>=cd and raw[cd:cd+4]==b'PK\x01\x02'
 private,cert,_=pkcs12.load_key_and_certificates(key_path.read_bytes(),password.encode());alg=0x0103
 dg=digest([raw[:cd],raw[cd:e],raw[e:]])
 signed=LP(LP(U(alg)+LP(dg)))+LP(LP(cert.public_bytes(Encoding.DER)))+LP(b'')
 sig=private.sign(signed,padding.PKCS1v15(),hashes.SHA256());pub=private.public_key().public_bytes(Encoding.DER,PublicFormat.SubjectPublicKeyInfo)
 signer=LP(signed)+LP(LP(U(alg)+LP(sig)))+LP(pub)
 value=LP(LP(signer));pair=Q(4+len(value))+U(0x7109871a)+value;size=len(pair)+24;block=Q(size)+pair+Q(size)+MAGIC
 eocd=bytearray(raw[e:]);struct.pack_into('<I',eocd,16,cd+len(block));path.write_bytes(raw[:cd]+block+raw[cd:e]+eocd)
 # Re-read and verify cryptographic signature and section digest.
 final=path.read_bytes();end=final.rfind(b'PK\x05\x06');newcd=struct.unpack_from('<I',final,end+16)[0];assert final[newcd-16:newcd]==MAGIC
 size2=struct.unpack_from('<Q',final,newcd-24)[0];start=newcd-size2-8;assert start==cd and struct.unpack_from('<Q',final,start)[0]==size2
 e2=bytearray(final[end:]);struct.pack_into('<I',e2,16,start);assert digest([final[:start],final[newcd:end],e2])==dg
 cert.public_key().verify(sig,signed,padding.PKCS1v15(),hashes.SHA256());assert zipfile.ZipFile(path).testzip() is None
 print('APK v2 signature and ZIP integrity verified')

