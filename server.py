import os,json,secrets,random,hmac,threading,time
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from datetime import date
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('EVENT_DB',str(ROOT/'event.json')))
PIN=os.environ.get('BROADSTONE_ADMIN_PIN') or secrets.token_urlsafe(12)
LOCK=threading.RLock()
AWARDS=['team','individual','bird','eagle','back','helper','comeback','streak','zero','spoon','drive','pin','mystery','secret']
def fresh():return dict(name='Broadstone Christmas Turkey Trot',date='',max=32,registration=False,gps_enabled=False,map_sharing=False,players=[],groups=[],group_names=[],scores={},measure={},tees=[],published=False,final=False,reveal=False,awards=AWARDS[:],version=secrets.token_hex(8),pairs=[],mystery=random.randrange(18),codes=[])
S=json.loads(DB.read_text()) if DB.exists() else fresh()
S.setdefault('group_names', ['']*len(S['groups']))
S.setdefault('gps_enabled', False)
S.setdefault('map_sharing', False)
# Live group positions are ephemeral and are never written to event.json.
LIVE_GROUPS={}
def live_groups():
 now=time.monotonic()
 for g,p in list(LIVE_GROUPS.items()):
  if p['version']!=S['version'] or now-p['stamp']>75 or not S['published'] or S['final'] or not S['gps_enabled'] or not S['map_sharing']:LIVE_GROUPS.pop(g,None)
 return [{'group':g,'lat':p['lat'],'lon':p['lon'],'age':int(now-p['stamp'])} for g,p in LIVE_GROUPS.items()]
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

# Self-contained tournament artwork; no image service or extra dependency required.
from functools import lru_cache
import math, struct, zlib

