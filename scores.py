# Keeps scores.json: MyAnimeList id -> [score, people who have it on their list]. Reads a few public MyAnimeList pages per run,
# slowly, and only pages that its robots.txt leaves open to programs.
import json,re,time,datetime as D,urllib.request as U,urllib.robotparser as R
UA='mutabaati-personal-list/1.0 (+https://github.com/osamasalah121278/mutabaati)';B='https://myanimelist.net'
def get(u):
    with U.urlopen(U.Request(u,headers={'User-Agent':UA,'Accept-Language':'en'}),timeout=40) as r:return r.read().decode('utf-8','replace')
try:old=json.load(U.urlopen('https://raw.githubusercontent.com/osamasalah121278/mutabaati/data/scores.json',timeout=30))
except Exception:old={}
s=old.get('s',{});page=old.get('page',0);log=[];hist=old.get('hist',{});day=D.date.today().toordinal();seen=set()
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
                if i:s[i[1]]=[float(v[1]) if v else 0,int(m[1]) if m else 0];k+=1;seen.add(i[1])
        else:
            for b in h.split('class="ranking-list"')[1:]:
                i=re.search(r'/anime/(\d+)/',b);v=re.search(r'score-label[^>]*>\s*([\d.]+)',b);m=re.search(r'([\d,]+) members',b)
                if i and v:s[i[1]]=[float(v[1]),int(m[1].replace(',','')) if m else 0];k+=1
            page+=1
        log.append(f'{k} {u[len(B):]}')
except Exception as e:log.append(repr(e))
# IMDb rating and number of votes for the series listed in from-claude.js, from IMDb's own non-commercial daily dataset
im=old.get('i',{});imday=old.get('iday',0);want=set(re.findall(r'"imdb": ?"(tt\d+)"',open('from-claude.js',encoding='utf-8').read()))
if want and(imday!=day or want-set(im)):
    try:
        import gzip
        with U.urlopen(U.Request('https://datasets.imdbws.com/title.ratings.tsv.gz',headers={'User-Agent':UA}),timeout=90) as f:
            new={}
            for l in gzip.open(f,'rt'):
                t,a,b=l.rstrip().split('\t')
                if t in want:new[t]=[float(a),int(b)]
        im=new;imday=day;log.append(f'{len(im)} imdb')
    except Exception as e:log.append('imdb '+repr(e))
# how much each title of this season grew lately
for i in seen:
    H=hist.setdefault(i,[])
    if s[i][1] and(not H or H[-1][0]!=day):H.append([day,s[i][1]])
hist={i:[x for x in H if x[0]>=day-7] for i,H in hist.items()};hist={i:H for i,H in hist.items() if H}
g={i:[s[i][1]-H[0][1],day-H[0][0]] for i,H in hist.items() if day>H[0][0] and s[i][1]>H[0][1]}
json.dump(dict(i=im,iday=imday,g=g,hist=hist,at=int(time.time()*1000),page=page%100,log=log[-45:],s=s),open('scores.json','w'),separators=(',',':'));print(len(s),*log[:8],sep='\n')
