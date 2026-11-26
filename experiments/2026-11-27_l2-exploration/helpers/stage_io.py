"""Fully reversible packed JSON/XZ; preserve every observation and RNG/hash row."""
import hashlib,json,lzma
from pathlib import Path
from codec import encoded

class Stream:
 def __init__(self,path,cap):
  self.path=Path(path);self.file=self.path.open('xb');self.cap=cap
  self.compressor=lzma.LZMACompressor(format=lzma.FORMAT_XZ,preset=6)
  self.hash=hashlib.sha256();self.count=0;self.bytes=0;self.compressed=0;self.failed=False
 def emit(self,data):
  if self.compressed+len(data)>self.cap:
   self.failed=True;raise RuntimeError('compressed case evidence cap exceeded; partial retained')
  self.file.write(data);self.file.flush();self.compressed+=len(data)
 def write(self,row):
  raw=encoded(row)+b'\n';self.hash.update(raw);self.count+=1;self.bytes+=len(raw)
  self.emit(self.compressor.compress(raw))
 def close(self):
  try:
   if not self.failed:self.emit(self.compressor.flush())
  finally:self.file.close()
  return dict(rows=self.count,uncompressed_bytes=self.bytes,uncompressed_sha256=self.hash.hexdigest(),compressed_bytes=self.compressed,encoding='full-packed-JSON-lzma-v1')

def rows(path):
 with lzma.open(path,'rt',encoding='utf-8') as stream:
  for line in stream:
   row=json.loads(line)
   assert 'input_zdict' not in row and 'input_codec' not in row
   yield row
