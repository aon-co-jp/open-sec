from pathlib import Path
from html import escape as esc
from datetime import datetime, timezone, timedelta
import json,re,sys,time
from guards import prefix
import ledger
ROOT=Path(__file__).resolve().parent
JST=timezone(timedelta(hours=9))
def date(n):
    return datetime.fromtimestamp(n,JST).strftime('%Y-%m-%d %H:%M')
def bi(ja,en):
    return '<span class="ja" lang="ja">'+esc(ja)+'</span><span class="en" lang="en">'+esc(en)+'</span>'
def duo(s): return bi(*s.split('/',1))
AI_NAMES=set('numpy scipy pandas scikit-learn sklearn tensorflow keras torch pytorch transformers tokenizers safetensors onnx onnxruntime xgboost lightgbm catboost jax jaxlib langchain llama-index llama-cpp-python openai anthropic huggingface-hub diffusers accelerate peft datasets sentencepiece tiktoken vllm gradio mlflow ray candle-core tch burn ndarray linfa smartcore llama_cpp'.split())
KINDS={'AI Library':'AIライブラリ','Library':'ライブラリ','Language':'言語本体','Framework':'フレームワーク','Tool':'開発環境','Command':'Linuxコマンド','Shell':'シェル','Database':'データベース','Project':'自作リポジトリ'}
LEVELS=['未評価/Unrated','低/Low','中/Moderate','高/High','緊急/Critical']
def reference(ident):
    if ident.startswith('RUSTSEC-'):return 'https://rustsec.org/advisories/'+ident+'.html'
    return 'https://github.com/advisories/'+ident
