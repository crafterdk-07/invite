#!/usr/bin/env python3
"""
POOJA & NAVRATAN - 3D animated engagement invitation generator.

Setup:   pip install pillow            (optional, resizes/crops photos)
Photos:  put pooja.jpg and navratan.jpg next to this file
Run:     python make_invitation.py            -> builds invitation/index.html
         python make_invitation.py --serve    -> builds and opens in browser
Share:   upload the 'invitation' folder to Netlify Drop / GitHub Pages for a link.
"""
import argparse, base64, io, json, shutil, threading, webbrowser, functools
from datetime import datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

HERE = Path(__file__).resolve().parent


def find(path):
    """Look for a file in the current folder, then next to this script."""
    if not path:
        return None
    for c in (Path(path), HERE / path):
        if c.exists():
            return c
    return None


# ------------------------------------------------------------------ CONFIG
CONFIG = {
    "bride": "POOJA",
    "groom": "NAVRATAN",
    "bride_photo": "pooja.jpg",
    "groom_photo": "navratan.jpg",
    "event": datetime(2026, 12, 6, 19, 0),   # IST, 7:00 PM
    "duration_hours": 3,
    "venue_name": "",        # e.g. "Hotel Royal Palace"
    "venue_address": "",     # e.g. "Gangashahar Road, Bikaner"
    "maps_url": "",          # Google Maps share link (optional)
    "rsvp_whatsapp": "",     # e.g. "919876543210" (optional)
    "families_line": "",     # e.g. "Family of Shri ... & Smt. ..." (optional)
    "music_file": "music.mp3",  # your song file next to this script (mp3/m4a/wav)
    "out_dir": "invitation",
}


