"""Keypad board is authoritative. Emit BSP input and Android layout from its connector map."""
import csv
from pathlib import Path
root = Path(__file__).resolve().parent
def key_table():
    # numeric Linux input-event-codes.h values allow this to work on older vendor trees
    mapping = {
        'LEFT_SOFT':(139,'SOFT_LEFT'), 'BACK':(158,'BACK'), 'CALL':(231,'CALL'), 'END':(107,'ENDCALL'),
        'UP':(103,'DPAD_UP'), 'DOWN':(108,'DPAD_DOWN'), 'LEFT':(105,'DPAD_LEFT'),
        'RIGHT':(106,'DPAD_RIGHT'), 'OK':(352,'DPAD_CENTER'),
        'STAR':(522,'STAR'), 'HASH':(523,'POUND'), '0':(11,'0'),
        **{str(n):(n+1,str(n)) for n in range(1,10)}
    }
    with (root.parent/'hardware/keypad/keymap.csv').open(encoding='utf-8-sig') as f:
        keys=list(csv.DictReader(f))
    assert len(keys)==len(mapping)==len(set(k['key'] for k in keys))
    for n,k in enumerate(keys):
        assert k['net']==f'K{n+1:02}' and k['TCA6424A_port']==f'P{n//8}{n%8}'
        assert int(k['J1_pin'])==n+(2 if n<11 else 3)
        k['line']=n
        k['linux'],k['android']=mapping[k['key']]
    return keys

def generate():
    keys=key_table()
    with (root/'input.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(keys[0]))
        w.writeheader()
        w.writerows(keys)
    # Verify actual controller and TLMM names against the supplied vendor device tree.
    head="""/* K21 EVT: require QUP0 SE0 in I2C mode on GPIO 0/1, GPIO2 as INT.
 * Map k21_i2c and tlmm labels to the vendor BSP before inclusion.
 * No AP sleep wake event here. Use the physically separate PMIC PWRKEY.
 */
#include <dt-bindings/gpio/gpio.h>
#include <dt-bindings/interrupt-controller/irq.h>
&k21_i2c {
    status = "okay";
    clock-frequency = <400000>;
    k21_exp: gpio@22 {
        compatible = "ti,tca6424";
        reg = <0x22>;
        gpio-controller;
        #gpio-cells = <2>;
        interrupt-parent = <&tlmm>;
        interrupts = <2 IRQ_TYPE_LEVEL_LOW>;
        interrupt-controller;
        #interrupt-cells = <2>;
    };
};
/ {
    k21-keys {
        compatible = "gpio-keys";
        label = "k21-keypad";
"""
    layout=['# Generated from hardware/keypad/keymap.csv. Do not replace Generic.kl.']
    for k in keys:
        head += f"""        key-{k['line']} {{
            label = "{k['net']}-{k['key']}";
            linux,code = <{k['linux']}>;
            gpios = <&k21_exp {k['line']} GPIO_ACTIVE_LOW>;
            debounce-interval = <10>;
        }};
"""
        layout.append(f"key {k['linux']:3d}   {k['android']}")
    (root/'k21-keys.dtsi').write_text(head+"    };\n};\n",encoding='utf8')
    (root/'k21-keypad.kl').write_text('\n'.join(layout)+'\n',encoding='utf8')

if __name__=='__main__': generate()
