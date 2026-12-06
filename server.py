import os,json,secrets,random,hmac,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from datetime import date
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('EVENT_DB',str(ROOT/'event.json')))
PIN=os.environ.get('BROADSTONE_ADMIN_PIN') or secrets.token_urlsafe(12)
LOCK=threading.RLock()
AWARDS=['team','individual','bird','eagle','back','helper','comeback','streak','zero','spoon','drive','pin','mystery','secret']
def fresh():return dict(name='Broadstone Christmas Turkey Trot',date='',max=32,registration=False,gps_enabled=False,players=[],groups=[],group_names=[],scores={},measure={},tees=[],published=False,final=False,reveal=False,awards=AWARDS[:],version=secrets.token_hex(8),pairs=[],mystery=random.randrange(18),codes=[])
S=json.loads(DB.read_text()) if DB.exists() else fresh()
S.setdefault('group_names', ['']*len(S['groups']))
S.setdefault('gps_enabled', False)
def persist():
 DB.parent.mkdir(parents=True,exist_ok=True); t=DB.with_suffix('.tmp');t.write_text(json.dumps(S));t.replace(DB)
def public(admin=False):
 v={k:x for k,x in S.items() if k not in ['codes','pairs','mystery','players']};v['players']=S['players'] if admin else [p for p in S['players'] if p['approved']];v['registered']=len(S['players']);
 if not S['published'] and not admin:v.update(groups=[],group_names=[],scores={},tees=[],measure={})
 if S['reveal'] or S['final'] or admin:v.update(pairs=S['pairs'],mystery=S['mystery'])
 if admin:v['codes']=S['codes']
 return v
def require(ok,msg):
 if not ok:raise ValueError(msg)
def player(v):
 n=v.get('name','');h=v.get('hcp');require(isinstance(n,str) and 0<len(n.strip())<=80 and type(h) is int and -18<=h<=54,'Enter a name and final playing handicap (-18 to 54).');return n.strip(),h
def authorized(v):return isinstance(v.get('pin'),str) and hmac.compare_digest(v['pin'],PIN)
def groupauth(v,g):return authorized(v) or (isinstance(v.get('pin'),str) and hmac.compare_digest(v['pin'],S['codes'][g]))
def setupdraw(mode):
 a=[dict(id=p['id'],name=p['name'],hcp=p['hcp']) for p in S['players'] if p['approved']];require(len(a)>=4 and len(a)%4==0,'Approve a multiple of four players before drawing.');random.shuffle(a);n=len(a)//4;groups=[[] for _ in range(n)]
 if mode=='balanced':a.sort(key=lambda p:p['hcp'])
 for i,p in enumerate(a):
  r,j=divmod(i,n);groups[n-1-j if mode=='balanced' and r%2 else j].append(p)
 S.update(groups=groups,group_names=['']*n,scores={p['id']:[None]*18 for p in a},measure={},tees=['']*n,codes=[secrets.token_urlsafe(18) for _ in groups],published=False,final=False,reveal=False,registration=False,version=secrets.token_hex(8),mystery=random.randrange(18));pairs()
