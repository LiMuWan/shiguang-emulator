"""A4 landscape, 1:1 if the printer's fit-to-page option is off."""
from math import radians, cos, sin
from pathlib import Path
from xml.sax.saxutils import escape

def draw(rows):
    ink='#1d302f';grey='#667370';orange='#cb4e1b';light='#f0f2ef'
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">',
       '<title>拾光 K21 试握外形尺寸图</title>',
       '<style>text{font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif}</style>',
       '<rect width="297" height="210" fill="white"/>']
    def text(x,y,t,size=3,c=ink,a='start',bold=False,rotate=0):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{a}" font-weight="{600 if bold else 400}" transform="rotate({rotate} {x} {y})">{escape(t)}</text>')
    def rect(x,y,w,h,r=0,c='none',line=ink,sw=.2):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{line}" stroke-width="{sw}"/>')
    def circle(x,y,r,c='none',line=ink):
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{line}" stroke-width=".2"/>')
    def line(x,y,u,v,c=grey,w=.17):
        s.append(f'<path d="M{x} {y} L{u} {v}" stroke="{c}" stroke-width="{w}"/>')
    def dim(x1,x2,y,baseline,label):
        for x in (x1,x2):
            line(x,baseline,x,y+(1 if y>baseline else -1))
            line(x-.7,y+.7,x+.7,y-.7,ink,.22)
        line(x1,y,x2,y)
        text((x1+x2)/2,y-1,label,2.9,ink,'middle',True)
    def contour(x,y):
        rect(x,y,54,139,7.9,light,ink,.32)
        rect(x+1.15,y+1.15,51.7,136.7,6.8,'none','#a5aea9',.15)
    text(11,13,'拾光  K21   /   试握模型尺寸图',5.7,ink,bold=True)
    text(11,19,'整体固定键帽与浅凹特征，仅供外形和握持评审',3.1,grey)
    text(286,12,'A4     /     1 : 1     /     mm',3.7,ink,'end',True)
    text(286,18,'K21-GRIP    ·    01',3,orange,'end')
    line(11,23,286,23,ink,.35)
    f,b,t=32,151,38
    contour(f,t)
    dim(f,f+54,32,t+1,'54')
    for y in (t,t+139):
        line(16,y,f+1,y)
        line(16.3,y+.7,17.7,y-.7,ink,.22)
    line(17,t,17,t+139)
    text(15,t+69.5,'139',3,ink,'middle',True,-90)
    rect(f+5.4,t+6.7,43.2,57.6,.9,'#dce9e8',ink,.25)
    rect(f+20.5,t+3,13,1.1,.52,ink)
    text(f+27,t+32.8,'43.2 × 57.6',3.8,ink,'middle',True)
    text(f+27,t+38.3,'480 × 640   /   AA',2.8,grey,'middle')
    text(f+27,t+69,'SHIGUANG',2.1,grey,'middle',True)
    center=(f+27,t+86)
    for i,row in enumerate(rows):
        k,x,y=row['key'],f+row['x'],t+row['y']
        if i<4:
            rect(x-6.3,y-4.05,12.6,8.1,2.2,'white')
            text(x,y+1,row['legend'],2.4,ink,'middle')
        elif i<8:
            a={'UP':-90,'DOWN':90,'LEFT':180,'RIGHT':0}[k]
            def pt(r,d):
                return f'{center[0]+r*cos(radians(a+d)):.4f} {center[1]+r*sin(radians(a+d)):.4f}'
            s.append(f'<path d="M {pt(9.4,-42)} A 9.4 9.4 0 0 1 {pt(9.4,42)} L {pt(5,42)} A 5 5 0 0 0 {pt(5,-42)} Z" fill="white" stroke="{ink}" stroke-width=".2"/>')
            circle(x,y,.47,grey,grey)
        elif k=='OK':
            circle(x,y,4.35,'#fbdac8',orange)
            text(x,y+1,'OK',2.6,ink,'middle',True)
        else:
            rect(x-7.35,y-3.65,14.7,7.3,1.8,'white')
            text(x,y+1,row['legend'],3,ink,'middle',True)
            if k=='5':rect(x-1.45,y+1.875,2.9,.85,.4,grey,grey,.1)
    circle(f+27,t+135.65,.55,ink)
    dim(f+11,f+27,t+144,t+132,'16')
    dim(f+27,f+43,t+144,t+132,'16')
    rect(108,t,14.5,139,2.6,light,ink,.32)
    for offset,height,raised in [(76.6,4.7,1.1),(81.65,8.7,1.3),(90.7,4.7,1.1)]+[(y-3.65,7.3,1.05) for y in (101,110,119,128)]:
        rect(122.5,t+offset,raised,height,.35,'white')
    rect(123.55,t+111.875,.25,.85,.09,ink)
    dim(108,123.8,32,t+1,'15.8')
    dim(108,122.5,182,t+138,'14.5')
    contour(b,t)
    for r in (6.45,5.8,5.12,3.3):
        circle(b+12.35,t+13.25,r,'white' if r>4 else ink)
    rect(b+18.1,t+128.2,17.8,1.1,.52,ink)
    text(b+27,32,'背面',3.4,ink,'middle',True)
    text(b+27,t+68,'SHIGUANG',3.5,grey,'middle',True)
    text(b+27,t+74,'K21',2.6,grey,'middle')
    rect(b,183,54,14.5,4.5,light,ink,.32)
    rect(b+22.2,188.45,9.6,3.6,1.76,'white')
    text(140,191.3,'底部',2.9,ink,'middle',True)
    line(212,30,212,198,'#bac5c0')
    notes=[
        ('01    屏幕与机身',[
            '正视左上角为坐标原点。',
            '显示区左上角 (5.4, 6.7)。',
            '机身平面圆角 R7.9。',
            '厚 14.5，计入键帽后为 15.8。']),
        ('02    键帽与定位',[
            '方向键环外径 18.8，内径 10。',
            '确认键中心 (27, 86)，直径 8.7。',
            '左右功能键 12.6 × 8.1。',
            '数字键 14.7 × 7.3，横距 16，纵距 9。',
            '数字 5 下凸条高 0.25。']),
        ('03    背面与接口',[
            '背视镜头中心 (12.35, 13.25)。',
            '镜头装饰环直径 12.9，内凹。',
            '底部 Type-C 示意槽 9.6 × 3.6。',
            '槽中心距后背 7.25，深 4。']),
        ('04    使用边界',[
            '本图省略局部倒圆与拔模细节。',
            '图中文字和商标仅作位置参考。',
            '单体实心，按键不可活动。',
            '打印请关闭适应纸张，核对标尺。'])
    ]
    y=34
    for title,items in notes:
        text(218,y,title,3.45,orange,bold=True);y+=6.5
        for label in items:
            text(218,y,label,2.95);y+=5.75
        y+=10.5
    for n in range(5):
        rect(12+10*n,194,10,2,0,'white' if n%2 else ink)
    text(66,196,'50 mm  校验标尺',2.85,grey)
    text(286,197,'仅供试握，禁止用作开模依据',3,ink,'end',True)
    s.append('</svg>')
    Path(__file__).with_name('K21-dimensions.svg').write_text('\n'.join(s),encoding='utf-8')

