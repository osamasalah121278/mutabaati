# Builds data.json: a week of episodes plus posters, so the site opens with its schedule ready.
import json,time,datetime as D,re,html,urllib.request as U
def J(u,b=None):
    for t in range(4):
        try:
            q=U.Request(u,data=json.dumps(b).encode() if b else None,headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'mutabaati'})
            return json.load(U.urlopen(q,timeout=30))
        except Exception as e:
            err=e;time.sleep(int(getattr(e,'headers',None) and e.headers.get('Retry-After') or 4))
    raise err
F='idMal format status episodes averageScore popularity genres description title{romaji english} startDate{year} coverImage{extraLarge} nextAiringEpisode{episode airingAt}'
AL=lambda q,v:J('https://graphql.anilist.co',{'query':q,'variables':v})['data']['Page']
def brief(s):
    s=html.unescape(re.sub(r'<[^>]+>',' ',s or ''));s=re.sub(r'\(Source:[^)]*\)|\[Written by[^\]]*\]','',s);s=re.sub(r'\s+',' ',s).strip()
    if len(s)<470:return s
    s=s[:470];i=s.rfind('. ');return s[:i+1] if i>120 else s+'…'
page=open('index.html').read();data=lambda i:json.loads(re.search(r'id="%s">(.*?)</script>'%i,page,re.S)[1])
seeds=data('d-seeds');cat=[a['id'] for m in data('d-months') for a in m['items']]
live={};sched=[];now=time.time()
KSA=D.timezone(D.timedelta(hours=3));t0=int(D.datetime.now(KSA).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
def keep(m):
    n=m.get('nextAiringEpisode') or {};live['m%d'%m['idMal']]=dict(poster=m['coverImage']['extraLarge'],eps=m['episodes'],score=m['averageScore']/10 if m['averageScore'] else None,genres=m['genres'],ep=n.get('episode'),at=(n.get('airingAt') or 0)*1000)
def al(m):
    t=m['title'];return dict(id='m%d'%m['idMal'],mal=m['idMal'],kind='anime',type='Movie' if m['format']=='MOVIE' else 'TV',name=t['english'] or t['romaji'],alt=t['romaji'] if t['english'] else '',year=(m['startDate'] or {}).get('year') or '',eps=m['episodes'],poster=m['coverImage']['extraLarge'],genres=m['genres'],score=m['averageScore']/10 if m['averageScore'] else None,members=m['popularity'],ov=brief(m['description']))
p=1
while p<12:
    q=AL('query($a:Int,$b:Int,$p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} airingSchedules(airingAt_greater:$a,airingAt_lesser:$b,sort:TIME){episode airingAt media{'+F+'}}}}',dict(a=t0-1,b=t0+8*86400,p=p))
    for s in q['airingSchedules']:
        m=s['media']
        if not m or not m['idMal'] or 'Hentai' in m['genres']:continue
        keep(m)
        if m['popularity']>=5000 or m['idMal'] in cat:sched.append(dict(at=s['airingAt']*1000,ep=s['episode'],a=al(m)))
    if not q['pageInfo']['hasNextPage']:break
    p+=1;time.sleep(2.2)
for i in range(0,len(cat),50):
    time.sleep(2.2)
    for m in AL('query($i:[Int]){Page(perPage:50){media(idMal_in:$i,type:ANIME){'+F+'}}}',dict(i=cat[i:i+50]))['media']:keep(m)
def sid(w):
    im=(w.get('image') or {}).get('original');return next((x['id'] for x in seeds if x.get('mz')==w['id'] or (x['id'][0]=='z' and x['poster']==im)),'z%d'%w['id'])
def tv(w):
    l=w['language'];return dict(id=sid(w),mz=w['id'],kind={'Turkish':'turkish','Arabic':'arabic','Korean':'korean'}.get(l) or ('anime' if l=='Japanese' and w['type']=='Animation' else 'series'),name=w['name'],year=(w['premiered'] or '')[:4],poster=w['image']['original'],run=w['status']=='Running',ov=brief(w['summary']),genres=w['genres'],score=(w.get('rating') or {}).get('average'))
for c in('TR','US'):
    for d in range(-1,8):
        for s in J(f"https://api.tvmaze.com/schedule?country={c}&date={(D.datetime.now(KSA)+D.timedelta(days=d)).date()}"):
            w=s['show']
            if not s.get('airstamp') or not w.get('image') or w['type']!='Scripted' or (c=='US' and w['weight']<92):continue
            at=int(D.datetime.fromisoformat(s['airstamp']).timestamp()*1000)
            if at<t0*1000:continue
            lab=f"موسم {s['season']} حلقة {s['number']}" if s['number'] else 'حلقة خاصة';a=tv(w);sched.append(dict(at=at,ep=s['number'] or '',lab=lab,a=a))
            if at>now*1000 and not live.get(a['id'],{}).get('at',0)>now*1000:live[a['id']]=dict(at=at,ep=None,lab=lab,run=True)
        time.sleep(.6)
assert len(sched)>20
json.dump(dict(at=int(now*1000),live=live,sched=sorted(sched,key=lambda s:s['at'])),open('data.json','w'),ensure_ascii=False,separators=(',',':'));print(len(sched),len(live))
