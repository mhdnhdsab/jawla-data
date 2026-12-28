#!/usr/bin/env python3
"""python3 tools/merge.py new.json : checks today's file, merges it into update.json and prunes old entries."""
import hashlib,json,re,sys,datetime,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));F=os.path.join(R,'update.json')
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)));today=now.strftime('%Y-%m-%d')
key=lambda s:re.sub(r'[^a-z0-9\u0621-\u064a]','',str(s).lower())
C={'net','sec','smart','school','hotel','med','other'};K=set('tqspnkw')
new=json.load(open(sys.argv[1],encoding='utf-8'));assert new.get('jawla')=='update'
old=json.load(open(F,encoding='utf-8')) if os.path.exists(F) else {'companies':[],'cards':[],'closed':[]}
bad=[]
def company(c):
    if not isinstance(c,dict) or not str(c.get('n','')).strip():return None
    s=lambda k,m=200:str(c.get(k) or '').strip()[:m]
    url=lambda v:v if re.match(r'https?://',v or '') else ''
    o={'id':re.sub(r'[^\w-]','',s('id',60),flags=re.A) or 'x-'+key(s('n'))[:40],'n':s('n',90),'c':c.get('c') if c.get('c') in C else 'other','d':s('d',90),'z':s('z',20),'a':s('a'),
       't':s('t') if re.fullmatch(r'0\d{8,9}|9200\d{5}|800\d{7}',s('t')) else '','m':s('m') if re.fullmatch(r'05\d{8}',s('m')) else '','w':1 if c.get('w') else 0,
       'e':s('e') if re.fullmatch(r'[^\s@<>?&]+@[^\s@<>?&]+\.\w+',s('e')) else '','ej':bool(c.get('ej')),'s':url(s('s',600)),'l':'en' if c.get('l')=='en' else '','ad':None,'on':today}
    for k in('t','m','e','s'):
        if c.get(k) and not o[k]:bad.append((o['n'],k,c[k]))
    a=c.get('ad')
    if isinstance(a,dict) and (a.get('t') or a.get('u')):
        t=str(a.get('t') or '')
        if re.search(r'technician|(^|\s)(?<!دعم )فني(\s|$)',t,re.I):bad.append((o['n'],'technician',t));return None
        o['ad']={'t':t[:120],'u':url(str(a.get('u') or '')[:600]),'w':str(a.get('w') or '')[:120],'f':a.get('f') if a.get('f') in(1,2,3) else 3,'x':str(a.get('x') or '')[:240]}
    return o
M={key(c['n']):c for c in old['companies']};n=0
for r in new.get('companies',[]):
    c=company(r)
    if not c:continue
    k=key(c['n']);p=M.get(k)
    if p:c={**{x:(c[x] or p.get(x)) for x in c},'id':p['id'],'on':today}
    else:n+=1
    M[k]=c
T={key(c['t']):c for c in old['cards']};m=0
for c in new.get('cards',[]):
    if c.get('k') in K and str(c.get('t','')).strip() and str(c.get('a','')).strip() and key(c['t']) not in T:
        T[key(c['t'])]={'k':c['k'],'t':c['t'].strip()[:180],'a':c['a'].strip()[:1800],'u':c['u'] if re.match(r'https?://',str(c.get('u') or '')) else ''};m+=1
cut=(now-datetime.timedelta(days=60)).strftime('%Y-%m-%d')
cl={(c['id'],c['k']):c for c in old.get('closed',[])+[x for x in new.get('closed',[]) if isinstance(x,dict) and x.get('id') and x.get('k')]}
out={'jawla':'update','on':now.isoformat(timespec='seconds'),'app':old.get('app',23),'companies':[c for c in M.values() if c['on']>=cut][-1500:],'cards':list(T.values())[-400:],'closed':[{'id':c['id'],'k':c['k']} for c in cl.values()][-400:]}
D=lambda v:v if re.fullmatch(r'\d{4}-\d\d-\d\d',str(v or '')) else ''
W={key(x['t']):x for x in old.get('news',[])};w0=len(W)
for x in new.get('news',[]):
    if x.get('k') not in('fair','course') or not str(x.get('t','')).strip() or (x['k']=='fair' and not D(x.get('d'))):bad.append(('news',x));continue
    k=key(x['t']);W[k]={'id':W.get(k,{}).get('id') or 'n'+hashlib.sha1(k.encode()).hexdigest()[:10],'k':x['k'],'t':x['t'].strip()[:120],'x':str(x.get('x') or '')[:300],'d':D(x.get('d')),'e':D(x.get('e')),'p':str(x.get('p') or '')[:120],'u':x['u'] if re.match(r'https?://',str(x.get('u') or '')) else ''}
out['news']=[x for x in W.values() if (x['k']=='fair' and (x['e'] or x['d'])>=today) or (x['k']=='course' and (not x['d'] or x['d']>=today))]
H={key(x['t']):x for x in old.get('chal',[])}
for x in new.get('chal',[]):
    if all(str(x.get(k) or '').strip() for k in('t','s')) and isinstance(x.get('a'),list) and len(x['a'])>=3:H.setdefault(key(x['t']),{'on':datetime.date.today().isoformat(),'t':x['t'][:120],'v':str(x.get('v') or 'وسط')[:12],'s':x['s'][:600],'h':[str(y)[:200] for y in x.get('h',[])][:3],'a':[str(y)[:300] for y in x['a']][:8]})
    else:bad.append(('chal',x.get('t')))
out['chal']=list(H.values())[-60:];out['ask']=list(dict.fromkeys(old.get('ask',[])+[str(x).strip()[:200] for x in new.get('ask',[]) if str(x).strip()]))[-60:]
fa=[x for x in out['news'] if x['k']=='fair'];co=[x for x in out['news'] if x['k']=='course'][-25:];out['news']=fa+co
t=F+'.tmp';json.dump(out,open(t,'w',encoding='utf-8'),ensure_ascii=False,indent=0);json.load(open(t,encoding='utf-8'));os.replace(t,F)
print(f'new companies {n}, new cards {m}, total {len(out["companies"])}/{len(out["cards"])}, closed {len(out["closed"])}, fairs {len(fa)}, courses {len(co)}, challenges {len(out["chal"])}, questions {len(out["ask"])}, {os.path.getsize(F)//1024} KB');[print('dropped',b) for b in bad]
