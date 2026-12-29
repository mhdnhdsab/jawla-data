"""Adds new days to daily.json with spoken audio.
usage: <engine>/tts/bin/python tools/daily.py <engine folder> <new.json>   (add --check to only check the text)"""
import sys,os,re,json,subprocess,datetime,hashlib
E,F=sys.argv[1],sys.argv[2];ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
known=set(open(ROOT+'/tools/known.txt').read().split());J=ROOT+'/daily.json'
old=json.load(open(J,encoding='utf-8')) if os.path.exists(J) else {'days':[]}
clean=lambda w:re.sub(r"[^a-z0-9'-]",'',w.lower().replace('’',"'")).strip("'-")
AR=re.compile('[\u0600-\u06ff]');bad=[];src=json.load(open(F,encoding='utf-8'));new=src.get('days',[]);pods=src.get('pods',[])
have={d['on'] for d in old['days']};titles={d['en'].lower() for d in old['days']}
for d in new:
    n=d.get('on','?');say=lambda m:bad.append(f'{n}: {m}')
    try:datetime.date.fromisoformat(n)
    except ValueError:say('bad date')
    if n in have:say('date already used')
    if d['en'].lower() in titles:say('title already used')
    if not 6<=len(d['S'])<=10:say('story needs 6-10 sentences')
    for s in d['S']:
        if AR.search(s['en']) or not AR.search(s['ar']):say('languages mixed: '+s['en'][:40])
        if not 4<=len(s['en'].split())<=26:say('sentence length: '+s['en'][:40])
        if re.search(r'\d',s['en']):say('write numbers in words: '+s['en'][:40])
    ws={clean(w) for s in d['S'] for w in s['en'].split()}-{''}
    miss=sorted(w for w in ws if w not in known and w not in d.get('g',{}))
    if miss:say('no Arabic meaning in "g" for: '+', '.join(miss))
    if not 3<=len(d['w'])<=5 or not all(AR.search(w['ar']) for w in d['w']):say('needs 3-5 words')
    if not(d['q']['en'] and AR.search(d['q']['ar'])):say('question')
    r=d['wr'];k=len(r['m'].split())
    if not r['n'][0]<=k<=r['n'][1]:say(f"model text has {k} words, wanted {r['n']}")
    for x in r['ks']:
        if x.lower() not in r['m'].lower():say('phrase not in model text: '+x)
for p in pods:
    n='pod '+p.get('on','?');say=lambda m:bad.append(f'{n}: {m}')
    try:datetime.date.fromisoformat(p['on'])
    except ValueError:say('bad date')
    if p['on'] in {x['on'] for x in old.get('pods',[])}:say('date already used')
    if p['en'].lower() in {x['en'].lower() for x in old.get('pods',[])}:say('title already used')
    if not AR.search(p['t']) or not AR.search(p['d']):say('t and d are Arabic')
    if not 16<=len(p['L'])<=30:say('episode needs 16-30 lines')
    for l in p['L']:
        if l['w'] not in ('H','M'):say('speaker is H or M')
        if AR.search(l['en']) or not AR.search(l['ar']):say('languages mixed: '+l['en'][:40])
        if not 2<=len(l['en'].split())<=36:say('line length: '+l['en'][:40])
        if re.search(r'\d',l['en']):say('write numbers in words: '+l['en'][:40])
    miss=sorted({clean(w) for l in p['L'] for w in l['en'].split()}-{''}-known-set(p.get('g',{})))
    if miss:say('no Arabic meaning in "g" for: '+', '.join(miss))
if bad:print('\n'.join(bad));sys.exit(1)
print('text ok:',len(new),'days',len(pods),'podcast')
if '--check' in sys.argv:sys.exit()
import numpy as np,torch,warnings;torch.set_num_threads(int(os.environ.get('THREADS','4')));warnings.filterwarnings('ignore')
if not hasattr(torch.jit,'script'):torch.jit.script=lambda f=None,*a,**k:f if f is not None else (lambda g:g)
from kokoro import KModel,KPipeline
R='hexgrad/Kokoro-82M';m=KModel(repo_id=R,config=E+'/config.json',model=E+'/kokoro-v1_0.pth').eval();P={c:KPipeline(lang_code=c,repo_id=R,model=m) for c in 'ab'}
VO=['af_heart','bm_george','af_bella','am_michael','bf_emma'];os.makedirs(ROOT+'/a',exist_ok=True)
def speak(t,v,out):
    au=[];ws=[];off=0;cur='';st=None;vec=torch.load(f'{E}/voices/{v}.pt',weights_only=True)
    with torch.no_grad():
        for r in P[v[0]](t,voice=vec,speed=1.0):
            if r.audio is None:continue
            a=r.audio.numpy()
            for q in r.tokens or []:
                if st is None and q.start_ts is not None:st=off+q.start_ts
                cur+=q.text
                if q.whitespace:ws.append((cur,st));cur='';st=None
            if cur:ws.append((cur,st));cur='';st=None
            au.append(a);off+=len(a)/24000
    a=np.concatenate(au);on=np.where(np.abs(a)>.008)[0];h=max(0,on[0]-1200);a=a[h:min(len(a),on[-1]+3600)];h/=24000
    a=np.clip(a*min(.075/max(np.sqrt((a**2).mean()),1e-4),.95/np.abs(a).max()),-1,1);f=480;a[:f]*=np.linspace(0,1,f);a[-f:]*=np.linspace(1,0,f)
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','24000','-ac','1','-i','-','-c:a','libopus','-b:a','32k','-application','voip','-f','ogg',out],input=a.astype('float32').tobytes(),check=True)
    good=len(ws)==len(t.split()) and all(x[1] is not None for x in ws)
    return [round(len(a)/240)]+([max(0,round((x[1]-h)*100)) for x in ws] if good else [])
for d in new:
    v=VO[datetime.date.fromisoformat(d['on']).toordinal()%5]
    for i,s in enumerate(d['S']):
        s['a']=f"{d['on']}-{i}-{hashlib.sha1((v+s['en']).encode()).hexdigest()[:6]}.ogg";s['m']=speak(s['en'],v,ROOT+'/a/'+s['a'])
    print(d['on'],d['en'],v,round(sum(s['m'][0] for s in d['S'])/100),'s',flush=True)
for p in pods:
    for i,l in enumerate(p['L']):
        v={'H':'af_bella','M':'am_michael'}[l['w']];l['a']=f"p{p['on']}-{i}-{hashlib.sha1((v+l['en']).encode()).hexdigest()[:6]}.ogg";l['m']=speak(l['en'],v,ROOT+'/a/'+l['a'])
    print('podcast',p['on'],p['en'],round(sum(l['m'][0] for l in p['L'])/100),'s',flush=True)
pods=sorted(old.get('pods',[])+pods,key=lambda p:p['on'])[-3:]
days=sorted(old['days']+new,key=lambda d:d['on'])
lim=(datetime.date.today()-datetime.timedelta(days=5)).isoformat();days=[d for d in days if d['on']>=lim][-14:]
json.dump({'days':days,'pods':pods},open(J,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
use={s['a'] for d in days for s in d['S']}|{l['a'] for p in pods for l in p['L']}
for f in os.listdir(ROOT+'/a'):
    if f.endswith('.ogg') and f not in use:os.remove(ROOT+'/a/'+f)
print('days in file:',days[0]['on'],'to',days[-1]['on'])
