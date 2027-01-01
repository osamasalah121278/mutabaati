# Builds data.json: this week's episode times, keyed by title id.
import json,time,datetime as D,urllib.request as U
def J(u,b=None):
    for t in range(4):
        try:
            q=U.Request(u,data=json.dumps(b).encode() if b else None,headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'mutabaati'})
            return json.load(U.urlopen(q,timeout=30))
        except Exception as e:
            err=e;time.sleep(int(getattr(e,'headers',None) and e.headers.get('Retry-After') or 4))
    raise err
AL=lambda q,v:J('https://graphql.anilist.co',{'query':q,'variables':v})['data']['Page']
sched=[];now=time.time()
KSA=D.timezone(D.timedelta(hours=3));t0=int(D.datetime.now(KSA).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
p=1
while p<14:
    q=AL('query($a:Int,$b:Int,$p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} airingSchedules(airingAt_greater:$a,airingAt_lesser:$b,sort:TIME){episode airingAt media{idMal}}}}',dict(a=t0-1,b=t0+8*86400,p=p))
    sched+=[['m%d'%s['media']['idMal'],s['airingAt'],s['episode']] for s in q['airingSchedules'] if s['media'] and s['media']['idMal']]
    if not q['pageInfo']['hasNextPage']:break
    p+=1;time.sleep(2.2)
for path in('schedule?country=TR&','schedule?country=US&','schedule/web?'):
    for d in range(-1,8):
        for s in J(f"https://api.tvmaze.com/{path}date={(D.datetime.now(KSA)+D.timedelta(days=d)).date()}"):
            w=s.get('show') or s['_embedded']['show']
            if w['type'] not in('Scripted','Animation','Documentary') or not s.get('airstamp') or not s['number']:continue
            at=int(D.datetime.fromisoformat(s['airstamp']).timestamp())
            if at>=t0:sched.append(['z%d'%w['id'],at,s['number'],f"موسم {s['season']} حلقة {s['number']}"])
        time.sleep(.6)
G='idMal format episodes popularity genres title{romaji english} startDate{day} coverImage{extraLarge}'
months=[];n0=D.datetime.now(KSA).date().replace(day=1)
for d in(n0,(n0+D.timedelta(days=32)).replace(day=1)):
    f=d.year*100+d.month;items=[];p=1
    while p<6:
        time.sleep(2.2);q=AL('query($a:FuzzyDateInt,$b:FuzzyDateInt,$p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} media(type:ANIME,isAdult:false,format_not:MUSIC,startDate_greater:$a,startDate_lesser:$b,sort:POPULARITY_DESC){'+G+'}}}',dict(a=f*100,b=f*100+32,p=p))
        for m in q['media']:
            if not m['idMal'] or not m['startDate']['day'] or 'Hentai' in m['genres']:continue
            t=m['title'];items.append(dict(id=m['idMal'],name=t['english'] or t['romaji'],alt=t['romaji'] if t['english'] else '',date=f"{d.year}-{d.month:02}-{m['startDate']['day']:02}",eps=m['episodes'],members=m['popularity'],genres=m['genres'],type={'MOVIE':'Movie','SPECIAL':'Special','OVA':'OVA','ONA':'ONA'}.get(m['format'],'TV'),poster=m['coverImage']['extraLarge']))
        if not q['pageInfo']['hasNextPage']:break
        p+=1
    if items:months.append(dict(month=f"{d.year}-{d.month:02}",items=items))
# posters for hand-listed titles whose first day falls in another month on AniList
for c in json.load(open('months.json')):
    auto=next((m for m in months if m['month']==c['month']),None)
    if not auto:continue
    have={x['id'] for x in auto['items']};miss=[x['id'] for x in c['items'] if x['id'] not in have]
    for i in range(0,len(miss),50):
        time.sleep(2.2)
        for m in AL('query($i:[Int]){Page(perPage:50){media(idMal_in:$i,type:ANIME){idMal coverImage{extraLarge}}}}',dict(i=miss[i:i+50]))['media']:
            x=next(x for x in c['items'] if x['id']==m['idMal']);auto['items'].append({**x,'poster':m['coverImage']['extraLarge']})
assert len(sched)>50
json.dump(dict(v=2,at=int(now*1000),months=months,sched=sorted(sched,key=lambda s:s[1])),open('data.json','w'),ensure_ascii=False,separators=(',',':'));print(len(sched))