def photo_uri(path, ratio=2 / 3, max_h=1100):
    """Crop to 2:3 portrait (keeps faces near the top), compress, return data URI."""
    p = find(path)
    if not p:
        print(f"[!] Photo not found: {path} -> placeholder will be shown")
        return None
    if Image is None:
        mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
        return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
    img = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    w, h = img.size
    if w / h > ratio:
        nw = int(h * ratio); x = (w - nw) // 2
        img = img.crop((x, 0, x + nw, h))
    else:
        nh = int(w / ratio); y = int((h - nh) * 0.2)
        img = img.crop((0, y, w, y + nh))
    if img.height > max_h:
        img = img.resize((int(max_h * ratio), max_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def copy_music(path, out):
    """Copy the song next to index.html (more reliable than embedding it)."""
    p = find(path)
    if not p:
        if path:
            print(f"[!] Music NOT found: '{path}' (looked in {Path.cwd()} and {HERE}) -> silent invitation")
        return None
    out.mkdir(exist_ok=True)
    dest = out / ("music" + p.suffix.lower())
    shutil.copyfile(p, dest)
    print(f"[ok] Music added: {p.name} ({p.stat().st_size / 1e6:.1f} MB)")
    return dest.name


def build(cfg):
    dt = cfg["event"]
    utc = dt - timedelta(hours=5, minutes=30)
    end = utc + timedelta(hours=cfg["duration_hours"])
    data = {
        "bride": cfg["bride"], "groom": cfg["groom"],
        "bridePhoto": photo_uri(cfg["bride_photo"]),
        "groomPhoto": photo_uri(cfg["groom_photo"]),
        "iso": dt.strftime("%Y-%m-%dT%H:%M:00+05:30"),
        "icsStart": utc.strftime("%Y%m%dT%H%M%SZ"),
        "icsEnd": end.strftime("%Y%m%dT%H%M%SZ"),
        "day": dt.strftime("%d"), "month": dt.strftime("%B"), "year": dt.strftime("%Y"),
        "weekday": dt.strftime("%A"), "time": dt.strftime("%I:%M %p").lstrip("0"),
        "venue": cfg["venue_name"], "address": cfg["venue_address"],
        "maps": cfg["maps_url"], "rsvp": cfg["rsvp_whatsapp"],
        "families": cfg["families_line"], "music": copy_music(cfg["music_file"], Path(cfg["out_dir"])),
    }
    title = f'{cfg["bride"].title()} & {cfg["groom"].title()} | Engagement Invitation'
    html = TEMPLATE.replace("__TITLE__", title).replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = Path(cfg["out_dir"]); out.mkdir(exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    print(f"[ok] Built {out / 'index.html'} ({len(html) / 1e6:.2f} MB)")
    return out


def serve(folder, port=8000):
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(folder))
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    print(f"[ok] Open http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>__TITLE__</title>
<meta property="og:title" content="__TITLE__">
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500&family=Great+Vibes&family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&display=swap" rel="stylesheet">
<style>
:root{--gold:#c9798f;--ivory:#7a3148;--rose:#e58fa6}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden;color:var(--ivory);font-family:'Cormorant Garamond',Georgia,serif;
background:radial-gradient(120% 90% at 50% 15%,#fff7fa,#ffe3ec 55%,#ffc9d9)}
canvas{position:fixed;inset:0;width:100%;height:100%}
#vig{position:fixed;inset:0;pointer-events:none;background:radial-gradient(ellipse at center,transparent 55%,rgba(255,170,195,.35))}
#line{position:fixed;inset:12px;border:1px solid rgba(201,121,143,.4);pointer-events:none}
#line::after{content:"";position:absolute;inset:6px;border:1px solid rgba(201,121,143,.2)}
.gold{background:linear-gradient(100deg,#b4627b,#f7b9c9 30%,#d98298 50%,#f7b9c9 70%,#b4627b);background-size:200% auto;
-webkit-background-clip:text;background-clip:text;color:transparent;animation:sh 6s linear infinite}
@keyframes sh{to{background-position:-200% center}}
.txt,#final{opacity:0;visibility:hidden}
.txt{position:fixed;left:0;right:0;bottom:calc(11% + env(safe-area-inset-bottom));text-align:center;padding:0 7vw}
.deva{font-family:'Great Vibes',cursive;font-size:clamp(2.2rem,8vw,3.6rem);color:var(--gold)}
.sm{font-size:clamp(1.05rem,3.4vw,1.5rem);font-style:italic;letter-spacing:.04em;opacity:.9;margin-top:.5rem}
.script{font-family:'Great Vibes',cursive;font-size:clamp(2.2rem,8vw,3.6rem);color:var(--gold);line-height:1.2}
.name{font-family:'Cormorant Garamond',serif;font-weight:600;font-size:clamp(2rem,8.6vw,4.3rem);line-height:1.08;letter-spacing:.14em;margin-right:-.14em}
.amp{font-family:'Great Vibes',cursive;font-size:clamp(1.8rem,6vw,3rem);color:var(--rose);line-height:1}
.eb{font-family:Jost,sans-serif;font-weight:400;font-size:clamp(.7rem,2.4vw,.95rem);letter-spacing:.35em;color:var(--gold);margin-bottom:.7rem}
#intro{position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1.3rem;
cursor:pointer;background:rgba(255,240,245,.6);text-align:center}
#intro .mono{font-family:'Great Vibes',cursive;font-size:clamp(4rem,18vw,7.5rem);color:var(--gold)}
button,.btn{font:500 .8rem Jost,sans-serif;letter-spacing:.18em;color:#fff;background:linear-gradient(135deg,#f6b4c6,#df7f9b);border:0;
border-radius:40px;padding:.85rem 1.6rem;cursor:pointer;text-decoration:none;display:inline-block}
.ghost{background:transparent;color:var(--gold);border:1px solid rgba(201,121,143,.55)}
#final{position:fixed;left:0;right:0;margin:0 auto;bottom:calc(2.5vh + env(safe-area-inset-bottom));width:min(92vw,540px);text-align:center;
padding:1.2rem 1.1rem 1rem;border:1px solid rgba(201,121,143,.4);border-radius:20px;background:rgba(255,255,255,.7);backdrop-filter:blur(10px)}
.date{font-family:'Cormorant Garamond',serif;font-weight:600;font-size:clamp(1.9rem,8vw,3rem);letter-spacing:.12em}
.meta{font-size:clamp(1.05rem,3.6vw,1.35rem);margin:.2rem 0 .5rem}
#cd{display:flex;justify-content:center;gap:.6rem;margin:.7rem 0 .9rem}
#cd div{min-width:3.6rem;padding:.4rem .2rem;border:1px solid rgba(201,121,143,.35);border-radius:10px}
#cd b{display:block;font:600 1.5rem 'Cormorant Garamond',serif;color:var(--gold)}#cd span{font-size:.75rem;opacity:.8}
.row{display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center}.row button,.row .btn{padding:.65rem 1rem;font-size:.68rem}
#top{position:fixed;top:calc(24px + env(safe-area-inset-top));right:26px;z-index:20;display:flex;gap:.5rem}
#top button{padding:.45rem .9rem;font-size:.62rem}
</style></head><body>
<canvas id="gl"></canvas><div id="vig"></div><div id="line"></div>
<div id="top"><button class="ghost" id="skip">SKIP</button><button class="ghost" id="mute" hidden>MUTE</button></div>

<div id="intro"><div class="mono" id="mono"></div><div class="eb">ENGAGEMENT INVITATION</div><button>OPEN INVITATION</button></div>

<div class="txt" id="t1"><div class="deva">With love &amp; blessings</div><div class="sm">of our beloved families</div></div>
<div class="txt" id="t2"><div class="sm" id="fam"></div><div class="script">invite you to celebrate<br>the engagement of</div></div>
<div class="txt" id="t3"><div class="eb">ENGAGEMENT CEREMONY</div>
<div class="name gold" id="nb"></div><div class="amp">&amp;</div><div class="name gold" id="ng"></div></div>

<div id="final">
<div class="eb rise">SAVE THE DATE</div>
<div class="date gold rise" id="dt"></div>
<div class="meta rise" id="mt"></div>
<div class="meta rise" id="vn" style="font-style:italic;opacity:.85"></div>
<div id="cd" class="rise"></div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<script>
const D=__DATA__, $=s=>document.querySelector(s);
$('#mono').textContent=D.bride[0]+' & '+D.groom[0];
$('#nb').textContent=D.bride;$('#ng').textContent=D.groom;
$('#fam').textContent=D.families||'Together with their families';
$('#dt').textContent=D.day+' '+D.month.toUpperCase()+' '+D.year;
$('#mt').textContent=D.weekday+' evening, '+D.time+' onwards';
$('#vn').textContent=[D.venue,D.address].filter(Boolean).join(', ');

/* ---------- THREE scene ---------- */
const cv=$('#gl'),R=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
R.setPixelRatio(Math.min(devicePixelRatio||1,2));
const S=new THREE.Scene(),C=new THREE.PerspectiveCamera(50,1,.1,100);
let base=9;const cam={y:0,z:0},par={x:0,y:0,tx:0,ty:0};
function rs(){const w=innerWidth,h=innerHeight;R.setSize(w,h,false);C.aspect=w/h;
base=Math.max(9,7.2/(2*Math.tan(25*Math.PI/180)*C.aspect));C.updateProjectionMatrix()}
addEventListener('resize',rs);rs();
addEventListener('pointermove',e=>{par.tx=e.clientX/innerWidth*2-1;par.ty=e.clientY/innerHeight*2-1});
S.add(new THREE.AmbientLight(0xffffff,.85));
const pl=new THREE.PointLight(0xffffff,1.3,40);pl.position.set(3,3,7);S.add(pl);
const pl2=new THREE.PointLight(0xff8fa3,.9,40);pl2.position.set(-5,-2,5);S.add(pl2);

function soft(){const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);
r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.35,'rgba(255,255,255,.4)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)}
const dot=soft(),world=new THREE.Group();S.add(world);

/* gold dust */
const N=innerWidth<700?450:900,pos=new Float32Array(N*3),spd=new Float32Array(N);
for(let i=0;i<N;i++){pos[i*3]=(Math.random()-.5)*28;pos[i*3+1]=(Math.random()-.5)*18;pos[i*3+2]=Math.random()*12-6;spd[i]=.1+Math.random()*.35}
const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.BufferAttribute(pos,3));
S.add(new THREE.Points(gg,new THREE.PointsMaterial({size:.13,map:dot,color:0xf4a6bb,opacity:.8,transparent:true,depthWrite:false})));

/* petals */
const ps=new THREE.Shape();ps.moveTo(0,0);ps.bezierCurveTo(.35,.2,.4,.75,0,1);ps.bezierCurveTo(-.4,.75,-.35,.2,0,0);
const pg=new THREE.ShapeGeometry(ps);pg.translate(0,-.5,0);pg.scale(.34,.34,.34);
const pm=[0xffa3b8,0xffc2d1,0xffe3ea,0xffd1dc].map(c=>new THREE.MeshBasicMaterial({color:c,side:THREE.DoubleSide,transparent:true,opacity:.85}));
const petals=[],pw={v:0};
for(let i=0;i<(innerWidth<700?22:40);i++){const m=new THREE.Mesh(pg,pm[i%4]);m.position.set((Math.random()-.5)*20,Math.random()*16-8,Math.random()*8-3);
m.userData={f:.5+Math.random()*.7,s:new THREE.Vector3(Math.random(),Math.random(),Math.random()).multiplyScalar(1.4),p:Math.random()*6};S.add(m);petals.push(m)}

/* glow behind stage */
const glow=new THREE.Sprite(new THREE.SpriteMaterial({map:dot,color:0xffb3c6,transparent:true,opacity:0,depthWrite:false}));
glow.scale.set(12,12,1);glow.position.z=-2;world.add(glow);

/* interlocked rings */
const rings=new THREE.Group(),gm=new THREE.MeshPhongMaterial({color:0xe9a9b5,specular:0xffffff,shininess:140,emissive:0x4a1a26}),tg=new THREE.TorusGeometry(.9,.1,32,96);
const ra=new THREE.Mesh(tg,gm);ra.position.x=-.5;const rb=new THREE.Mesh(tg,gm);rb.position.x=.5;rb.rotation.x=Math.PI*.39;
const dia=new THREE.Mesh(new THREE.OctahedronGeometry(.17,0),new THREE.MeshPhongMaterial({color:0xffffff,specular:0xffffff,shininess:200,emissive:0x9db0ff,emissiveIntensity:.4,flatShading:true}));
dia.position.set(0,.98,0);dia.scale.y=1.4;rb.add(dia);rings.add(ra,rb);world.add(rings);

/* arch photo frames */
function arch(w,h){const r=w/2,s=new THREE.Shape(),yc=h/2-r;s.moveTo(-r,-h/2);s.lineTo(r,-h/2);s.lineTo(r,yc);s.absarc(0,yc,r,0,Math.PI,false);s.lineTo(-r,-h/2);
const g=new THREE.ShapeGeometry(s,48),p=g.attributes.position,u=g.attributes.uv;for(let i=0;i<p.count;i++)u.setXY(i,(p.getX(i)+w/2)/w,(p.getY(i)+h/2)/h);return g}
function ph(letter){const c=document.createElement('canvas');c.width=400;c.height=600;const g=c.getContext('2d'),l=g.createLinearGradient(0,0,0,600);
l.addColorStop(0,'#f7b6c6');l.addColorStop(1,'#ffe4ec');g.fillStyle=l;g.fillRect(0,0,400,600);g.fillStyle='#fff';g.font='220px Georgia';g.textAlign='center';g.fillText(letter,200,340);
g.font='26px Georgia';g.fillText('add photo',200,450);return new THREE.CanvasTexture(c)}
function frame(uri,letter){const g=new THREE.Group(),W=2,H=2.9;
const tex=uri?new THREE.TextureLoader().load(uri):ph(letter);
g.add(new THREE.Mesh(arch(W+.26,H+.26),new THREE.MeshPhongMaterial({color:0xffffff,specular:0xffd6e0,shininess:90,emissive:0x3a1a24})));
const m=new THREE.Mesh(arch(W+.09,H+.09),new THREE.MeshBasicMaterial({color:0xffc9d6}));m.position.z=.01;g.add(m);
const p=new THREE.Mesh(arch(W,H),new THREE.MeshBasicMaterial({map:tex}));p.position.z=.02;g.add(p);world.add(g);return g}
const fL=frame(D.bridePhoto,D.bride[0]),fR=frame(D.groomPhoto,D.groom[0]);

/* ---------- Timeline (the "video") ---------- */
const bgm=D.music?new Audio(D.music):null;if(bgm){bgm.loop=true;$('#mute').hidden=false}
const tl=gsap.timeline({paused:true,defaults:{ease:'power3.out'}}),T=['#t1','#t2','#t3','#final'];
tl.set(T,{autoAlpha:0},0);
tl.fromTo(cam,{z:5,y:-.4},{z:0,y:0,duration:13,ease:'power2.out'},0);
tl.fromTo(rings.scale,{x:0,y:0,z:0},{x:1,y:1,z:1,duration:2,ease:'back.out(1.4)'},.4);
tl.fromTo(rings.rotation,{z:-1.6},{z:0,duration:2.4},.4);
tl.fromTo(glow.material,{opacity:0},{opacity:.55,duration:2.5},.4);
tl.fromTo(pw,{v:0},{v:1,duration:3},1);
tl.fromTo('#t1',{autoAlpha:0,y:26},{autoAlpha:1,y:0,duration:1.4},.8).to('#t1',{autoAlpha:0,y:-16,duration:.9,ease:'power2.in'},3.4);
tl.fromTo('#t2',{autoAlpha:0,y:26},{autoAlpha:1,y:0,duration:1.4},4.1).to('#t2',{autoAlpha:0,y:-16,duration:.9,ease:'power2.in'},7.2);
tl.fromTo(world.position,{y:0},{y:.9,duration:1.8,ease:'power2.inOut'},7.4);
tl.to(rings.scale,{x:.45,y:.45,z:.45,duration:1.6,ease:'power3.inOut'},7.4);
tl.fromTo(fL.position,{x:-9},{x:-2.05,duration:2.1},7.6).fromTo(fL.rotation,{y:-1.3},{y:.2,duration:2.1},7.6);
tl.fromTo(fR.position,{x:9},{x:2.05,duration:2.1},7.8).fromTo(fR.rotation,{y:1.3},{y:-.2,duration:2.1},7.8);
tl.fromTo('#t3',{autoAlpha:0},{autoAlpha:1,duration:.6},9.4);
tl.fromTo('#t3 .eb',{y:14,autoAlpha:0},{y:0,autoAlpha:1,duration:1},9.4);
tl.fromTo('#t3 .name',{letterSpacing:'.5em',filter:'blur(10px)',autoAlpha:0},{letterSpacing:'.14em',filter:'blur(0px)',autoAlpha:1,duration:1.8,stagger:.5},9.9);
tl.fromTo('#t3 .amp',{scale:0,autoAlpha:0},{scale:1,autoAlpha:1,duration:1,ease:'back.out(2)'},10.4);
tl.to('#t3',{autoAlpha:0,duration:.8,ease:'power2.in'},14);
tl.addLabel('final',14.4);
tl.to(world.position,{y:2.3,duration:1.8,ease:'power3.inOut'},14.2).to(world.scale,{x:.62,y:.62,z:.62,duration:1.8,ease:'power3.inOut'},14.2);
tl.fromTo('#final',{autoAlpha:0,y:40},{autoAlpha:1,y:0,duration:1.4},15.2);
tl.fromTo('#final .rise',{autoAlpha:0,y:16},{autoAlpha:1,y:0,stagger:.14,duration:.9},15.4);
tl.set('#skip',{autoAlpha:0},15.2);

$('#intro').onclick=()=>{gsap.to('#intro',{autoAlpha:0,duration:1});tl.play(0);
if(bgm){bgm.volume=.7;bgm.play().catch(e=>console.log('music blocked',e))}};
$('#skip').onclick=()=>tl.seek('final+=2.6');
$('#mute').onclick=e=>{bgm.muted=!bgm.muted;e.target.textContent=bgm.muted?'UNMUTE':'MUTE'};

/* countdown */
const tg0=new Date(D.iso).getTime(),cd=$('#cd');
cd.innerHTML=['Days','Hours','Mins','Secs'].map(l=>`<div><b>0</b><span>${l}</span></div>`).join('');
function tick(){const d=tg0-Date.now();if(d<=0){cd.innerHTML='<div style="min-width:0;padding:.5rem 1rem;border:0;font-style:italic">Celebrations are underway. Thank you for your blessings.</div>';clearInterval(iv);return}
const v=[Math.floor(d/864e5),Math.floor(d/36e5)%24,Math.floor(d/6e4)%60,Math.floor(d/1e3)%60];cd.querySelectorAll('b').forEach((b,i)=>b.textContent=String(v[i]).padStart(2,'0'))}
const iv=setInterval(tick,1000);tick();

/* render loop */
const clk=new THREE.Clock(),pos2=gg.attributes.position;
(function loop(){const dt=Math.min(clk.getDelta(),.05),t=clk.elapsedTime;
par.x+=(par.tx-par.x)*.05;par.y+=(par.ty-par.y)*.05;
C.position.set(par.x*.6+Math.sin(t*.3)*.25,cam.y-par.y*.4,base+cam.z);C.lookAt(0,0,0);
pl.position.set(Math.cos(t*.8)*5,Math.sin(t*.6)*3,6);
rings.rotation.y+=dt*.7;rings.rotation.x=Math.sin(t*.5)*.25;dia.rotation.y+=dt*2;
fL.position.y=Math.sin(t*.9)*.08;fR.position.y=Math.sin(t*.9+1.5)*.08;
for(let i=0;i<N;i++){let y=pos2.array[i*3+1]+spd[i]*dt;if(y>9)y=-9;pos2.array[i*3+1]=y;pos2.array[i*3]+=Math.sin(t+i)*.002}pos2.needsUpdate=true;
for(const m of petals){const u=m.userData;m.position.y-=u.f*dt;m.position.x+=Math.sin(t*.8+u.p)*.006;if(m.position.y<-9)m.position.y=9;
m.rotation.x+=u.s.x*dt;m.rotation.y+=u.s.y*dt;m.rotation.z+=u.s.z*dt;m.scale.setScalar(pw.v)}
R.render(S,C);requestAnimationFrame(loop)})();
</script></body></html>'''


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="3D engagement invitation generator")
    ap.add_argument("--serve", action="store_true", help="open the result in your browser")
    ap.add_argument("--bride-photo"); ap.add_argument("--groom-photo"); ap.add_argument("--music")
    a = ap.parse_args()
    if a.bride_photo: CONFIG["bride_photo"] = a.bride_photo
    if a.groom_photo: CONFIG["groom_photo"] = a.groom_photo
    if a.music: CONFIG["music_file"] = a.music
    folder = build(CONFIG)
    if a.serve:
        serve(folder)