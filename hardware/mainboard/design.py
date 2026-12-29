"""K21 A0 interface schematic and floorplan. Functional ports ≠ physical pad numbers."""
import csv,uuid,json
from pathlib import Path
root=Path(__file__).resolve().parent
def put(file,data): (root/file).write_text(data+'\n',encoding="utf8")
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'K21-a/'+key))
def q(x): return f'{x:.4f}'.rstrip('0').rstrip('.')
def props(n,v,x,y):
    return f'(property "{n}" "{v}" (at {q(x)} {q(y)} 0) (effects (font (size 1.35 1.35))))'
def label(n,x,y,key):
    return f'(label "{n}" (at {q(x)} {q(y)} 0) (effects (font (size 1.1 1.1)) (justify left bottom)) (uuid "{uid(key)}"))'
def line(x,y,x1,y1,k):
    return f'(wire (pts (xy {q(x)} {q(y)}) (xy {q(x1)} {q(y1)})) (stroke (width 0) (type default)) (uuid "{uid(k)}"))'
def note(t,x,y,s=1.8):
    return f'(text "{t}" (exclude_from_sim no) (at {q(x)} {q(y)} 0) (effects (font (size {s} {s})) (justify left)) (uuid "{uid(t+str(y))}"))'
def pins(s):
    return [(a,b,c[0] if c else b) for l in s.split() for a,b,*c in [l.split(':')]]
keys=list(csv.DictReader((root.parent/'keypad/keymap.csv').read_text(encoding='utf-8-sig').splitlines()))
M=pins("""36:VBAT:V38 37:VBAT:V38 38:VBAT:V38 39:PWRKEY:PMIC_KEY 9:LDO9A_1V8:REF18
10:LDO12A_1V8:IO18 11:ELDO1_2V8:LCM28 13:LDO2C_1V1:CAM11 14:LDO3C_2V8:CAM28
41:USB_VBUS:USB_5V 42:USB_VBUS:USB_5V 32:USB_DP 33:USB_DM
246:GPIO0_I2C00_SDA:KEY_SDA 245:GPIO1_I2C00_SCL:KEY_SCL 199:GPIO2:KEY_INT_N
61:GPIO22_I2C10_SDA:PM_SDA 60:GPIO23_I2C10_SCL:PM_SCL 59:GPIO24:CHG_INT_N 58:GPIO25:PD_ALERT_N
115:DSI_CLK_P 116:DSI_CLK_N 117:DSI_LN0_P 118:DSI_LN0_N 119:DSI_LN1_P 120:DSI_LN1_N
126:LCD_TE 127:LCD_RST 152:PWM:BL_PWM 138:TP_RST 139:TP_INT 140:TP_I2C_SCL:TP_SCL 206:TP_I2C_SDA:TP_SDA
88:CSI1_CLK_P 89:CSI1_CLK_N 90:CSI1_LN0_P 91:CSI1_LN0_N 92:CSI1_LN1_P 93:CSI1_LN1_N
99:MCAM_MCLK 74:MCAM_RST 73:MCAM_PWDN 75:CAM_I2C_SCL:CAM_SCL 76:CAM_I2C_SDA:CAM_SDA
141:USIM1_VDD:SIM_VCC 142:USIM1_DATA:SIM_D 143:USIM1_CLK:SIM_C 144:USIM1_RST:SIM_R
44:MIC1_P 45:MIC1_M 52:EAR_M 53:EAR_P 54:SPK_M 55:SPK_P 19:ANT_MAIN 149:ANT_DRX 129:ANT_WIFI_BT GND_ALL:GND""")
K=[(i+1,k['TCA6424A_port'],k['net']) for i,k in enumerate(keys)]+pins("""
22:P25:AUX25 23:P26:AUX26 24:P27:AUX27 25:GND 26:ADDR:GND 27:VCCP:K18 28:RESET_N:KRESET_N
29:SCL:KEY_SCL 30:SDA:KEY_SDA 31:VCCI:K18 32:INT_N:KEY_INT_N EP:GND""")
J=[(i,'FPC_'+str(i),next((k['net'] for k in keys if i==int(k['J1_pin'])),'GND')) for i in range(1,25)]
C=pins("""A1:GND A12:GND B1:GND B12:GND A4:VBUS:VBUS_RAW A9:VBUS:VBUS_RAW B4:VBUS:VBUS_RAW B9:VBUS:VBUS_RAW
A5:CC1 B5:CC2 A6:DP:USB_DP B6:DP:USB_DP A7:DM:USB_DM B7:DM:USB_DM SH:SHIELD""")
blocks=[]
def block(ref,name,x,y,io):
    if isinstance(io,str): io=[(k,k,k) for k in io.split()]
    assert len(set(str(a) for a,b,c in io))==len(io)
    blocks.append((ref,name,x*1.27,y*1.27,io))
