"""Render the last twelve calendar months. Run with gh authenticated."""
import json, subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

tz = timezone(timedelta(hours=8))
now = datetime.now(tz)
months = [divmod(now.year*12 + now.month - 1 - i, 12) for i in reversed(range(12))]
keys = [f'{y}-{m+1:02}' for y,m in months]
stats = {k:[0,0] for k in keys}
seen = set()

def query(q, **args):
    payload = json.dumps(dict(query=q, variables=args))
    result = subprocess.run(['gh','api','graphql','--input','-'],input=payload,
                            capture_output=True,encoding='utf8',timeout=90)
    if result.returncode:
        raise RuntimeError(result.stderr + result.stdout[:500])
    return json.loads(result.stdout)['data']['user']

def collect():
    cursor = None
    while True:
        user = query("""query($cursor:String){user(login:"xmlcjc"){id repositories(first:50,
        privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false,after:$cursor){
        nodes{name} pageInfo{endCursor hasNextPage}}}}""",cursor=cursor)
        repos = user['repositories']
        for repo in repos['nodes']:
            after = None
            while True:
                data = query("""query($name:String!,$id:ID!,$after:String){user(login:"xmlcjc"){
                repository(name:$name){defaultBranchRef{target{... on Commit{
                history(first:50,after:$after,author:{id:$id}){
                pageInfo{endCursor hasNextPage} nodes{oid authoredDate additions parents{totalCount}}
                }}}}}}}""",name=repo['name'],id=user['id'],after=after)
                ref = data['repository']['defaultBranchRef']
                if not ref:
                    break
                page = ref['target']['history']
                for c in page['nodes']:
                    k = datetime.fromisoformat(c['authoredDate'].replace('Z','+00:00')).astimezone(tz).strftime('%Y-%m')
                    if k in stats and c['oid'] not in seen:
                        seen.add(c['oid'])
                        stats[k][0] += 1
                        if c['parents']['totalCount'] < 2:
                            stats[k][1] += c['additions']
                if not page['pageInfo']['hasNextPage']:
                    break
                after = page['pageInfo']['endCursor']
        if not repos['pageInfo']['hasNextPage']:
            break
        cursor = repos['pageInfo']['endCursor']

def render():
    total, lines = map(sum,zip(*stats.values()))
    peak = max(1,max(c for c,a in stats.values()))
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="358" viewBox="0 0 1200 358">
<title>{keys[0]} — {keys[-1]} · {total} 次提交 · 新增 {lines:,} 行</title>
<defs>
<linearGradient id="bg" x2="0" y2="1"><stop stop-color="#10273e"/><stop offset="1" stop-color="#235466"/></linearGradient>
<linearGradient id="ridge" x2="0" y2="1"><stop stop-color="#ffce87"/><stop offset=".36" stop-color="#53c2ac"/><stop offset="1" stop-color="#216879"/></linearGradient>
</defs>
<style>
text{{font-family:'Segoe UI','Microsoft YaHei',sans-serif;fill:#ebfffa;font-size:19px;font-variant-numeric:tabular-nums}}
.num{{font-weight:700;fill:#ffd497;font-size:21px}}
@media(prefers-reduced-motion:no-preference){{
.trail{{animation:trace 2.1s ease-out both}}@keyframes trace{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
.beacon{{animation:pulse 2.5s infinite}}@keyframes pulse{{from{{r:5;opacity:.9}}to{{r:17;opacity:0}}}}
}}
</style>
<rect width="1200" height="358" rx="22" fill="url(#bg)"/>
<text x="35" y="47" style="font-size:26px;font-weight:700">每月提交</text>
<text x="175" y="46" style="fill:#b3d5dd">{keys[0].replace('-','.')} — {keys[-1].replace('-','.')}</text>
<text x="1164" y="47" text-anchor="end" style="font-size:23px">{total:,} 次提交　<tspan fill="#84e4cf">+{lines:,} 行</tspan></text>
<path d="M35 70H1165 M35 228H1165" stroke="#b3e6ed" opacity=".28"/>
<text x="31" y="269">月份</text><text x="31" y="301" class="num">提交</text><text x="31" y="334" style="fill:#84e4cf">新增行</text>"""]
    points = [(149+i*91,228-round(126*c/peak)) for i,(c,a) in enumerate(stats.values())]
    for x,y in points:
        svg.append(f'<path d="M{x} 84V228" stroke="#d7fff5" opacity=".15" stroke-dasharray="3 6"/>')
    path = 'M'+ ' '.join(f'{x},{y}' for x,y in points)
    svg.append(f'<path d="{path} V228 H149Z" fill="url(#ridge)"/><path d="{path}" fill="none" stroke="#87e1ce" stroke-width="3" opacity=".5"/><path class="trail" d="{path}" pathLength="1" stroke-dasharray="1" fill="none" stroke="#ffdc9e" stroke-width="3"/>')
    for (x,y),(k,(c,a)) in zip(points,stats.items()):
        month = int(k[-2:])
        if k==keys[-1]:
            svg.append(f'<circle class="beacon" cx="{x}" cy="{y}" r="10" fill="none" stroke="#ffe2ac" stroke-width="2"/>')
        size = min(18, int(135/len(f'{a:,}')))
        svg.append(f"""<g text-anchor="middle">
<circle cx="{x}" cy="{y}" r="5" fill="#ffce87" stroke="#19394a" stroke-width="2"/>
<text x="{x}" y="269">{month}月</text>
<text x="{x}" y="301" class="num">{c}</text>
<text x="{x}" y="334" style="font-size:{size}px;fill:#84e4cf">{a:,}</text></g>""")
    return '\n'.join(svg+['</svg>',''])

if __name__ == '__main__':
    collect()
    print(stats)
    Path(__file__).with_name('ridge.svg').write_text(render(),encoding='utf-8')
