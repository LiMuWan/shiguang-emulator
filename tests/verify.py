"""Cross-check the actual exported KiCad netlist, BSP, APK and the single source of key positions."""
from pathlib import Path
from hashlib import sha256
import csv, re, sys, zipfile, xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
def rows(p):
    with (root/p).open(encoding="utf-8-sig") as f: return list(csv.DictReader(f))
def read(p): return (root/p).read_text(encoding='utf8')
def check():
    assert __debug__
    nets={}
    for n in ET.parse(root/'hardware/mainboard/carrier.xml').findall('.//nets/net'):
        for pin in n.findall('node'):
            k=pin.get('ref'),pin.get('pin')
            assert k not in nets
            nets[k]=n.get('name').lstrip('/')
    links=rows('hardware/mainboard/connections.csv')
    assert len(nets)==len(links)==313 and len(set(nets.values()))==90
    assert nets=={(p['ref'],p['pin_or_port']):p['net'] for p in links}
    print('KiCad XML agrees with 313 ports / 90 nets (functional interface scope)')
    keys=rows('hardware/keypad/keymap.csv')
    app=rows('system/input.csv')
    dt=read('system/k21-keys.dtsi')
    kl=dict(re.findall(r'^key\s+(\d+)\s+(\S+)',read('system/k21-keypad.kl'),re.M))
    assert len(kl)==len(set(kl.values()))==len(keys)==len(app)==21
    for i,(p,k) in enumerate(zip(keys,app)):
        assert p.items() <= k.items()
        n=p['net']
        assert n==nets['U2',str(i+1)]==nets['J2',p['J1_pin']]==nets['R'+str(i+1),'1']
        assert nets['R'+str(i+1),'2']=='K18'
        assert k['line']==str(i) and kl[k['linux']]==k['android']
        block=dt.split('key-'+str(i)+' {')[1].split('};')[0]
        assert f"linux,code = <{k['linux']}>;" in block and f'<&k21_exp {i} GPIO_ACTIVE_LOW>' in block
        assert f'{n}-{k["key"]}' in block
    assert all(nets['J2',pin]=='GND' for pin in ('1','13','24'))
    assert nets['U2','26']=='GND' and 'reg = <0x22>' in dt
    for u,v,net in [('199','32','KEY_INT_N'),('245','29','KEY_SCL'),('246','30','KEY_SDA')]:
        assert nets['U1',u]==nets['U2',v]==net
    print('21 switches -> connector -> I2C -> Linux -> Android mapping PASS')
    with zipfile.ZipFile(root/'android/out/K21-debug.apk') as z:
        assert z.testzip() is None
        dex=z.read('classes.dex')
        for name in ['NineLights.mrp','KeyLab.mrp']:
            data=z.read('assets/'+name)
            assert data==(root/'retro/mrp'/name).read_bytes()
            assert sha256(data).hexdigest().encode() in dex
        assert all(k in dex for k in (b'Lcn/shiguang/k21/Home;',b'Lk21/retro/RetroBridge;',b'Lk21/retro/MrpProgram;'))
        print('APK contains launcher, bridge, VM and two exact hash-matched assets')
    print('No physical measurement is implied.')
if __name__=='__main__': check()