block("U1","SC668S-CN / selected",33,36,M)
block("U2","TCA6424A RGJ",97,36,K)
block("J2","KP21 24P",97,153,J)
block("J3","LCM / DSI-2 target",158,36,"DSI_CLK_P DSI_CLK_N DSI_LN0_P DSI_LN0_N DSI_LN1_P DSI_LN1_N LCD_RST LCD_TE IO18 LCM28 LED_A LED_K GND")
block("J4","Touch 1V8 / option",158,89,"TP_RST TP_INT TP_SCL TP_SDA IO18 LCM28 GND")
block("J5","Rear 5MP / CSI-2",158,124,"CSI1_CLK_P CSI1_CLK_N CSI1_LN0_P CSI1_LN0_N CSI1_LN1_P CSI1_LN1_N MCAM_MCLK MCAM_RST MCAM_PWDN CAM_SCL CAM_SDA IO18 CAM28 CAM11 GND")
block("J6","Nano SIM + filters",158,184,"SIM_VCC SIM_D SIM_C SIM_R GND")
block("A1","Audio filters + loads",158,211,"MIC1_P MIC1_M EAR_M EAR_P SPK_M SPK_P GND")
block("J7","Type-C USB2 sink",220,36,C)
block("P1","STUSB4500 stage",220,94,"CC1 CC2 VBUS_RAW GATE_N PM_SCL PM_SDA PD_ALERT_N GND")
block("P2","OVP + reverse blocking",220,130,"VBUS_RAW GATE_N USB_5V GND")
block("P3","BQ25601 stage",220,155,"USB_5V SYS_RAW BAT_P BAT_NTC PM_SCL PM_SDA CHG_INT_N GND")
block("P4","TPS552892 stage",220,191,"SYS_RAW V38 GND")
block("BT1","1S protected / NTC",220,213,"BAT_P BAT_NTC GND")
block("P5","MAX17048 stage",286,36,"BAT_P PM_SCL PM_SDA GND")
block("P6","1V8 LDO / EN=REF18",286,61,"V38 REF18 K18 GND")
block("P7","LED constant current",286,86,"V38 BL_PWM LED_A LED_K GND")
block("A2","50R feed + pi x3",286,115,"ANT_MAIN ANT_DRX ANT_WIFI_BT GND")
block("A3","ESD + shield bond",286,139,"SHIELD USB_DP USB_DM CC1 CC2 VBUS_RAW GND")
block("A4","TVS / 1k / side SW",286,172,"PMIC_KEY GND")
block("A5","Rail decoupling",286,193,"V38 IO18 LCM28 CAM11 CAM28 GND")
block("A6","PM bus PU + I/O adapt",286,224,"PM_SDA PM_SCL CHG_INT_N PD_ALERT_N REF18 GND")
def pair(ref,value,x,y,n,m):
    block(ref,value,x,y,[(1,'~',n),(2,'~',m)])
