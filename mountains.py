"""Render the last four calendar months. Run with gh authenticated."""
import json, subprocess, random, math
from datetime import datetime, timezone, timedelta
from pathlib import Path

tz = timezone(timedelta(hours=8))
now = datetime.now(tz)
months = [divmod(now.year*12 + now.month - 1 - i, 12) for i in reversed(range(4))]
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


collect()
print(stats)
data = [(int(k[-2:]), count, f'{lines:,}') for k,(count,lines) in stats.items()]
random.seed(12)
out=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" width="1200" height="460">
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#163552"/><stop offset=".41" stop-color="#be8186"/><stop offset=".68" stop-color="#ffc88a"/></linearGradient>
<clipPath id="frame"><rect width="1200" height="460" rx="24"/></clipPath></defs>
<g clip-path="url(#frame)" font-family="Segoe UI,Microsoft YaHei,sans-serif">
<rect width="1200" height="460" fill="url(#sky)"/>''']
def path(pts,col):
    out.append('<path fill="#'+col+'" d="M'+' '.join('%d,%d'%p for p in pts)+'Z"/>')
def rock(a,b,n,amp):
    if not n:return [a]
    x,y=a;u,v=b
    p=((x+u)/2,(y+v)/2+random.uniform(-amp,amp))
    return rock(a,p,n-1,amp*.58)+rock(p,b,n-1,amp*.58)
for i in range(72):
    out.append(f'<circle cx="{random.randrange(1200)}" cy="{random.randrange(150)}" r="{random.choice([.7,1,1.4])}" fill="#ffecce" opacity=".6"/>')
out.append('<g fill="#ffdf9c"><circle cx="438" cy="175" r="106" opacity=".09"/><circle cx="438" cy="175" r="81" opacity=".17"/><circle cx="438" cy="175" r="59"/></g>')
for level,col in enumerate(['b47279','915e71','654d6a']):
    pts=[(i*100,random.randint(153,224)+level*32) for i in range(13)]
    path(sum([rock(a,b,5,24) for a,b in zip(pts,pts[1:])],[])+[pts[-1],(1200,380),(0,380)],col)
for i in [2,1,3,0]:
    m,c,a=data[-4+i]
    x=150+300*i;h=266*(c/max(1,max(v for _,v,_ in data)))**.65;y=332-h
    if not c:continue
    top=(x,y)
    left=rock((x-235,337),(x-92,y+.48*h),5,20)+rock((x-92,y+.48*h),top,5,14)
    right=rock(top,(x+82,y+h*.44),5,16)+rock((x+82,y+h*.44),(x+244,337),5,20)+[(x+244,337)]
    ridge=[top,(x-9,y+h*.14),(x+10,y+.28*h),(x-28,y+.53*h),(x-21,y+.52*h),(x-83,337)]
    path(left+right,'223754')
    path(left+ridge,'bb6b60')
    path(left[:44]+[(x-50,y+h*.53),(x-76,y+h*.61),(x-71,y+h*.58),(x-153,337)],'76465a')
    path(right[14:]+[(x-44,337),(x+47,y+.56*h),(x+15,y+.59*h),(x+61,y+.41*h)],'354564')
    path(left[39:]+[top,(x-9,y+.14*h),(x+10,y+.28*h),(x-40,y+.55*h),(x-12,y+.31*h),(x-61,y+.45*h),(x-45,y+.32*h),(x-89,y+.48*h)],'ffcf97')
    path(right[:25]+[(x+78,y+.47*h),(x+31,y+.24*h),(x+46,y+.40*h),(x+5,y+.18*h),(x+10,y+.28*h),(x-9,y+.14*h)],'8794a9')
    out.append(f'<circle cx="{x}" cy="{y-11}" r="4" fill="#ffeca7"><animate attributeName="opacity" values="1;.35;1" dur="3s" repeatCount="indefinite"/></circle>')
for j,col in enumerate(['1a3348','10273a']):
    pts=[(x,316+15*math.sin(x/84+j*2)+j*22) for x in range(0,1201,4)]
    path(pts+[(1200,460),(0,460)],col)
    for x,y in pts:
        h=random.randint(6,31)
        path([(x-5,y+2),(x-2,y-h*.34),(x-4,y-h*.34),(x,y-h),(x+4,y-h*.34),(x+2,y-h*.34),(x+5,y+2)],col)
for i,(m,c,a) in enumerate(data[-4:]):
    x=150+i*300
    out.append(f'<g text-anchor="middle"><text x="{x}" y="387" fill="#fff0d5" font-size="27" font-weight="600">{m} 月 · {c} 次提交</text><text x="{x}" y="426" fill="#91d6cb" font-size="23">新增 {a} 行</text></g>')
out.append('</g></svg>')
Path(__file__).with_name('peaks.svg').write_text('\n'.join(out),'utf8')
