"""Build the composite TrueType font from the pen outlines. Python 3.10+."""
import struct,re,math,json
from itertools import accumulate
from pathlib import Path
from design import syllable,SAMPLE,L,V,T,EXTRA,FAMILY_KO,FAMILY_EN

src=Path(__file__).resolve().parent
def pack(fmt,*args):return struct.pack('>'+fmt,*args)
def us(*args):return pack(str(len(args))+'H',*args)
def ss(*args):return pack(str(len(args))+'h',*args)
def ul(*args):return pack(str(len(args))+'I',*args)
def pad(b):return b+bytes(-len(b)%4)
def checksum(b):return sum(a[0] for a in struct.iter_unpack('>I',pad(b)))&0xffffffff
def poly(line):
    res=[]
    for sub in line.split('M')[1:]:
        nums=re.findall(r'-?(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?',sub)
        assert len(nums)%2==0
        points=[]
        for x,y in zip(nums[::2],nums[1::2]):
            p=round(float(x)*5),1500-round(float(y)*5)
            if not points or p!=points[-1]:points.append(p)
        if points and points[0]==points[-1]:points.pop()
        if len(points)>=3 and abs(sum(x*v-y*u for (x,y),(u,v) in zip(points,points[1:]+points[:1])))>4:
            res.append(points)
    assert res
    return res

def bbox(coords):
    x,y=zip(*coords)
    return (min(x),min(y),max(x),max(y))
glyphs=[]
metrics=[]
boxes=[]
sizes=[]
def add(content,adv,box,npts,npaths):
    gid=len(glyphs)
    glyphs.append(pad(content))
    metrics.append((adv,box[0]))
    boxes.append(box)
    sizes.append((npts,npaths))
    return gid
def simple(contours,adv):
    points=[p for contour in contours for p in contour]
    box=bbox(points)
    data=ss(len(contours),*box)+us(*(n-1 for n in accumulate(map(len,contours))),0)
    x=y=0
    flags=bytearray()
    xs=bytearray()
    ys=bytearray()
    for a,b in points:
        flag=1
        for delta,buf,short,same in ((a-x,xs,2,16),(b-y,ys,4,32)):
            if not delta:flag|=same
            elif abs(delta)<256:
                flag|=short
                if delta>0:flag|=same
                buf.append(abs(delta))
            else:buf.extend(ss(delta))
        flags.append(flag)
        x,y=a,b
    return add(data+flags+xs+ys,adv,box,len(points),len(contours))

simple([[(125,-150),(125,1450),(1150,1450),(1150,-150)],[(195,-80),(1080,-80),(1080,1380),(195,1380)]],1275)
add(b'',690,(0,0,0,0),0,0)
paths=json.loads((src/'paths.json').read_text())
lines=(src/'outlines.txt').read_text(encoding='utf-8-sig').splitlines()
assert len(paths)==len(lines)
ids={d:simple(poly(line),2000) for d,line in zip(paths,lines)}
first_comp=len(glyphs)
components=0
def compose(c):
    global components
    w,parts=syllable(c)
    components=max(components,len(parts))
    bounds=[]
    npts=npaths=0
    data=b''
    for i,(d,x,y,s) in enumerate(parts):
        assert s==16
        gid=ids[d]
        dx,dy=5*x,160-5*y
        x0,y0,x1,y1=boxes[gid]
        bounds.extend([(x0+dx,y0+dy),(x1+dx,y1+dy)])
        npts+=sizes[gid][0]
        npaths+=sizes[gid][1]
        flags=3+(32 if i+1<len(parts) else 0)
        data+=us(flags,gid)+ss(dx,dy)
    box=bbox(bounds)
    return add(ss(-1,*box)+data,w*5,box,npts,npaths)
mapping={32:1,160:1}
for ch in range(0x3131,0x3164):mapping[ch]=compose(chr(ch))
for start,seq in [(0x1100,L),(0x1161,V),(0x11a8,T[1:])]:
    for i,c in enumerate(seq):mapping[start+i]=mapping[ord(c)]
