import sys,zlib,lzma,bz2,io
r=io.BytesIO(sys.stdin.buffer.read()).read
def n():
 x=r(1)[0]
 return x if x<128 else x%128+128*n()
def add(X,p):
 for i in range(p,len(X)):X[i]=(X[i]+X[i-p])%256
 return X
t,f=divmod(r(1)[0]-16,6)
if t:N=n();p=n()
if t==1:q=n()
b=r()
if f==1:b=zlib.decompress(b,-15)
if f==3:b=bz2.decompress(b)
if f in (2,4,5):b=lzma.decompress(b,format=3,filters=[dict(id=33,dict_size=1<<23)])
if t==1:
 a=bytearray(b[-p:])
 b=b[:-p]+(add(a,q) if q else a)*(N+1)
if t>1:
 h=(t-2)%3
 if h:
  r=io.BytesIO(b).read
  m=n();a=bytearray(N);k=-1
  if h==2:aux=[r(m) for j in range((N.bit_length()+6)//7)]
  for i in range(m):
   k+=n() if h==1 else sum(u[i]<<(j*7) for j,u in enumerate(aux))
   a[k]=b[i-m]
 else:a=bytearray(b)
 b=add(a,p)
 if t>=5:add(b,1)
sys.stdout.buffer.write(b)
