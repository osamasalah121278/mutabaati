# Keeps scores.json: MyAnimeList id -> [score, people who follow it]. Reads a few public MyAnimeList pages per run,
# slowly, and only pages that its robots.txt leaves open to programs.
import json,re,time,datetime as D,urllib.request as U,urllib.robotparser as R
UA='mutabaati-personal-list/1.0 (+https://github.com/osamasalah121278/mutabaati)';B='https://myanimelist.net'
def get(u):
    with U.urlopen(U.Request(u,headers={'User-Agent':UA,'Accept-Language':'en'}),timeout=40) as r:return r.read().decode('utf-8','replace')
try:old=json.load(U.urlopen('https://raw.githubusercontent.com/osamasalah121278/mutabaati/data/scores.json',timeout=30))
except Exception:old={}
s=old.get('s',{});page=old.get('page',0);log=[]
try:
    rb=R.RobotFileParser();rb.parse(get(B+'/robots.txt').splitlines())
    n=D.date.today();P=[f"{B}/anime/season/{d.year}/{['winter','spring','summer','fall'][(d.month-1)//3]}" for d in(n,n-D.timedelta(days=90))]
    first=not s;count=40 if first else 4
    P+=[f"{B}/topanime.php?type=bypopularity&limit={((page+i)%100)*50}" for i in range(count)]
    for u in P:
        if not rb.can_fetch(UA,u):log.append('not allowed '+u[len(B):]);continue
        time.sleep(4);h=get(u);k=0
        if 'season/' in u:
            for b in re.split(r'(?=<div[^>]+class="[^"]*js-anime-category-producer)',h)[1:]:
                i=re.search(r'/anime/(\d+)/',b);v=re.search(r'js-score"[^>]*>\s*([\d.]+)',b);m=re.search(r'js-members"[^>]*>\s*(\d+)',b)
                if i:s[i[1]]=[float(v[1]) if v else 0,int(m[1]) if m else 0];k+=1
        else:
            for b in h.split('class="ranking-list"')[1:]:
                i=re.search(r'/anime/(\d+)/',b);v=re.search(r'score-label[^>]*>\s*([\d.]+)',b);m=re.search(r'([\d,]+) members',b)
                if i and v:s[i[1]]=[float(v[1]),int(m[1].replace(',','')) if m else 0];k+=1
            page+=1
        log.append(f'{k} {u[len(B):]}')
except Exception as e:log.append(repr(e))
json.dump(dict(at=int(time.time()*1000),page=page%100,log=log[-45:],s=s),open('scores.json','w'),separators=(',',':'));print(len(s),*log[:8],sep='\n')
