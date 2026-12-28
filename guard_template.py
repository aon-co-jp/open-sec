import json, re, sys
from pathlib import Path

def check(version, floor):
    if not all(re.fullmatch(r'(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2,3}',s) for s in (version,floor)):
        return 'unknown'
    current,required=[tuple(map(int,s.split('.'))) for s in (version,floor)]
    if len(current)!=len(required) or current[:2]!=required[:2]: return 'other-branch'
    return 'meets-floor' if current>=required else 'below-floor'

if __name__=='__main__':
    floor=json.loads(Path(__file__).with_name('rule.json').read_bytes())['floor']
    if sys.argv[1:]==['--test']:
        expected=[('1.2.2','below-floor'),('1.2.3.0','other-branch'),('1.2.3.0','other-branch'),('1.2.3','meets-floor'),('1.2.12','meets-floor'),('1.3.0','other-branch'),('1.2.3-alpha','unknown')]
        if any(check(v,'1.2.3')!=r for v,r in expected) or check(floor,floor)!='meets-floor':
            sys.exit(1)
    elif len(sys.argv)==2:
        result=check(sys.argv[1],floor)
        print(result)
        sys.exit(0 if result=='meets-floor' else 2)
    else: sys.exit(2)