def data_rows(agg,search,verified):
    result=[]
    packages=agg['packages']
    guards={(r['name'],r['id']):r['guard'] for r in search['rows'] if r.get('guard')}
    def add(name,lang,kind,issue,old,refs,floor='',new=None,guard=None,priority=0):
        if name.lower() in AI_NAMES and kind=='Library': kind='AI Library'
        app=packages.get(name,{}) if lang=='Rust' else {}
        severity=max([priority]+[i['severity'] for i in app.get('issues',{}).values()])
        fixed=verified.get(name,0) if new else 0
        if not guard and ledger.floors(floor):
            try: guard=ledger.pkg(name,kind)
            except ValueError: pass
        result.append(dict(name=name,lang=lang,kind=kind,issue=issue,old=old,refs=refs,floor=floor,new=new,guard=guard,level=severity,count=app.get('count'),fixed=fixed))
    known=set()
    for line in (ROOT/'catalog.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('#'):continue
        name,floor,ids,tag,issue,*desc=line.split('|')
        known.add(name)
        refs={'RUSTSEC-2026-'+key:reference('RUSTSEC-2026-'+key) for key in ids.split()}
        for key in packages.get(name,{}).get('issues',{}):refs[key]=reference(key)
        add(name,'Rust','Library',issue,desc[:3],refs,floor,desc[3:],priority={'bytes':2,'cookie':2,'libsqlite3-sys':2,'lz4_flex':3}.get(name,0))
    for name,pkg in packages.items():
        if name in known:continue
        refs={key:reference(key) for key in pkg['issues']}
        add(name,'Rust','Library','依存する版にRustSecの通知あり。対象機能の利用を要確認。/RustSec match in a lockfile. Verify whether affected features are used.',
            ['Rust依存ライブラリ/Rust dependency','既存プロジェクトで利用中/Already integrated','通知ごとに修正範囲が異なる/Version ranges vary by advisory'],refs)
    import bulletin
    for line in (ROOT/'platforms.txt').read_text(encoding='utf-8-sig').splitlines()+bulletin.rows(ROOT):
        name,lang,kind,floor,ident,url,issue,*old=line.split('|')
        add(name,lang,kind,issue,old,{ident:url},floor,guard=guards.get((name,ident)))
    for item in search['rows']:
        ident=item['id']
        if not re.fullmatch('GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}',ident):continue
        if not re.fullmatch('[a-zA-Z][a-zA-Z0-9_./-]{0,78}',item['name']):continue
        add(item['name'],item['lang'],'Library','GitHub審査済みの通知。対象版/Reviewed GitHub advisory. Affected versions',
            ['パッケージの対象版を照合/Check the affected package versions','上流の修正情報を参照可能/Upstream release guidance available','利用機能への影響は個別確認/Assess actual feature exposure'],{ident:reference(ident)},item['floor'],guard=item.get('guard'),priority=item.get('level',0))
        result[-1]['affected']=item['affected']
    return result

def ranks(rows):
    def urgent(r):
        n=r['count'] or 0
        return (-(n>0),-((r['level']>=3)), -n,-r['level'],r['name'].lower())
    sorters={'priority':urgent,'alpha':lambda r:r['name'].casefold(),'category':lambda r:(r['kind'],r['lang'],r['name'].casefold()),
             'langs':lambda r:(r['lang'].casefold(),r['name'].casefold()),
             'fw':lambda r:(r['kind']!='Framework',r['lang'].casefold(),r['name'].casefold()),
             'ai':lambda r:(r['kind']!='AI Library',r['lang'].casefold(),r['name'].casefold()),
             'db':lambda r:(r['kind']!='Database',r['lang'].casefold(),r['name'].casefold()),
             'cmd':lambda r:(r['kind'] not in('Command','Shell'),r['kind']=='Command',r['lang'].casefold(),r['name'].casefold()),
             'lib':lambda r:(r['kind'] not in('Library','AI Library'),r['kind']=='AI Library',r['lang'].casefold(),r['name'].casefold()),'done':lambda r:(not r['fixed'],not r['guard'],urgent(r)),'recent':lambda r:(-r['fixed'],urgent(r))}
    for key,fn in sorters.items():
        for i,r in enumerate(sorted(rows,key=fn)):r[key]=i
    return sorted(rows,key=urgent)

def detail(r,first):
    style=';'.join('--'+k+':'+str(r[k]) for k in ['priority','category','alpha','langs','fw','ai','cmd','db','lib','done','recent'])
    name=esc(r['name'])
    status=duo('対応済み · 独自版/Adapter tested') if r['fixed'] else duo('版検査のみ/Version check') if r['guard'] else duo('要対応/Open')
    level=r['level']
    count=str(r['count']) if r['count'] is not None else '—'
    kind=bi(KINDS[r['kind']],r['kind'])
    summary=f'<span class="pill s{level}">{duo(LEVELS[level])}</span><b>{name}<small>{esc(r["lang"])}</small></b><span class="kind">{kind}<small>{status}</small></span><span class="count">{count}</span><span class="issue">{duo(r["issue"])} {esc(r.get("affected",""))}</span><span class="plus" aria-hidden="true"></span>'
    def box(label,title,values):
        tags=['機能・特徴/Features','メリット/Benefit','デメリット・制約/Trade-off']
        return '<section><div class="tag">'+duo(label)+'</div><h3>'+title+'</h3>'+''.join('<div class="value"><b>'+duo(k)+'</b>'+duo(v)+'</div>' for k,v in zip(tags,values))+'</section>'
    old=box('対応前 · 上流版/Original upstream',name,r['old'])
    if r['new']:
        new=box('独自版 · 限定実装/Independent adapter',esc(ledger.pkg(r['name'],r['kind'])),r['new'])
    elif r['guard']:
        new=box('生成済み · 版検査/Generated version check',esc(r['guard']),['同一系列の版番号を修正の下限と比較。/Compare a version on the same branch against the fix floor.','下限前後の自動試験を実施。/Tests cover version boundaries.','製品本体の修正や互換実装は含まない。/Does not patch or replace the product.'])
    else:
        new=box('独自版の状況/Adapter status',duo('未対応/Pending'),['検証した独自版はありません。/No verified adapter available.','上流の修正版を確認できます。/Use upstream release guidance.','導入済みの版と設定の確認が必要です。/Check installed versions and configuration.'])
    links=''.join('<a href="'+esc(url)+'" rel="noreferrer">'+esc(key)+' ↗</a>' for key,url in r['refs'].items())
    if ledger.floors(r.get('floor')):
        try:
            lg,nm=ledger.slug(r['lang']),ledger.pkg(r['name'],r['kind'])
            links+='<a href="'+esc(ledger.url(lg,nm))+'" rel="noreferrer">GitHub ↗</a>'
            links+=''.join('<a href="'+esc(ledger.raw(lg,nm,f))+'" download rel="noreferrer">'+bi('ダウンロード ','Download ')+f+'</a>' for f in ('check.py','rule.json'))
            links+='<a href="'+esc(ledger.ZIP)+'" rel="noreferrer">'+bi('全体 ZIP','Whole ZIP')+'</a>'
        except ValueError: pass
    version=esc(r['floor']) if r['floor'] not in ('','—') else duo('通知で確認/See advisory')
    checked=(duo('独自版の確認日/Adapter checked')+' '+date(r['fixed'])+' JST') if r['fixed'] else ''
    opened=' open' if first else ''
    return f'<details class="row" style="{style}"{opened}><summary>{summary}</summary><div class="info"><div class="bar"><strong>{duo("上流修正版の例/Example upstream fix")}　{version}</strong><small>{checked}</small></div><div class="compare">{old}{new}</div><div class="refs">{links}</div></div></details>'

def render(agg,search,verified):
    rows=ranks(data_rows(agg,search,verified))
    metrics=[('所有リポジトリの確認/Repositories checked',str(agg['scanned'])+' / '+str(agg['expected'])),('依存監査を行ったロックファイル/Lockfiles audited',agg['locks']),('独自版の試験合格/Adapters tested',sum(bool(r['fixed']) for r in rows))]
    modes=[('lang','言語別/By language'),('fw','フレームワーク別/Frameworks'),('ai','AIライブラリ/AI libraries'),('cmd','Linuxコマンド・シェル/Linux commands &amp; shells'),('db','データベース/Databases'),('lib','ライブラリ/Libraries'),('priority','緊急度・需要順/Priority'),('abc','ABC順/A–Z'),('category','カテゴリー順/Category'),('done','対応済み順/Completed'),('recent','最近対応済み順/Recently tested')]
    title=bi('脆弱性一覧','Vulnerability register')
    total=len(rows)
    stats=''.join('<div><small>'+duo(label)+'</small><b>'+str(n)+'</b></div>' for label,n in metrics)
    sort=''.join('<input type="radio" name="sort" id="'+key+'"'+(' checked' if key=='priority' else '')+'><label for="'+key+'">'+duo(label)+'</label>' for key,label in modes)
    head=''.join('<span>'+duo(k)+'</span>' for k in ['深刻度/Severity','対象・言語/Package & language','分類・対応/Type & status','需要/Repos','問題の概要/Advisory summary'])+'<span></span>'
    values=dict(title=title,stats=stats,date=date(agg['time']),head=head,sort=sort,
        explain=bi('影響候補のある項目を優先し、深刻度が緊急・高のものから、該当リポジトリ数の多い順に表示します。','Observed dependencies come first. Critical and high severity entries lead, then larger repository counts.'),
        action=bi(f'{total} 項目　＋ で比較',f'{total} entries · Expand to compare'),
        scope=bi(f"静的検査 {agg['files']:,} ファイル。対象形式のうち {agg['skipped']} 件は未検査。需要の「—」は未集計です。",f"{agg['files']:,} files scanned, {agg['skipped']} eligible files skipped. A dash means no measured count."),
        method=bi('需要は既定ブランチの Cargo.lock に該当通知があったリポジトリ数です。深刻度は取得済みのCVSS v3またはGitHubの評価の最大値です。未評価は安全を意味しません。','Demand counts distinct default branches with matching Cargo.lock alerts. Severity uses the highest available CVSS v3 or GitHub rating. Unrated does not imply safety.'),
        limits=bi('対応済みは独自版の限定試験と依存監査の合格を示します。導入先での解消や完全互換は未確認です。最近対応済み順は独自版の確認日時を使用します。各通知で利用系列に合った修正を確認してください。','Completed means an adapter passed scoped tests and dependency audit. Deployment and full compatibility remain unverified. Recent uses adapter verification time. Consult each advisory for branch-specific fixes.'),
        rows=''.join(detail(r,False) for i,r in enumerate(rows)))
    names=[n for n in (ROOT/'repos.txt').read_text(encoding='utf-8').split() if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}',n)] if (ROOT/'repos.txt').exists() else []
    values['repos']='<section class="repos"><h2>'+bi('aon-co-jp の公開リポジトリ','Public repositories of aon-co-jp')+' ('+str(len(names))+')</h2><p><a href="https://github.com/aon-co-jp">https://github.com/aon-co-jp</a></p><ul>'+''.join('<li><a href="https://github.com/aon-co-jp/'+n+'">'+n+'</a></li>' for n in names)+'</ul></section>'
    page=(ROOT/'pages/index.html').read_text(encoding='utf-8-sig')
    return re.sub('@([a-z]+)@',lambda m:values[m[1]],page)
if __name__=='__main__':
    agg,search,verified=[json.loads(Path(s).read_bytes()) for s in sys.argv[1:4]]
    dest=Path(sys.argv[4])
    tmp=dest.with_suffix('.tmp')
    tmp.write_bytes(render(agg,search,verified).encode())
    tmp.chmod(0o644)
    tmp.replace(dest)