for i,n in enumerate([k['net'] for k in keys]+['AUX25','AUX26','AUX27']):
    pair('R'+str(i+1),'22k',353+(i//12)*63,36+(i%12)*11,n,'K18')
for i,(n,v,power) in enumerate([('KEY_SCL','2k2','K18'),('KEY_SDA','2k2','K18'),('KEY_INT_N','10k','K18'),('KRESET_N','10k','K18'),('TP_SCL','2k2','IO18'),('TP_SDA','2k2','IO18'),('CAM_SCL','2k2','IO18'),('CAM_SDA','2k2','IO18'),('SIM_D','10k','SIM_VCC')]):
    pair('R'+str(25+i),v,353+(i//5)*63,177+(i%5)*11,n,power)
pair('C1','100n',416,221,'K18','GND')
pair('C2','100n',416,232,'K18','GND')
pair('C3','1u',353,232,'K18','GND')
def part(record,prefix):
    ref,name,x,y,io=record
    small=len(io)==2 and ref[0] in 'RC'
    w=3.81 if small else 15.24
    h=0 if small else 3.81*(len(io)-1)
    height=1.27 if small else 2.54
    n='Block_'+ref
    lib=[f'(symbol "{prefix}{n}" (pin_names (offset 0.7)) (in_bom yes) (on_board yes)',
         props("Reference",ref[0],0,5.08),props("Value",name,0,-h-5.08),
         f'(symbol "{n}_0_1" (rectangle (start {-w} {height}) (end {w} {q(-h-height)}) (stroke (width 0.254) (type default)) (fill (type background))))',
         f'(symbol "{n}_1_1"']
    inst=[f'(symbol (lib_id "Carrier:{n}") (at {q(x)} {q(y)} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")',
          props("Reference",ref,x,y-(3.81 if small else 7.62)),props("Value",name,x,y+h+(3.81 if small else 5.08))]
    nets=[]
    for i,(pin,num,net) in enumerate(io):
        a=-1 if small and i==0 else 1
        dx=a*(w+2.54)
        dy=0 if small else i*3.81
        u=ref+'-'+str(pin)
        lib.append(f'(pin passive line (at {q(dx)} {q(-dy)} {0 if a==-1 else 180}) (length 2.54) (name "{num}" (effects (font (size 1.0 1.0)))) (number "{pin}" (effects (font (size .9 .9)))))')
        inst.append(f'(pin "{pin}" (uuid "{uid(u)}"))')
        tail=x+dx+(a*16.51 if a<0 else 5.08)
        nets.append(line(x+dx,y+dy,tail,y+dy,'wire'+u))
        nets.append(label(net,tail,y+dy,'lab'+u))
    inst.append(f'(instances (project "carrier" (path "/{uid("root")}" (reference "{ref}") (unit 1)))))')
    return '\n'.join(lib+['))']),'\n'.join(inst+nets)

def schematic():
    lib=[];inst=[]
    for b in blocks:
        a,c=part(b,"Carrier:")
        lib.append(a);inst.append(c)
    put('Carrier.kicad_sym','\n'.join(['(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")']+[part(b,'')[0] for b in blocks]+[')']))
    put('sym-lib-table','(sym_lib_table (version 7) (lib (name "Carrier")(type "KiCad")(uri "$'+'{KIPRJMOD}/Carrier.kicad_sym")(options "")(descr "K21 interfaces")))')
    hdr=['(kicad_sch (version 20231120) (generator "eeschema")',f'(uuid "{uid("root")}") (paper "A2")',
        '(title_block (title "K21 / Interface study only - NOT FOR FABRICATION") (rev "A0"))','(lib_symbols',*lib,')',
        note('K21    /    CARRIER    +    POWER    +    INPUT',19,17,3.8),
        note('A0    /    接口设计    ·    非投板图    ·    同名网络相连',329,17,2.5)]
    for t,x in zip(['01     CORE','02     KEYS','03     MEDIA','04     USB / POWER','05     PERIPHERALS','06     KEY PULL-UPS     /     1.8 V'],[25,106,184,261,347,425]):
        hdr.append(note(t,x,28,1.9))
    msg=['本页用于核对接口与驱动。U1 仅列使用的引脚，地焊盘合并表示。U2、J2、J7 使用实际脚号或触点编号。',
         'P、A、BT、J3 至 J6 为功能块，端口名不代表封装脚号。电源保护、阻容、连接器和天线仍需细化。',
         'J7 仅 USB 2.0 受电端，CC1 与 CC2 归 P1 独占。U1 的 USB_CC、ID、SuperSpeed 不接，需厂商确认。',
         'P1 仅申请 5 V。外置充电、电量及稳压电路必须经负载、热和故障试验，再接入锂电池。']
    for i,t in enumerate(msg): hdr.append(note(t,22,333+10*i,2))
    put('carrier.kicad_sch','\n'.join(hdr+inst+['(sheet_instances (path "/" (page "1")))',' )']))
    put('carrier.kicad_pro',json.dumps({'meta':{'filename':'carrier.kicad_pro','version':1}}))
    with (root/'connections.csv').open('w',encoding='utf-8-sig',newline='') as f:
        rows=csv.writer(f); rows.writerow(['ref','block','pin_or_port','function','net','scope'])
        for ref,name,x,y,io in blocks:
            for a,b,c in io:
                rows.writerow([ref,name,a,b,c,'功能端口' if ref not in ('U1','U2','J2','J7') and ref[0] not in 'RC' else '选用引脚' if ref=='U1' else '触点'])
    nets=[c for ref,name,x,y,io in blocks for a,b,c in io]
    assert all(nets.count(n)>1 for n in nets)
    print('carrier:',len(blocks),'blocks/parts,',len(nets),'ports,',len(set(nets)),'nets')
def plan():
    lines=['''(kicad_pcb (version 20240108) (generator "pcbnew")
(general (thickness 1.0)) (paper "A4")
(title_block (title "K21 mechanical planning only - DO NOT FABRICATE") (rev "A0"))
(layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" signal) (3 "In3.Cu" power) (4 "In4.Cu" power) (31 "B.Cu" signal)
(36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
(38 "B.Mask" user) (39 "F.Mask" user)
(40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")
(44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
(setup (pad_to_mask_clearance 0)) (net 0 "")''']
    def rect(x,y,w,h,layer):
        lines.append(f'(gr_rect (start {x} {y}) (end {x+w} {y+h}) (stroke (width 0.15) (type default)) (fill none) (layer "{layer}") (uuid "{uid(str(len(lines)))}"))')
    def txt(t,x,y,size,layer):
        lines.append(f'(gr_text "{t}" (at {x} {y}) (layer "{layer}") (uuid "{uid(str(len(lines)))}") (effects (font (size {size} {size}) (thickness .14))))')
    rect(100,60,50,65,'Edge.Cuts')
    txt('CARRIER 50x65   /   PLACEMENT ONLY',125,54,1.7,'Dwgs.User')
    txt('SIDE A  +  SIDE B projected / NO COPPER',125,131,1.35,'Dwgs.User')
    # Origin at (2,6) in phone rear view. Optical center (12.35,13.25) in rear view.
    for x,y,w,h,t in [(3.5,12,43,44,'SC668S-CN   43 x 44'),(5.85,2.75,9,9,'CAM'),(17,1,16,6,'EAR'),(35,1,12,8,'RF'),(1,56.5,9,8,'TCA'),(12,60,26,4,'J2 24P'),(39,56,10,8,'FLEX')]:
        rect(100+x,60+y,w,h,'Dwgs.User');txt(t,100+x+w/2,60+y+h/2+(7 if t.startswith("SC668") else 0),1,'Dwgs.User')
    for x,y,w,h,t in [(2,12,22,13,'POWER'),(26,12,22,13,'SIM'),(2,32,12,6,'CSI'),(16,32,17,6,'AUDIO'),(3,49,26,5,'DSI / TP'),(31,49,16,5,'DEBUG')]:
        rect(100+x,60+y,w,h,'Cmts.User');txt(t,100+x+w/2,60+y+h/2,1,'Cmts.User')
    put('carrier.kicad_pcb','\n'.join(lines+[')']))
if __name__=='__main__': schematic(); plan()