def pairs():
 groups=[x[:] for x in S['groups']];random.shuffle(groups)
 for x in groups:random.shuffle(x)
 a=[p['id'] for g in groups for p in g];n=len(a)//2;S['pairs']=[[a[i],a[i+n]] for i in range(n)] if len(groups)>1 else []
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def send(self,o,status=200):
  b=json.dumps(o).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  with LOCK:
   if self.path.split('?')[0]=='/api/state':self.send(public());return
   if self.path.split('?')[0] not in ['/','/index.html']:self.send({'error':'Not found'},404);return
   b=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Referrer-Policy','no-referrer');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'));require(0<n<=300000,'Invalid request');v=json.loads(self.rfile.read(n));require(isinstance(v,dict),'Invalid request')
   op=self.path.removeprefix('/api/')
   with LOCK:
    if op=='register':
     require(S['registration'] and not S['groups'],'Registration is closed.');require(len(S['players'])<S['max'],'Competition is full.');n,h=player(v);require(not any(p['name'].casefold()==n.casefold() for p in S['players']),'Name already registered. Contact the organiser.');S['players'].append(dict(id=secrets.token_hex(6),name=n,hcp=h,approved=False));persist();self.send(public());return
    if op in ['score','measure']:
     g=v.get('group');require(type(g) is int and 0<=g<len(S['groups']),'Invalid group');require(groupauth(v,g),'Incorrect scoring PIN');require(S['published'] and (not S['final'] or authorized(v)),'Scoring is not open.');require(v.get('version')==S['version'],'Draw changed. Refresh.');
     if op=='score':
      h=v.get('hole');a=v.get('values');require(type(h) is int and 0<=h<18 and isinstance(a,list) and len(a)==4 and all(x=='X' or type(x) is int and 1<=x<=30 for x in a),'Enter all four scores.');
      for p,x in zip(S['groups'][g],a):S['scores'][p['id']][h]=x
     else:
      kind=v.get('kind');require(kind in ['drive','pin'],'Invalid contest');
      if v.get('gps') is True:require(S['gps_enabled'] and kind=='drive' and 'drive' in S['awards'],'GPS drive measurement is disabled.');
      pid=v.get('player');require(pid in [p['id'] for p in S['groups'][g]],'Invalid player');x=v.get('value');require(x is None or type(x) in (float,int) and 0<=x<=(500 if kind=='drive' else 183) and (kind!='drive' or x>0),'Invalid distance');S['measure'].setdefault(pid,{})[kind]=x
     persist();self.send(public(authorized(v)));return
    if not authorized(v):self.send({'error':'Incorrect admin PIN'},403);return
    if op=='admin':self.send(public(True));return
    if op=='settings':
     n=v.get('name');d=v.get('date');m=v.get('max');a=v.get('awards');require(isinstance(n,str) and 0<len(n)<=100 and isinstance(d,str) and len(d)<=10 and type(m) is int and max(4,len(S['players']))<=m<=160 and isinstance(a,list) and all(x in AWARDS for x in a),'Invalid settings');S.update(name=n,date=d,max=m,awards=list(dict.fromkeys(a)),registration=bool(v.get('registration')) and not S['groups'])
    elif op=='gps_settings':
     require(type(v.get('enabled')) is bool,'Invalid GPS setting');S['gps_enabled']=v['enabled']
    elif op=='add':
     require(not S['groups'],'Clear the draw before editing registrations.');require(len(S['players'])<S['max'],'Competition full');n,h=player(v);require(not any(p['name'].casefold()==n.casefold() for p in S['players']),'Name already registered');S['players'].append(dict(id=secrets.token_hex(6),name=n,hcp=h,approved=True))
    elif op=='edit':
     require(not S['groups'],'Clear the draw before editing registrations.');p=next((p for p in S['players'] if p['id']==v.get('id')),None);require(p is not None,'Player not found');
     if v.get('remove'):S['players'].remove(p)
     else:
      n,h=player(v);require(not any(q is not p and q['name'].casefold()==n.casefold() for q in S['players']),'Name already registered');p.update(name=n,hcp=h,approved=bool(v.get('approved')))
    elif op=='draw':require(not S['groups'],'Clear existing draw first.');setupdraw(v.get('mode'))
    elif op=='clear':S.update(groups=[],group_names=[],scores={},measure={},tees=[],codes=[],published=False,final=False,reveal=False,pairs=[],version=secrets.token_hex(8))
    elif op=='swap':
     require(not S['published'] and S['groups'],'Draw must be unpublished');a,b=v.get('a'),v.get('b');loc={p['id']:(i,j) for i,g in enumerate(S['groups']) for j,p in enumerate(g)};require(a in loc and b in loc,'Invalid players');i,j=loc[a];k,l=loc[b];S['groups'][i][j],S['groups'][k][l]=S['groups'][k][l],S['groups'][i][j];pairs()
    elif op=='group_names':
     a=v.get('names');require(v.get('version')==S['version'],'Draw changed. Refresh.');require(S['groups'] and isinstance(a,list) and len(a)==len(S['groups']) and all(isinstance(x,str) and len(x.strip())<=60 for x in a),'Invalid group names');t=v.get('tees');
     if not S['published'] and t is not None:
      require(isinstance(t,list) and len(t)==len(S['groups']) and all(isinstance(x,str) and len(x)<=20 for x in t),'Invalid tee times');S['tees']=t
     S['group_names']=[x.strip() for x in a]
    elif op=='publish':
     t=v.get('tees');require(S['groups'] and not S['published'] and isinstance(t,list) and len(t)==len(S['groups']) and all(isinstance(x,str) and len(x)<=20 for x in t),'Invalid tee times or already published');a=v.get('names',S['group_names']);require(isinstance(a,list) and len(a)==len(S['groups']) and all(isinstance(x,str) and len(x.strip())<=60 for x in a),'Invalid group names');S.update(tees=t,group_names=[x.strip() for x in a],published=True,registration=False)
    elif op=='reveal':require(S['published'],'Publish draw first');S['reveal']=True
    elif op=='final':
     require(S['published'] and all(all(x is not None for x in a) for a in S['scores'].values()),'All 18 holes must be entered before finalising');S.update(final=True,reveal=True)
    elif op=='reopen':S['final']=False
    elif op=='reset':S.clear();S.update(fresh())
    else:raise ValueError('Unknown action')
    persist();self.send(public(True))
  except (ValueError,TypeError,KeyError,AttributeError) as e:self.send({'error':str(e) or 'Invalid request'},400)
if __name__=='__main__':
 port=int(os.environ.get('PORT','8000'));print(f'Admin PIN: {PIN}\nOpen http://localhost:{port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),H).serve_forever()
