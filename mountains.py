"""Render the last twelve calendar months. Run with gh authenticated."""
import json, subprocess, random, math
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


collect()
print(stats)
data = [(int(k[-2:]), count, f'{lines:,}') for k,(count,lines) in stats.items()]
random.seed(12)
out=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 498" width="1200" height="498">
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#163552"/><stop offset=".41" stop-color="#be8186"/><stop offset=".68" stop-color="#ffc88a"/></linearGradient>
<clipPath id="frame"><rect width="1200" height="498" rx="24"/></clipPath></defs>
<g clip-path="url(#frame)" font-family="Segoe UI,Microsoft YaHei,sans-serif">
<rect width="1200" height="498" fill="url(#sky)"/>''']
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
for i in sorted(range(12),key=lambda i:-data[i][1]):
    m,c,a=data[i]
    x=148+91*i;h=266*(c/max(1,max(v for _,v,_ in data)))**.65;y=332-h
    if not c:continue
    scale = .38 + .23*h/266
    out.append(f'<g transform="translate({x},0) scale({scale},1) translate({-x},0)">')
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
    out.append('</g>')
    out.append(f'<circle cx="{x}"  cy="{y-11}" r="4" fill="#ffeca7"><animate attributeName="opacity" values="1;.35;1" dur="3s" repeatCount="indefinite"/></circle>')
for j,col in enumerate(['1a3348','10273a']):
    pts=[(x,316+15*math.sin(x/84+j*2)+j*22) for x in range(0,1201,4)]
    path(pts+[(1200,498),(0,498)],col)
    for x,y in pts:
        h=random.randint(6,31)
        path([(x-5,y+2),(x-2,y-h*.34),(x-4,y-h*.34),(x,y-h),(x+4,y-h*.34),(x+2,y-h*.34),(x+5,y+2)],col)
out.append(f'<text x="36" y="51" fill="#fff3db" font-size="25" font-weight="600">{keys[0].replace("-", ".")}  —  {keys[-1].replace("-", ".")}</text>')
out.append('<g font-size="21" fill="#e9f5fa"><text x="24" y="390">月份</text><text x="24" y="432" fill="#ffcf97">提交</text><text x="24" y="472" fill="#91d6cb">新增行</text></g>')
for i,(m,c,a) in enumerate(data):
    x=148+i*91
    size=min(21,round(134/len(a)))
    out.append(f'<g text-anchor="middle"><title>{keys[i]} · {c} 次提交 · 新增 {a} 行</title><text x="{x}" y="390" fill="#fff0d5" font-size="22">{m}月</text><text x="{x}" y="432" fill="#ffcf97" font-size="25" font-weight="600">{c}</text><text x="{x}" y="472" fill="#91d6cb" font-size="{size}">{a}</text></g>')
out.append('</g></svg>')
def birds(ink):
    up = "M-23 -8 Q-11 -11 0 0 Q9 -12 22 -10 Q9 -7 0 4 Q-11 -6 -23 -8Z"
    mid = "M-23 -2 Q-12 -5 0 0 Q9 -6 22 -4 Q9 -2 0 4 Q-10 -1 -23 -2Z"
    down = "M-19 8 Q-11 -1 0 0 Q12 -2 18 6 Q9 2 0 4 Q-9 2 -19 8Z"
    flock=[f'<g fill="{ink}"><animateTransform attributeName="transform" type="translate" values="-70 101;295 121;660 72;1025 95;1390 61" dur="28s" begin="-13s" repeatCount="indefinite"/>']
    for k,(x,y,z) in enumerate([(0,0,1),(-54,-20,.73),(-77,17,.62),(-103,-27,.50),(-125,7,.43)]):
        flock.append(f"""<g transform="translate({x} {y}) scale({z})"><g>
        <animateTransform attributeName="transform" type="translate" values="0 0;0 -6;0 0;0 5;0 0" dur="{4+k*.35}s" begin="-{k*.72}s" repeatCount="indefinite"/>
        <path d="{up}"><animate attributeName="d" values="{up};{mid};{down};{mid};{up};{up}" keyTimes="0;.11;.23;.36;.53;1" dur="{2.3-k*.16}s" begin="-{.4*k}s" repeatCount="indefinite"/></path></g></g>""")
    return ''.join(flock)+'</g>'

def atmosphere(day, banner=False):
    layers=[]
    if not day:
        coords = [(365,43,5),(485,66,7),(682,32,6),(789,83,4),(973,35,6),(1100,66,5),(582,102,4)] if banner else [(100,104,6),(279,63,5),(392,31,6),(610,97,5),(764,42,7),(1015,69,5),(1127,32,6)]
        for i,(x,y,r) in enumerate(coords):
            layers.append(f"""<g transform="translate({x} {y})" fill="#fff3cf">
            <animate attributeName="opacity" values=".23;.48;1;.47;.23" keyTimes="0;.33;.46;.62;1" dur="{4.4+i*.41}s" begin="-{i*1.73+.7}s" repeatCount="indefinite"/>
            <circle r="{r*1.35}" opacity=".09"/>
            <path transform="scale({r/10})" d="M0 -11Q1 -1 8 0Q1 1 0 11Q-1 1 -8 0Q-1 -1 0 -11Z"/></g>""")
    tints=('#fffef3','#fff9e1') if day else ('#dfdefe','#ffc9bd')
    shapes=['M0 0Q9 -9 37 -9Q48 -24 65 -19C76 -43 120 -46 133 -20Q156 -26 172 -9Q206 -9 222 0Z',
            'M0 0Q18 -6 46 -6Q60 -20 86 -15C103 -35 141 -28 147 -12Q166 -15 183 -5Q217 -5 239 0Z']
    if banner:
        layers.append('<defs><linearGradient id="veil"><stop offset=".31" stop-color="black"/><stop offset=".4" stop-color="white"/></linearGradient><mask id="air"><rect width="1200" height="250" fill="url(#veil)"/></mask></defs><g mask="url(#air)">')
    clouds=[(411,91,.77,0),(964,51,.82,0),(697,98,.56,1),(1150,83,.48,1),(50,55,.91,0)] if banner else [(14,146,1.03,0),(683,126,.77,0),(960,77,.89,0),(245,97,.51,1),(532,154,.84,1),(1066,141,1.06,1)]
    for i,(x,y,z,k) in enumerate(clouds):
        speed=(4.6 if k==0 else 2.6)*(1 if day else .79)
        duration=1500/speed
        alpha=(.82,.52)[k] if day else (.21,.14)[k]
        layers.append(f"""<g fill="{tints[k]}" opacity="{alpha}">
        <animateTransform attributeName="transform" type="translate" from="-275 {y}" to="1225 {y}" dur="{duration:.3f}s" begin="-{(275+x)/speed:.3f}s" repeatCount="indefinite"/>
        <path transform="scale({z} {z*(1 if day else .66)})" d="{shapes[k]}"/></g>""")
    if banner: layers.append('</g>')
    return ''.join(layers)

def sky(day):
    if day:
        return '<g fill="#ffae35"><circle cx="438" cy="166" r="103" opacity=".11"/><circle cx="438" cy="166" r="77" opacity=".23"/><circle cx="438" cy="166" r="56"/></g>'+atmosphere(True)
    stars=[]
    for i,star in enumerate(out[1:73]):
        if i%3==0:
            star=star[:-2]+f'><animate attributeName="opacity" values=".18;1;.18" dur="{3+i%5}s" begin="-{i%7*.63}s" repeatCount="indefinite"/></circle>'
        stars.append(star)
    return ''.join(stars)+out[73]+atmosphere(False)

for day in (True,False):
    base=out[0]+sky(day)+birds('#1b5056' if day else '#fff2d4')+'\n'.join(out[74:])
    if day:
        for old,new in zip('163552 be8186 ffc88a b47279 915e71 654d6a 223754 bb6b60 76465a 354564 8794a9 1a3348 10273a fff3db ffeca7'.split(),
                           'a8e2ef dbf0d9 fff2c5 9dbfb4 79a99e 528b86 20535c e5a35f a87348 387582 9ecfc8 255958 103f49 143f43 dc7420'.split()):
            base=base.replace('#'+old,'#'+new)
        base=base.replace('fill="#ffcf97" d=', 'fill="#fff5da" d=')
        start=base.index('<g font-size="21"')
        base=base[:start]+'<rect y="355" width="1200" height="143" fill="#eff8f3"/>'+base[start:].replace('#ffcf97','#a14613').replace('#91d6cb','#14675f').replace('#fff0d5','#20464b').replace('#e9f5fa','#20464b')
    Path(__file__).with_name('peaks-day.svg' if day else 'peaks.svg').write_text(base,'utf8')