@lru_cache(maxsize=4)
def tournament_icon(size):
 # Two-times supersampling gives smooth edges on iOS and Android.
 n=size*2
 scale=n/512
 canvas=bytearray(bytes((24,62,50))*(n*n))
 def rgb(c):return bytes.fromhex(c)
 def span(y,a,b,c):
  l=max(0,math.ceil(a-.5));r=min(n,math.ceil(b-.5))
  if r>l and 0<=y<n:canvas[(y*n+l)*3:(y*n+r)*3]=c*(r-l)
 def poly(points,c):
  p=[(x*scale,y*scale) for x,y in points];c=rgb(c)
  for y in range(max(0,int(min(v[1] for v in p))),min(n,math.ceil(max(v[1] for v in p)))):
   yy=y+.5;xs=[]
   for (x1,y1),(x2,y2) in zip(p,p[1:]+p[:1]):
    if (y1<=yy<y2) or (y2<=yy<y1):xs.append(x1+(yy-y1)*(x2-x1)/(y2-y1))
   xs.sort()
   for a,b in zip(xs[::2],xs[1::2]):span(y,a,b,c)
 def ellipse(x,y,rx,ry,c,angle=0):
  a=math.radians(angle);ca=math.cos(a);sa=math.sin(a)
  poly([(x+rx*math.cos(t)*ca-ry*math.sin(t)*sa,y+rx*math.cos(t)*sa+ry*math.sin(t)*ca) for t in [i*2*math.pi/96 for i in range(96)]],c)
 def line(x1,y1,x2,y2,w,c):
  d=math.hypot(x2-x1,y2-y1);a=-(y2-y1)*w/(2*d);b=(x2-x1)*w/(2*d)
  poly([(x1+a,y1+b),(x2+a,y2+b),(x2-a,y2-b),(x1-a,y1-b)],c)
  ellipse(x1,y1,w/2,w/2,c);ellipse(x2,y2,w/2,w/2,c)
 # The border and artwork fit comfortably inside the adaptive-icon safe area.
 ellipse(256,256,198,198,'d4ad5d')
 ellipse(256,256,190,190,'183e32')
 ellipse(256,256,177,177,'315b43')
 ellipse(256,256,174,174,'183e32')
 # Crossed golf clubs, inspired by the club emblem.
 line(153,307,331,385,13,'edcf86')
 line(359,307,181,385,13,'edcf86')
 poly([(139,292),(159,302),(151,327),(123,322),(119,309)],'f3e5b9')
 poly([(373,292),(353,302),(361,327),(389,322),(393,309)],'f3e5b9')
 line(314,377,339,388,16,'9b7140')
 line(198,377,173,388,16,'9b7140')
 # Gold, copper and cranberry fan feathers with gold edging.
 for angle in [-72,72,-48,48,-24,24,0]:
  a=math.radians(angle)
  x=256+100*math.sin(a);y=255-100*math.cos(a)
  col={0:'e6bb63',24:'b94e40',48:'c58548',72:'9c4538'}[abs(angle)]
  ellipse(x,y,30,71,'e5bd71',angle)
  ellipse(x,y,25,64,col,angle)
  line(256+60*math.sin(a),255-60*math.cos(a),256+139*math.sin(a),255-139*math.cos(a),3,'edcf86')
 # A compact, recognisable turkey silhouette.
 ellipse(256,278,75,63,'603a2b')
 ellipse(256,275,69,57,'a66a3e')
 ellipse(227,283,31,37,'75452c',-26)
 ellipse(285,283,31,37,'75452c',26)
 ellipse(256,281,33,47,'c58b52')
 ellipse(256,228,24,43,'c58b52')
 ellipse(256,199,30,31,'603a2b')
 ellipse(256,197,27,27,'e4b16d')
 ellipse(246,194,4.6,5,'252821')
 ellipse(266,194,4.6,5,'252821')
 ellipse(247,192,1.6,1.6,'fff4d5')
 ellipse(267,192,1.6,1.6,'fff4d5')
 ellipse(264,219,9,17,'b84a40',-17)
 poly([(241,204),(271,204),(256,219)],'f3ca69')
 # Two simple gold feet.
 for x in (239,273):
  line(x,324,x,344,6,'e6b95c')
  line(x-9,347,x,344,5,'e6b95c')
  line(x,344,x+9,347,5,'e6b95c')
 # Festive star highlights.
 for x,y in [(121,177),(391,177),(256,392)]:
  poly([(x,y-11),(x+3,y-3),(x+11,y),(x+3,y+3),(x,y+11),(x-3,y+3),(x-11,y),(x-3,y-3)],'edcf86')
 raw=bytearray()
 for y in range(size):
  raw.append(0)
  a=(y*2*n)*3;b=a+n*3
  for x in range(size):
   i=x*6
   for j in range(3):raw.append((canvas[a+i+j]+canvas[a+i+j+3]+canvas[b+i+j]+canvas[b+i+j+3]+2)//4)
 def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')

APP_MANIFEST=dict(id='/',name='Broadstone Turkey Trot',short_name='Turkey Trot',start_url='/',scope='/',display='standalone',background_color='#183e32',theme_color='#183e32',icons=[dict(src='/trot-icon-192.png',sizes='192x192',type='image/png',purpose='any'),dict(src='/trot-icon-512.png',sizes='512x512',type='image/png',purpose='any maskable')])
HOME_SCREEN_HEAD=b'<link rel="manifest" href="/trot-manifest.webmanifest"><link rel="apple-touch-icon" sizes="180x180" href="/trot-icon-180.png"><link rel="icon" type="image/png" sizes="192x192" href="/trot-icon-192.png"><meta name="theme-color" content="#183e32"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Turkey Trot">'

class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def send(self,o,status=200):
  b=json.dumps(o).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  with LOCK:
   if self.path.split('?')[0]=='/api/state':self.send(public());return
   path=self.path.split('?')[0]
   if path=='/trot-manifest.webmanifest':
    b=json.dumps(APP_MANIFEST).encode();self.send_response(200);self.send_header('Content-Type','application/manifest+json');self.send_header('Cache-Control','no-cache');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
   if path in ('/trot-icon-180.png','/trot-icon-192.png','/trot-icon-512.png'):
    b=tournament_icon(int(path.split('-')[-1].split('.')[0]));self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Cache-Control','public, max-age=86400');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
   if path not in ['/','/index.html']:self.send({'error':'Not found'},404);return
   b=(ROOT/'index.html').read_bytes().replace(b'</head>',HOME_SCREEN_HEAD+b'</head>',1);self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Referrer-Policy','no-referrer');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'));require(0<n<=300000,'Invalid request');v=json.loads(self.rfile.read(n));require(isinstance(v,dict),'Invalid request')
   op=self.path.removeprefix('/api/')
   with LOCK:
    if op=='register':
     require(S['registration'] and not S['groups'],'Registration is closed.');require(len(S['players'])<S['max'],'Competition is full.');n,h=player(v);require(not any(p['name'].casefold()==n.casefold() for p in S['players']),'Name already registered. Contact the organiser.');S['players'].append(dict(id=secrets.token_hex(6),name=n,hcp=h,approved=False));persist();self.send(public());return
    if op in ('map_read','map_share','map_stop'):
     g=v.get('group');require(type(g) is int and 0<=g<len(S['groups']),'Select your fourball.');require(groupauth(v,g),'Enter your group scoring PIN to view live positions.');require(v.get('version')==S['version'],'Draw changed. Refresh.');live_groups()
     if op=='map_stop':
      if LIVE_GROUPS.get(g,{}).get('session')==v.get('session'):LIVE_GROUPS.pop(g,None)
      self.send({'positions':[]});return
     require(S['published'] and not S['final'] and S['gps_enabled'] and S['map_sharing'],'Live map sharing is disabled.');
     if op=='map_share':
      lat,lon,acc,session=v.get('lat'),v.get('lon'),v.get('accuracy'),v.get('session');require(all(type(x) in (int,float) and math.isfinite(x) for x in (lat,lon,acc)) and 0<=acc<=30 and 50.763<=lat<=50.783 and -2.010<=lon<=-1.980,'Location outside course area or poor GPS accuracy.');require(isinstance(session,str) and 16<=len(session)<=80,'Invalid sharing session.');LIVE_GROUPS[g]={'lat':round(lat,4),'lon':round(lon,4),'stamp':time.monotonic(),'version':S['version'],'session':session}
     self.send({'positions':live_groups()});return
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
     if not S['gps_enabled']:LIVE_GROUPS.clear()
    elif op=='map_settings':
     require(type(v.get('enabled')) is bool,'Invalid map setting');S['map_sharing']=v['enabled']
     if not S['map_sharing']:LIVE_GROUPS.clear()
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
    live_groups();persist();self.send(public(True))
  except (ValueError,TypeError,KeyError,AttributeError) as e:self.send({'error':str(e) or 'Invalid request'},400)
if __name__=='__main__':
 port=int(os.environ.get('PORT','8000'));print(f'Admin PIN: {PIN}\nOpen http://localhost:{port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),H).serve_forever()
