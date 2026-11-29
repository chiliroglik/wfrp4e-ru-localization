"""Read LevelDB table/log bytes without opening the database or creating files."""
from pathlib import Path
import struct,json

def varint(b,p):
 v=0;s=0
 while True:
  x=b[p];p+=1;v|=(x&127)<<s
  if x<128:return v,p
  s+=7
  if s>63:raise ValueError('invalid varint')
def snappy(b):
 size,p=varint(b,0);out=bytearray()
 while p<len(b):
  tag=b[p];p+=1;kind=tag&3
  if kind==0:
   n=tag>>2
   if n<60:n+=1
   else:
    width=n-59;n=int.from_bytes(b[p:p+width],'little')+1;p+=width
   out.extend(b[p:p+n]);p+=n
  else:
   if kind==1:n=4+((tag>>2)&7);offset=((tag&224)<<3)|b[p];p+=1
   elif kind==2:n=1+(tag>>2);offset=int.from_bytes(b[p:p+2],'little');p+=2
   else:n=1+(tag>>2);offset=int.from_bytes(b[p:p+4],'little');p+=4
   assert 0<offset<=len(out)
   for _ in range(n):out.append(out[-offset])
 assert len(out)==size
 return bytes(out)
def crc32c(b):
 crc=0xffffffff
 for x in b:
  crc^=x
  for _ in range(8):crc=(crc>>1)^(0x82f63b78 if crc&1 else 0)
 return crc^0xffffffff
def check_crc(b,expected):
 c=crc32c(b);assert (((c>>15)|(c<<17))+0xa282ead8)&0xffffffff==expected,'CRC32C mismatch'
def entries(b):
 n=struct.unpack_from('<I',b,len(b)-4)[0];end=len(b)-4*(n+1);p=0;last=b''
 while p<end:
  shared,p=varint(b,p);non,p=varint(b,p);size,p=varint(b,p)
  key=last[:shared]+b[p:p+non];p+=non;value=b[p:p+size];p+=size;last=key
  yield key,value
 assert p==end
def block(data,handle):
 offset,p=varint(handle,0);size,p=varint(handle,p);raw=data[offset:offset+size];kind=data[offset+size]
 check_crc(raw+bytes([kind]),struct.unpack_from('<I',data,offset+size+1)[0])
 if kind==1:return snappy(raw)
 assert kind==0;return raw
def table(path):
 data=path.read_bytes();assert data[-8:]==bytes.fromhex('57fb808b247547db')
 footer=data[-48:-8];_,p=varint(footer,0);_,p=varint(footer,p)
 for key,handle in entries(block(data,footer[p:])):
  for k,v in entries(block(data,handle)):
   internal=int.from_bytes(k[-8:],'little');yield k[:-8],internal>>8,internal&255,v
def log(path):
 data=path.read_bytes();pending=bytearray()
 for start in range(0,len(data),32768):
  chunk=data[start:start+32768];p=0
  while p+7<=len(chunk):
   crc,size,kind=struct.unpack_from('<IHB',chunk,p);p+=7
   if kind==0 and size==0:break
   assert p+size<=len(chunk),'partial log record'
   raw=chunk[p:p+size];p+=size;check_crc(bytes([kind])+raw,crc)
   if kind==1:yield raw
   elif kind==2:pending=bytearray(raw)
   elif kind==3:pending.extend(raw)
   elif kind==4:pending.extend(raw);yield bytes(pending);pending.clear()
   else:raise ValueError('record type')
 assert not pending,'partial log fragments'
def batch(b):
 seq,count=struct.unpack_from('<QI',b,0);p=12
 for i in range(count):
  kind=b[p];p+=1;n,p=varint(b,p);key=b[p:p+n];p+=n;value=b''
  if kind==1:n,p=varint(b,p);value=b[p:p+n];p+=n
  else:assert kind==0
  yield key,seq+i,kind,value
 assert p==len(b)
def read_pack(path):
 latest={}
 for f in sorted(Path(path).iterdir()):
  if f.suffix=='.ldb':rows=table(f)
  elif f.suffix=='.log' and f.stem.isdigit():rows=(r for x in log(f) for r in batch(x))
  else:continue
  for key,seq,kind,value in rows:
   if key not in latest or seq>latest[key][0]:latest[key]=(seq,kind,value)
 return {k.decode():json.loads(v) for k,(seq,kind,v) in latest.items() if kind==1}
