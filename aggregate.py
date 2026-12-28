from pathlib import Path
import re,sys,json,tomllib,collections,math

def severity(cvss):
    if not cvss.startswith(('CVSS:3.0/','CVSS:3.1/')): return 0
    fields=dict(x.split(':') for x in cvss.split('/')[1:])
    def val(key,**kw):return kw[fields[key]]
    impact=1-math.prod(1-val(x,H=.56,L=.22,N=0) for x in 'CIA')
    changed=fields['S']=='C'
    score=7.52*(impact-.029)-3.25*(impact-.02)**15 if changed else 6.42*impact
    if score<=0:return 0
    exploit=8.22*val('AV',N=.85,A=.62,L=.55,P=.2)*val('AC',L=.77,H=.44)*val('PR',N=.85,L=.68 if changed else .62,H=.5 if changed else .27)*val('UI',N=.85,R=.62)
    base=math.ceil((score+exploit)*(1.08 if changed else 1)*10)/10
    return 4 if base>=9 else 3 if base>=7 else 2 if base>=4 else 1

def aggregate(report,db):
    groups=collections.defaultdict(set)
    alerts=collections.defaultdict(set)
    repos=report['repos']
    for name,r in repos.items():
        for items in r.get('audit',{}).values():
            for pkg,ident in items or []:
                if not re.fullmatch('[a-zA-Z0-9_-]+',pkg) or not re.fullmatch('RUSTSEC-[0-9]{4}-[0-9]{4}',ident): continue
                if not (db/'crates'/pkg/(ident+'.md')).is_file():continue
                groups[pkg].add(name)
                alerts[pkg].add(ident)
    out={}
    for pkg,ids in alerts.items():
        issues={}
        for ident in sorted(ids):
            raw=(db/'crates'/pkg/(ident+'.md')).read_text(encoding='utf8')
            meta=tomllib.loads(raw.split('```toml',1)[1].split('```')[0])
            issues[ident]={'patch':meta['versions'].get('patched',[]),'severity':severity(meta['advisory'].get('cvss',''))}
        out[pkg]=dict(count=len(groups[pkg]),issues=issues)
    rows=list(repos.values())
    return dict(time=report['time'],expected=report['expected'],scanned=sum(r['state']=='scanned' for r in rows),files=sum(r.get('files',0) for r in rows),skipped=sum(r.get('skipped',0) for r in rows),locks=sum(a is not None for r in rows for a in r.get('audit',{}).values()),packages=out)
if __name__=='__main__':
    data=aggregate(json.loads(Path(sys.argv[1]).read_bytes()),Path.home()/'.cargo/advisory-db')
    print({k:v for k,v in data.items() if k!='packages'})
    print([(k,v['count'],max(q['severity'] for q in v['issues'].values())) for k,v in data['packages'].items()])
    Path(sys.argv[2]).write_text(json.dumps(data))
