import * as THREE from 'three';
import { loadHuman } from './shop/human';

export function createScene(container, onChange) {
const R=new THREE.WebGLRenderer({antialias:true,alpha:true});R.setPixelRatio(Math.min(devicePixelRatio,2));container.appendChild(R.domElement);
const S=new THREE.Scene(),C=new THREE.PerspectiveCamera(35,1,.1,100);
S.add(new THREE.HemisphereLight(0xffffff,0x8088aa,.9));
[[0xffffff,1,3,5,4],[0x2f4bff,.8,-5,2,-2],[0x00c2a8,.9,5,0,-3]].forEach(a=>{const l=new THREE.DirectionalLight(a[0],a[1]);l.position.set(a[2],a[3],a[4]);S.add(l)});
const mat=(c,m=.6,r=.35)=>new THREE.MeshStandardMaterial({color:c,metalness:m,roughness:r});
const lime=mat(0x2f4bff,.4,.25),black=mat(0x15161c,.2,.7),steel=mat(0xc9ced9,.9,.2),skin=mat(0xc68b68,0,.8),jersey=mat(0x00c2a8,.1,.6);
const V=(x,y,z=0)=>new THREE.Vector3(x,y,z),UP=V(0,1,0);
function place(m,a,b){const d=b.clone().sub(a),l=d.length();m.position.copy(a).addScaledVector(d,.5);m.scale.y=l;m.quaternion.setFromUnitVectors(UP,d.normalize())}
function tube(g,a,b,r,m){const t=new THREE.Mesh(new THREE.CylinderGeometry(r,r,1,16),m);place(t,a,b);g.add(t);return t}
function mesh(g,geo,m,p){const o=new THREE.Mesh(geo,m);if(p)o.position.copy(p);g.add(o);return o}
const bike=new THREE.Group();S.add(bike);const parts=[],spin=[];
function part(name,desc,price,off,build){const inner=new THREE.Group();build(inner);const c=new THREE.Box3().setFromObject(inner).getCenter(V(0,0));const size=new THREE.Box3().setFromObject(inner).getSize(V(0,0));inner.position.sub(c);const g=new THREE.Group();g.add(inner);g.position.copy(c);bike.add(g);const p={g,name,desc,price,home:c,off:V(...off),size:Math.max(size.x,size.y)};g.traverse(o=>o.userData.p=p);parts.push(p)}
function wheel(g,x){const w=new THREE.Group();w.position.set(x,0,0);g.add(w);spin.push(w);mesh(w,new THREE.TorusGeometry(.96,.065,16,90),black);mesh(w,new THREE.TorusGeometry(.86,.045,12,90),lime);for(let i=0;i<20;i++){const a=i/20*Math.PI*2;tube(w,V(0,0,i%2?.07:-.07),V(Math.cos(a)*.86,Math.sin(a)*.86),.007,steel)}tube(w,V(0,0,-.14),V(0,0,.14),.07,steel)}
const BB=V(-.2,-.05),ST=V(-.55,1.15),HT=V(.93,1.18),HB=V(1.05,.82),RA=V(-1.5,0),FA=V(1.5,0);
part('Cadre aluminium','Cadre léger et rigide, géométrie sportive pour la route et les longues sorties.',890,[0,.25,-.3],g=>{[[BB,ST],[ST,HT],[BB,HB],[HT,HB]].forEach(s=>tube(g,s[0],s[1],.07,lime));[-.13,.13].forEach(z=>{tube(g,V(BB.x,BB.y,z/2),V(RA.x,0,z),.038,lime);tube(g,ST,V(RA.x,0,z),.035,lime)})});
part('Roue arrière','Jante profilée et pneu 700×28C : adhérence et rendement.',240,[-1,-.1,0],g=>wheel(g,-1.5));
part('Roue avant','Roue légère à 20 rayons, précise dans les virages.',210,[1,-.1,0],g=>wheel(g,1.5));
part('Fourche','Fourche qui absorbe les vibrations et garde une direction stable.',180,[.55,.35,.8],g=>{[-.13,.13].forEach(z=>tube(g,V(HB.x,HB.y,z),V(FA.x,0,z),.042,steel));tube(g,V(HB.x,HB.y,-.15),V(HB.x,HB.y,.15),.055,steel)});
part('Guidon','Cintre route ergonomique avec ruban antidérapant.',95,[.5,.9,0],g=>{tube(g,HT,V(.9,1.45),.045,steel);tube(g,V(.9,1.45),V(1.14,1.48),.04,steel);tube(g,V(1.14,1.48,-.4),V(1.14,1.48,.4),.035,black);[-.4,.4].forEach(z=>{const t=mesh(g,new THREE.TorusGeometry(.15,.037,10,30,Math.PI),black,V(1.14,1.33,z));t.rotation.z=-Math.PI/2})});
part('Selle','Selle confort avec mousse haute densité et canal central.',75,[-.45,1,0],g=>{tube(g,ST,V(-.62,1.4),.04,steel);const s=mesh(g,new THREE.SphereGeometry(.25,24,16),black,V(-.64,1.43));s.scale.set(1.35,.28,.6)});
const crank=new THREE.Group(),pedals=[];
part('Pédalier','Transmission double plateau, passages de vitesses fluides.',320,[-.05,-.85,.8],g=>{crank.position.copy(BB);g.add(crank);mesh(crank,new THREE.TorusGeometry(.31,.03,10,60),steel,V(0,0,.15));for(let i=0;i<5;i++){const a=i*1.2566;tube(crank,V(0,0,.15),V(Math.cos(a)*.31,Math.sin(a)*.31,.15),.025,black)}tube(crank,V(0,0,-.25),V(0,0,.25),.06,black);[1,-1].forEach(s=>{tube(crank,V(0,0,.23*s),V(.34*s,0,.23*s),.035,steel);pedals.push(mesh(crank,new THREE.BoxGeometry(.2,.055,.18),black,V(.34*s,0,.33*s)))})});
/* cycliste : vrai modèle humain (Michelle.glb), posé sur le vélo par cinématique inverse */
const rider=new THREE.Group();S.add(rider);
const HS=2.3,SEAT=V(-.6,1.72);/* échelle du mannequin sur ce vélo, point d'assise */
let human=null;const qW=new THREE.Quaternion(),qQ=new THREE.Quaternion(),qx=a=>new THREE.Quaternion().setFromAxisAngle(V(1,0,0),a);
loadHuman(import.meta.env.BASE_URL+'models/Michelle.glb').then(h=>{human=h;const m=h.model;m.scale.setScalar(HS);m.rotation.y=Math.PI/2;rider.add(m);h.reset();rider.updateMatrixWorld(true);
 const hp=rider.worldToLocal(m.localToWorld(h.pos(h.bone('Hips')).clone()));m.position.add(SEAT.clone().sub(hp))}).catch(e=>console.error('Mannequin introuvable',e));
const toModel=p=>human.model.worldToLocal(rider.localToWorld(p.clone()));
const dirModel=d=>{rider.getWorldQuaternion(qW);human.model.getWorldQuaternion(qQ);return d.clone().applyQuaternion(qW).applyQuaternion(qQ.invert())};
function poseRider(a){if(!human||!rider.visible)return;const h=human;h.model.updateMatrixWorld(true);h.reset();
 ['Spine','Spine1','Spine2'].forEach(n=>h.rotate(h.bone(n),qx(.3)));/* buste penché vers l'avant */
 h.rotate(h.bone('Neck'),qx(-.45));h.rotate(h.bone('Head'),qx(-.25));/* regard vers la route */
 [['Left',-1],['Right',1]].forEach(([n,s])=>{
  h.twoBone(n+'UpLeg',n+'Leg',n+'Foot',toModel(V(BB.x+Math.cos(a)*.34*s,BB.y+Math.sin(a)*.34*s+.2,.32*s)),dirModel(V(1,.3,0)));
  h.aim(h.bone(n+'Foot'),h.bone(n+'ToeBase'),dirModel(V(1,-.25,0)));
  h.twoBone(n+'Arm',n+'ForeArm',n+'Hand',toModel(V(1.1,1.5,.38*s)),dirModel(V(-.2,-.6,.8*s)));
 })}
/* décor */
const road=[];for(let i=0;i<50;i++){const near=i<14;const o=mesh(S,new THREE.BoxGeometry(near?.8:1.6,.015,.015),new THREE.MeshBasicMaterial({color:i%3?0x00c2a8:0x2f4bff,transparent:true,opacity:near?.8:.4}),V(Math.random()*20-10,near?-1.08:Math.random()*5-.8,near?(i%2?.8:-.8):-2-Math.random()*4));road.push(o)}
let state='ride',sel=null,angle=0,speed=1,mx=0,my=0,rot=0;
const IDQ=new THREE.Quaternion(),spinQ=new THREE.Quaternion(),partQ=new THREE.Quaternion(),yawQ=new THREE.Quaternion();let partTouched=false,drag=null,moved=0;
/* applique une rotation de l'utilisateur : (dy, dx) = tangage / lacet ; roll = pivot autour de Z */
function turn(dx,dy,roll){const q=new THREE.Quaternion();roll?q.setFromAxisAngle(V(0,0,1),dx*.01):q.setFromEuler(new THREE.Euler(dy*.01,dx*.01,0));
 if(sel){partTouched=true;partQ.premultiply(q).normalize()}else spinQ.premultiply(q).normalize()}
const emit=()=>onChange({mode:state,selected:sel?parts.indexOf(sel):null});
function select(p){sel=p;state='explode';partQ.identity();partTouched=false;emit()}
function unselect(){sel=null;partTouched=false;emit()}
function stop(){if(state!='ride')return;state='stop';emit()}
function explode(){if(state=='stop'){state='explode';emit()}}
function reset(){state='ride';sel=null;emit()}
const ray=new THREE.Raycaster(),m2=new THREE.Vector2();
function pick(e){m2.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2);ray.setFromCamera(m2,C);const h=ray.intersectObjects(bike.children,true)[0];if(h)return h.object.userData.p;
 /* tolérance autour des pièces fines */const box=new THREE.Box3();let best=null,bd=1e9;parts.forEach(p=>{const x=ray.ray.intersectBox(box.setFromObject(p.g),V(0,0));if(x){const d=ray.ray.distanceSqToPoint(box.getCenter(V(0,0)));if(d<bd){bd=d;best=p}}});return best}
