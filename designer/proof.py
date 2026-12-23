from design import *
from pathlib import Path
import json,sys
base=Path(__file__).resolve().parent
out=base.parent
def svg(name,w,h,body,bg='white',scale=1):
    rect=f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ''
    (out/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(w*scale)}" height="{round(h*scale)}" viewBox="0 0 {w} {h}">{rect}\n{body}\n</svg>',encoding='utf8')
def letter(c,x,y,z=1,ink='#000'):
    w,parts=syllable(c)
    paths=''.join(f'<path d="{d}" transform="translate({dx} {dy})" stroke-width="{s}"/>' for d,dx,dy,s in parts)
    return f'<g transform="translate({x} {y}) scale({z})" stroke="{ink}" fill="none" stroke-linecap="round" stroke-linejoin="round">{paths}</g>\n'
def line(txt,top=0):
    x=0;body=''
    for c in txt:
        if c==' ': x+=138;continue
        body+=letter(c,x,top)
        x+=syllable(c)[0]
    return body,x
body,w=line(SAMPLE)
svg('Hello',w+140,550,f'<g transform="translate(70 75)">{body}</g>',None)
a,wa=line('안녕하세요')
b,wb=line('여고생입니다')
mw=max(wa,wb)
svg('Hello-2',mw+280,1110,f'<g transform="translate({140+(mw-wa)/2} 100)">{a}</g><g transform="translate({140+(mw-wb)/2} 585)">{b}</g>')
def numbers():
    rows=[line(text) for text in (
        '0123456789',
        """.,!? :; ·… -~/ () ' " ‘ ’ “ ”""",
        '“12월 26일, 눈이 올까?”',
        '오후 8:09에 만나자!',
    )]
    width=max(w for _,w in rows)+240
    body=''
    for i,(paths,w) in enumerate(rows):
        top=100+i*500+(80 if i>=2 else 0)
        body+=f'<g transform="translate({(width-w)/2} {top})">{paths}</g>'
    svg('Numbers',width,2180,body,scale=.6)
numbers()
def alphabet():
    body=''
    width=13*340+280
    for i,row in enumerate(('ABCDEFGHIJKLM','abcdefghijklm','NOPQRSTUVWXYZ','nopqrstuvwxyz')):
        top=100+i*436+(110 if i>=2 else 0)
        for j,c in enumerate(row):
            body+=letter(c,140+340*j+(340-EXTRA[c][0])/2,top)
    body+=f'<path d="M150 2010 H{width-150}" stroke="#d7d7d7" stroke-width="4"/>'
    for i,text in enumerate((FAMILY_EN, FAMILY_KO)):
        paths,w=line(text)
        body+=f'<g transform="translate({(width-w)/2} {2120+500*i})">{paths}</g>'
    svg('Alphabet',width,3140,body,scale=.4)
alphabet()
def chart():
    rows=['ㄱㄴㄷㄹㅁㅂㅅ','ㅇㅈㅊㅋㅌㅍㅎ','ㄲㄸㅃㅆㅉ',V[:7],V[7:14],V[14:],'ㄳㄵㄶㄺㄻㄼ','ㄽㄾㄿㅀㅄ']
    body=''
    for iy,row in enumerate(rows):
        top=70+iy*178+int(iy>=3)*48+int(iy>=6)*48
        if iy in (3,6):
            body+=f'<path d="M80 {top-24}h1400" stroke="#d7d7d7" stroke-width="2"/>'
        for i,c in enumerate(row):
            xx=80+(7-len(row))*100+200*i
            body+=letter(c,xx+19.9,top,.45)
    svg('Jamo',1560,1660,body,scale=1.5)
chart()
(out/'Jamo').mkdir(exist_ok=True)
for code in range(0x3131,0x3164):
    c=chr(code)
    svg(f'Jamo/U+{code:04X}_{c}',400,400,letter(c,22,0),None,2.56)
if 'prepare' in sys.argv:
    keys={}
    jamo=''.join(map(chr,range(0x3131,0x3164)))
    hangul=''.join(map(chr,range(0xac00,0xd7a4)))
    for c in jamo+hangul+''.join(EXTRA):
        for d,x,y,s in syllable(c)[1]:
            keys.setdefault(d,len(keys))
    (base/'paths.json').write_text(json.dumps(list(keys)),encoding='utf8')
    print(len(keys),'unique shapes')
