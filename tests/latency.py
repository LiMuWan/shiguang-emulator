"""Offline lab tool. Parse optical fixture CSV or 'adb shell dumpsys gfxinfo cn.shiguang.k21 framestats'."""
import argparse,csv,json,math,statistics
from pathlib import Path
def stats(samples):
    data=sorted(samples)
    if not data or any(not math.isfinite(x) or x<0 for x in data): raise ValueError("invalid/empty timing samples")
    def p(v):return round(data[math.ceil(v*len(data))-1],3)
    return dict(n=len(data),p50_ms=p(.5),p95_ms=p(.95),p99_ms=p(.99),worst_ms=p(1))
def optical(data):
    rows=csv.DictReader(data.splitlines())
    values=[]; errors=0; seen=set()
    for row in rows:
        seq=row['id'].strip()
        if not seq or seq in seen: raise ValueError('empty or duplicate test ID')
        seen.add(seq)
        if row['status'].strip()!='ok':
            errors+=1
            continue
        values.append((int(row['pixel_us'])-int(row['contact_us']))/1000)
    report=stats(values) if values else {'n':0}
    report.update(trials=len(seen),errors=errors,metric="contact_to_visible_ms")
    report['meets_initial_target']=len(values)>=1000 and errors==0 and report['p95_ms']<=50 and report['p99_ms']<=80
    return report
def frames(data):
    hdr=None; skip=0; diff=[]
    for line in data.splitlines():
        if line.strip()=='---PROFILEDATA---': hdr=None; continue
        cols=line.strip().split(',')
        if 'Flags' in cols and 'IntendedVsync' in cols and 'FrameCompleted' in cols:
            hdr=cols;continue
        if not hdr or len(cols)<3: continue
        row=dict(zip(hdr,cols))
        try:
            flags,start,finish=(int(row[k]) for k in ('Flags','IntendedVsync','FrameCompleted'))
        except (KeyError,ValueError):
            skip+=1;continue
        if flags!=0 or not 0<start<finish<2**63-1:
            skip+=1;continue
        diff.append((finish-start)/1e6)
    report=stats(diff)
    report.update(metric="intended_vsync_to_frame_completed_ms",skipped=skip,
                  over_16_67=sum(x>1000/60 for x in diff),over_33_33=sum(x>1000/30 for x in diff),
                  over_100=sum(x>100 for x in diff))
    return report
def self_test():
    header='id,contact_us,pixel_us,status\n'
    data=header+''.join(f'{n},500,40500,ok\n' for n in range(1000))
    assert optical(data)['meets_initial_target']
    assert not optical(data+'f,,,missing\n')['meets_initial_target']
    assert not optical(header+'1,,,missing\n')['meets_initial_target']
    assert not optical(data.replace('40500','60500'))['meets_initial_target']
    assert stats(range(1,101))['p95_ms']==95
    for bad in [header+'1,2,1,ok',data+'0,2,3,ok']:
        try: optical(bad)
        except ValueError: continue
        raise AssertionError
    raw='---PROFILEDATA---\nFlags,Vsync,IntendedVsync,FrameCompleted,\n0,17,2,10000002,\n0,2,3,120000003,\n1,1,1,22,\n---PROFILEDATA---'
    f=frames(raw)
    assert f['p95_ms']==120 and f['over_100']==1 and f['skipped']==1
    print("PASS timing parser on synthetic records only")
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['optical','frames','selftest'])
    ap.add_argument('file',nargs='?',type=Path)
    args=ap.parse_args()
    if args.mode=='selftest': self_test()
    else:
        if args.file is None: ap.error("provide a measurement file")
        print(json.dumps((optical if args.mode=='optical' else frames)(args.file.read_text(encoding='utf-8-sig')),indent=2))
