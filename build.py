"""Build a minimal native Android WebView APK without an external SDK.
The DEX launcher, Android binary XML and icon resources are emitted directly.
The application UI and business logic are ordinary editable HTML/JS assets.
"""
import struct as s, hashlib, zlib, zipfile, pathlib, subprocess, sys, os, tempfile
from PIL import Image, ImageDraw
P=pathlib.Path(__file__).resolve().parent
U=lambda *x:s.pack('<'+'I'*len(x),*x)
H=lambda *x:s.pack('<'+'H'*len(x),*x)
NO=0xffffffff

def pad(b): return b+b'\0'*(-len(b)%4)
def leb(n):
 out=bytearray()
 while n>=128:out.append((n&127)|128);n>>=7
 out.append(n);return bytes(out)
def chunk(t,head,body):return H(t,8+len(head))+U(8+len(head)+len(body))+head+body

def pool(strings):
 # UTF-16 string pool; lengths are measured in UTF-16 code units.
 data=b'';offs=[]
 for x in strings:
  offs.append(len(data));q=x.encode('utf-16le');data+=H(len(q)//2)+q+b'\0\0'
 return chunk(1,U(len(strings),0,0,28+4*len(strings),0),U(*offs)+pad(data))

def manifest():
 attrs={'label':0x01010001,'icon':0x01010002,'name':0x01010003,'exported':0x01010010,'minSdkVersion':0x0101020c,'versionCode':0x0101021b,'versionName':0x0101021c,'targetSdkVersion':0x01010270,'allowBackup':0x01010280,'supportsRtl':0x010103af,'theme':0x01010000}
 names=sorted(attrs,key=attrs.get); strings=names+['android','http://schemas.android.com/apk/res/android','manifest','package','il.co.mesimot.personal','1.0','uses-sdk','application','משימות שלי','activity','il.co.mesimot.personal.MainActivity','intent-filter','action','android.intent.action.MAIN','category','android.intent.category.LAUNCHER']
 idx={v:i for i,v in enumerate(strings)}; ns=idx[strings[len(names)+1]]
 def node(t,body):return chunk(t,U(1,NO),body)
 def start(name,aa):
  def attr(key,typ,val,android=True):
   raw=idx[val] if typ==3 else NO; dat=raw if typ==3 else val
   return U(ns if android else NO,idx[key],raw)+H(8)+bytes([0,typ])+U(dat)
  aa=sorted(aa,key=lambda a:attrs.get(a[0],0));return node(0x102,U(NO,idx[name])+H(20,20,len(aa),0,0,0)+b''.join(attr(*a) for a in aa))
 def end(name):return node(0x103,U(NO,idx[name]))
 body=pool(strings)+chunk(0x180,b'',U(*(attrs[n] for n in names)))
 body+=node(0x100,U(idx['android'],ns))
 body+=start('manifest',[('package',3,'il.co.mesimot.personal',False),('versionCode',16,1),('versionName',3,'1.0')])
 body+=start('uses-sdk',[('minSdkVersion',16,23),('targetSdkVersion',16,28)])+end('uses-sdk')
 body+=start('application',[('label',3,'משימות שלי'),('icon',1,0x7f010000),('allowBackup',18,0),('supportsRtl',18,1),('theme',1,0x01030006)])
 body+=start('activity',[('name',3,'il.co.mesimot.personal.MainActivity'),('exported',18,1)])+start('intent-filter',[])
 body+=start('action',[('name',3,'android.intent.action.MAIN')])+end('action')+start('category',[('name',3,'android.intent.category.LAUNCHER')])+end('category')
 body+=end('intent-filter')+end('activity')+end('application')+end('manifest')+node(0x101,U(idx['android'],ns))
 return chunk(3,b'',body)

def resources():
 globalpool=pool(['res/drawable/ic_launcher.png']);types=pool(['drawable']);keys=pool(['ic_launcher'])
 spec=chunk(0x202,bytes([1,0])+H(0)+U(1),U(0x40000000))
 # Default configuration, a single file-valued public drawable resource.
 config=U(64)+bytes(60); typehead=bytes([1,0])+H(0)+U(1,88)+config
 entry=H(8,2)+U(0)+H(8)+bytes([0,3])+U(0)
 typ=chunk(0x201,typehead,U(0)+entry)
 name='il.co.mesimot.personal'.encode('utf-16le').ljust(256,b'\0')
 pkghead=U(0x7f)+name+U(288,1,288+len(types),1,0)
 pkg=chunk(0x200,pkghead,types+keys+spec+typ)
 return chunk(2,U(1),globalpool+pkg)

def icon(path):
 im=Image.new('RGBA',(192,192),(0,0,0,0));d=ImageDraw.Draw(im);d.rounded_rectangle((4,4,188,188),radius=45,fill='#087f78');d.rounded_rectangle((50,36,142,156),radius=19,fill='#ffffff');d.rounded_rectangle((60,46,132,146),radius=12,fill='#dff8f2');d.line((72,96,89,114,121,77),fill='#087f78',width=12,joint='curve');d.ellipse((66,90,78,102),fill='#087f78');d.ellipse((115,71,127,83),fill='#087f78');im.save(path)

def dex():
 A='Landroid/app/Activity;'; M='Lil/co/mesimot/personal/MainActivity;'; B='Landroid/os/Bundle;'; W='Landroid/webkit/WebView;'; S='Landroid/webkit/WebSettings;'; C='Landroid/content/Context;'; V='Landroid/view/View;'; J='Ljava/lang/String;'; url='file:///android_asset/index.html'
 # (owner, name, return type, parameter tuple)
 methods=[(A,'<init>','V',()),(A,'onCreate','V',(B,)),(A,'setContentView','V',(V,)),(M,'<init>','V',()),(M,'onCreate','V',(B,)),(W,'<init>','V',(C,)),(W,'getSettings',S,()),(W,'loadUrl','V',(J,)),(S,'setJavaScriptEnabled','V',('Z',)),(S,'setDomStorageEnabled','V',('Z',)),(S,'setAllowFileAccess','V',('Z',))]
 types=sorted({A,M,B,W,S,C,V,J,'V','Z'});protos=set((r,p) for _,_,r,p in methods)
 short=lambda r,p: ''.join('L' if x.startswith('L') else x for x in (r,*p))
 strings=sorted(set(types+[n for _,n,_,_ in methods]+[short(r,p) for r,p in protos]+[url]));si={x:i for i,x in enumerate(strings)};ti={x:i for i,x in enumerate(types)}
 protos=sorted(protos,key=lambda q:(ti[q[0]],tuple(ti[x] for x in q[1])));pi={x:i for i,x in enumerate(protos)}
 methods.sort(key=lambda q:(ti[q[0]],si[q[1]],pi[(q[2],q[3])])) ; mi={x:i for i,x in enumerate(methods)}
 # fixed-size tables before data section
 off=112; so=off;off+=4*len(strings);to=off;off+=4*len(types);po=off;off+=12*len(protos);mo=off;off+=8*len(methods);co=off;off+=32; dataoff=off;data=bytearray(); maps=[]
 def add(blob,aligned=False):
  if aligned:data.extend(b'\0'*(-(dataoff+len(data))%4))
  pos=dataoff+len(data);data.extend(blob);return pos
 str_offsets=[add(leb(len(x))+x.encode()+b'\0') for x in strings];maps.append((0x2002,len(strings),str_offsets[0]))
 paramoffs={};
 for r,p in protos:
  if p and p not in paramoffs:paramoffs[p]=add(U(len(p))+H(*(ti[x] for x in p)),True)
 if paramoffs:maps.append((0x1001,len(paramoffs),min(paramoffs.values())))
 def inv(op,m,*regs):
  rr=list(regs)+[0]*(5-len(regs));return [op|(len(regs)<<12)|(rr[4]<<8),mi[m],rr[0]|rr[1]<<4|rr[2]<<8|rr[3]<<12]
 def code(regs,ins,outs,words):return H(regs,ins,outs,0)+U(0,len(words))+H(*words)
 ctor=inv(0x70,(A,'<init>','V',()),0)+[0x0e]
 words=inv(0x6f,(A,'onCreate','V',(B,)),3,4)+[0x22,ti[W]]+inv(0x70,(W,'<init>','V',(C,)),0,3)+inv(0x6e,(W,'getSettings',S,()),0)+[0x010c,0x1212]
 for n in ['setJavaScriptEnabled','setDomStorageEnabled','setAllowFileAccess']:words+=inv(0x6e,(S,n,'V',('Z',)),1,2)
 words+=[0x011a,si[url]]+inv(0x6e,(W,'loadUrl','V',(J,)),0,1)+inv(0x6e,(A,'setContentView','V',(V,)),3,0)+[0x0e]
 c1=add(code(1,1,1,ctor),True);c2=add(code(5,2,2,words),True);maps.append((0x2001,2,c1))
 cd=add(leb(0)+leb(0)+leb(1)+leb(1)+leb(mi[(M,'<init>','V',())])+leb(0x10001)+leb(c1)+leb(mi[(M,'onCreate','V',(B,))])+leb(4)+leb(c2));maps.append((0x2000,1,cd))
 mapoff=dataoff+len(data)+(-(dataoff+len(data))%4)
 maps += [(0,1,0),(1,len(strings),so),(2,len(types),to),(3,len(protos),po),(5,len(methods),mo),(6,1,co),(0x1000,1,mapoff)];maps.sort(key=lambda x:x[2]); assert add(U(len(maps))+b''.join(H(t,0)+U(n,o) for t,n,o in maps),True)==mapoff
 tables=U(*str_offsets)+U(*(si[x] for x in types))+b''.join(U(si[short(r,p)],ti[r],paramoffs.get(p,0)) for r,p in protos)+b''.join(H(ti[c],pi[(r,p)])+U(si[n]) for c,n,r,p in methods)+U(ti[M],1,ti[A],0,NO,0,cd,0)
 assert len(tables)==dataoff-112
 hdr=b'dex\n035\0'+bytes(24)+U(dataoff+len(data),112,0x12345678,0,0,mapoff,len(strings),so,len(types),to,len(protos),po,0,0,len(methods),mo,1,co,len(data),dataoff)
 out=bytearray(hdr+tables+data);out[12:32]=hashlib.sha1(out[32:]).digest();out[8:12]=U(zlib.adler32(out[12:])&0xffffffff);return out

def main():
 out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else P/'Mesimot-1.0.apk').resolve()
 with tempfile.TemporaryDirectory() as tmp:
  tmp=pathlib.Path(tmp);ico=tmp/'icon.png';icon(ico);unsigned=tmp/'unsigned.apk'
  with zipfile.ZipFile(unsigned,'w',zipfile.ZIP_DEFLATED) as z:
   z.writestr('AndroidManifest.xml',manifest());z.writestr('classes.dex',dex());z.writestr('resources.arsc',resources(),compress_type=zipfile.ZIP_STORED);z.write(ico,'res/drawable/ic_launcher.png')
   for f in sorted((P/'assets').iterdir()):z.write(f,'assets/'+f.name)
  # Reuse the local signing key to allow subsequent in-place updates.
  key=P/'mesimot-signing.p12';password=os.environ.get('MESIMOT_KEY_PASSWORD','local-development-key')
  if not key.exists():subprocess.run(['keytool','-genkeypair','-storetype','PKCS12','-keystore',str(key),'-storepass',password,'-alias','mesimot','-keyalg','RSA','-keysize','2048','-validity','10000','-dname','CN=Mesimot Personal'],check=True)
  subprocess.run(['jarsigner','-keystore',str(key),'-storepass',password,'-sigalg','SHA256withRSA','-digestalg','SHA-256','-signedjar',str(out),str(unsigned),'mesimot'],check=True)
  from apk_sign import sign
  sign(out,key,password)
  subprocess.run(['jarsigner','-verify',str(out)],check=True)
 print(out)
if __name__=='__main__':main()