for ch in range(0xac00,0xd7a4):mapping[ch]=compose(chr(ch))
for c in EXTRA:mapping[ord(c)]=compose(c)
print('Font shapes',len(glyphs),'sample',[(c,mapping[ord(c)]) for c in SAMPLE])
n=len(glyphs)
allbox=bbox([pt for x,y,u,v in boxes for pt in ((x,y),(u,v))])
visbox=bbox([pt for x,y,u,v in boxes[first_comp:] for pt in ((x,y),(u,v))])
print('Visible bounds',visbox,'overhang',sum(1 for (w,l),(_,_,x,_) in zip(metrics[first_comp:],boxes[first_comp:]) if l<0 or x>w))
tables={'glyf':b''.join(glyphs),'loca':ul(0,*accumulate(map(len,glyphs))),'hmtx':b''.join(pack('Hh',*m) for m in metrics)}
asc,desc,gap=1710,-410,120
version='1.008'
tables['head']=ul(65536,round(float(version)*65536),0,0x5F0F3CF5)+us(3,2000)+pack('QQ',3869683200,3869683200)+ss(*allbox,0,8,2,1,0)
rsb=[w-b[2] for (w,l),b in zip(metrics,boxes)]
tables['hhea']=ul(65536)+ss(asc,desc,gap,max(w for w,l in metrics),allbox[0],min(rsb),allbox[2],1,0,0,0,0,0,0,0,n)
tables['maxp']=ul(65536)+us(n,*map(max,zip(*sizes[:first_comp])),*map(max,zip(*sizes[first_comp:])),1,0,0,0,0,0,0,components,1)
tables['post']=ul(0x30000,0)+ss(-180,80)+ul(0,0,0,0,0)
tables['gasp']=us(1,1,65535,10)
tables['OS/2']=(us(4,1580,400,5,0)+ss(1300,1200,0,150,1300,1200,0,700,80,565,0)+bytes([3,0,5,0,0,0,0,0,0,0])
 +ul((1<<31)|(1<<28)|3,(1<<(52-32))|(1<<(56-32)),0,0)+b'HCAP'+us(0xc0,32,0xd7a3)+ss(asc,desc,gap)+us(asc,-desc)+ul(1<<19,0)+ss(900,1460)+us(0,32,1))
postscript='HumanCodingapple-Regular'
strings=b''
records=b''
for lang,family in ((0x0409,FAMILY_EN),(0x0412,FAMILY_KO)):
    names={1:family,2:'Regular',3:f'{version};HCAP;{postscript}',4:family,
           5:f'Version {version}',6:postscript}
    for k,v in names.items():
        blob=v.encode('utf-16be')
        records+=us(3,1,lang,k,len(blob),len(strings))
        strings+=blob
tables['name']=us(0,len(records)//12,6+len(records))+records+strings
segments=[]
for cp,gid in sorted(mapping.items()):
    delta=(gid-cp)&65535
    if segments and cp==segments[-1][1]+1 and delta==segments[-1][2]:segments[-1][1]=cp
    else:segments.append([cp,cp,delta])
segments.append([65535,65535,1])
def search(n,s):
    k=n.bit_length()-1
    return us(s*(1<<k),k,s*(n-(1<<k)))
a,b,d=zip(*segments)
m=len(a)
fmt4=us(4,16+8*m,0,2*m)+search(m,2)+us(*b,0,*a,*d)+bytes(m*2)
tables['cmap']=us(0,2,0,3)+ul(20)+us(3,1)+ul(20)+fmt4
assert [len(tables[k]) for k in ('head','hhea','maxp','OS/2')]==[54,36,32,96]
offset=12+len(tables)*16
directory=ul(65536)+us(len(tables))+search(len(tables),16)
body=[]
for tag,data in sorted(tables.items()):
    if tag=='head':adj=offset+8
    directory+=tag.encode()+ul(checksum(data),offset,len(data))
    body.append(pad(data))
    offset+=len(body[-1])
font=directory+b''.join(body)
font=font[:adj]+ul((0xb1b0afba-checksum(font))&0xffffffff)+font[adj+4:]
assert checksum(font)==0xb1b0afba
(src.parent/(postscript+'.ttf')).write_bytes(font)
