import json, re, sys
from pathlib import Path

VERSION = r'(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){1,3}'

def check(version, floor):
    """floor: one fixed version, or a list of fixed versions (one per supported branch)."""
    floors = [floor] if isinstance(floor, str) else list(floor)
    if not floors or not all(re.fullmatch(VERSION, s) for s in [version, *floors]):
        return 'unknown'
    current = tuple(map(int, version.split('.')))
    for f in floors:
        required = tuple(map(int, f.split('.')))
        k = 1 if len(required) == 2 else 2   # two-part versions (17.3) branch on the major only
        if len(current) == len(required) and current[:k] == required[:k]:
            return 'meets-floor' if current >= required else 'below-floor'
    return 'other-branch'

if __name__=='__main__':
    rule = json.loads(Path(__file__).with_name('rule.json').read_bytes())
    floor = rule.get('floors') or rule['floor']
    floors = [floor] if isinstance(floor, str) else floor
    if sys.argv[1:]==['--test']:
        expected=[('1.2.2','below-floor'),('1.2.3.0','other-branch'),('1.2.3.0','other-branch'),('1.2.3','meets-floor'),('1.2.12','meets-floor'),('1.3.0','other-branch'),('1.2.3-alpha','unknown')]
        multi=[('0.11.5','below-floor'),('0.11.6','meets-floor'),('0.12.0','below-floor'),('0.12.1','meets-floor'),('0.13.0','other-branch')]
        if any(check(v,'1.2.3')!=r for v,r in expected) or any(check(v,['0.11.6','0.12.1'])!=r for v,r in multi) or any(check(f,floor)!='meets-floor' for f in floors):
            sys.exit(1)
    elif len(sys.argv)==2:
        result=check(sys.argv[1],floor)
        print(result)
        sys.exit({'meets-floor':0,'below-floor':2}.get(result,1))
    else: sys.exit(2)