const cv=R.domElement;
cv.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY};moved=0;cv.setPointerCapture?.(e.pointerId)});
addEventListener('pointerup',()=>{drag=null});
cv.addEventListener('contextmenu',e=>e.preventDefault());
cv.addEventListener('pointermove',e=>{mx=e.clientX/innerWidth-.5;my=e.clientY/innerHeight-.5;
 if(drag&&state!='ride'){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;moved+=Math.abs(dx)+Math.abs(dy);drag={x:e.clientX,y:e.clientY};turn(dx,dy,e.shiftKey||e.buttons==2);cv.style.cursor='grabbing';return}
 const p=pick(e);if(p&&e.pointerType=='mouse'&&state=='stop')explode();cv.style.cursor=state=='ride'?'pointer':p?'grab':'default'});
cv.addEventListener('click',e=>{if(moved>5){moved=0;return}if(state=='ride')return stop();const p=pick(e);if(state=='stop'){if(p)explode();return}if(p)select(p);else if(sel)unselect()});
const onKey=e=>{if(e.key=='Escape')unselect();if(state!='ride'){if(e.key=='q'||e.key=='Q')turn(-8,0,true);if(e.key=='e'||e.key=='E')turn(8,0,true);if(e.key=='ArrowLeft')turn(-8,0);if(e.key=='ArrowRight')turn(8,0);if(e.key=='ArrowUp')turn(0,-8);if(e.key=='ArrowDown')turn(0,8)}};addEventListener('keydown',onKey);
function size(){R.setSize(innerWidth,innerHeight);C.aspect=innerWidth/innerHeight;C.updateProjectionMatrix()}addEventListener('resize',size);size();
let raf;
const clock=new THREE.Clock(),T=V(0,0);
(function loop(){raf=requestAnimationFrame(loop);const dt=Math.min(clock.getDelta(),.05),k=1-Math.exp(-6*dt),t=clock.elapsedTime;
speed+=((state=='ride'?1:0)-speed)*(1-Math.exp(-3*dt));angle-=dt*5*speed;
spin.forEach(w=>w.rotation.z=angle*1.6);crank.rotation.z=angle;pedals.forEach(p=>p.rotation.z=-angle);
rider.position.y+=((state=='explode'?5:0)-rider.position.y)*k*.7;rider.visible=rider.position.y<4.5;
rider.position.x=0;bike.position.y=Math.sin(t*14)*.008*speed;
road.forEach(o=>{o.position.x-=dt*11*speed;if(o.position.x<-10)o.position.x+=20});
const narrow=C.aspect<1;let n=0;
parts.forEach(p=>{let s=1;T.copy(p.home);
 if(state=='explode')T.add(p.off);
 if(sel){if(p===sel){s=Math.min(1.7,3/p.size);T.set(0,narrow?1.15:.85,1.5)}else{const i=n++,side=i<3?-1:1;s=.38;T.set(side*(narrow?1.35:3.4),2.1-(i%3)*1.25,-.8)}}
 p.g.position.lerp(T,k);p.g.scale.setScalar(p.g.scale.x+(s-p.g.scale.x)*k);
 if(p===sel){if(partTouched)p.g.quaternion.slerp(partQ,Math.min(1,k*2));else p.g.rotation.y+=dt*.8}else p.g.quaternion.slerp(IDQ,k)});
rot+=((sel?0:state=='ride'?-.35+mx*.25:mx*.6)-rot)*k;
/* rotation libre à 360° sur X, Y, Z : spinQ (vélo entier) / partQ (pièce choisie) ; retour doux en roulant */
if(state=='ride'||sel)spinQ.slerp(IDQ,k*.6);
yawQ.setFromAxisAngle(UP,rot);bike.quaternion.copy(yawQ).multiply(spinQ);rider.quaternion.copy(bike.quaternion);
poseRider(angle);
const w=state=='explode'?7.2:5,tan=Math.tan(C.fov*Math.PI/360),d=Math.max((sel&&!narrow?4.2:3.9)/2/tan,w/2/tan/C.aspect)+1;
C.position.lerp(T.set(0,.9-my*1.2,d),k);C.lookAt(0,sel?.35:.75,0);R.render(S,C)})();

return {
  parts:parts.map(({name,desc,price})=>({name,desc,price})),
  select:i=>select(parts[i]),unselect,stop,reset,
  dispose(){cancelAnimationFrame(raf);removeEventListener('resize',size);removeEventListener('keydown',onKey);
    S.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});R.dispose();R.domElement.remove()}
};
}
