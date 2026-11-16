// Raster pilot: a lion made of generated raster layers, deformed per frame by CPU linear-blend skinning on a grid mesh and
// drawn with WebGL2 (SwiftShader in the renderer, so output is a pure function of the frame). Skeleton motion comes from
// art/skel.ts quadRig (imported, not copied); this file only maps that motion onto bones measured on the generated image.
import React,{useEffect,useLayoutEffect,useRef,useState} from 'react';
import {continueRender,delayRender,staticFile} from 'remotion';
import {quadRig,QSKS} from '../art/skel';
import {ik,rot,c01} from '../art/core';
import type {PA,Pt} from '../art/core';

// ---- manifest written by split.py (image px, y down) ----
type LegM={kind:'fore'|'hind';a:Pt;j:Pt;w:Pt;f:Pt};
type Layer={name:string;file:string;x:number;y:number;w:number;h:number;bones:string[]};
export type Manifest={W:number;H:number;scale:number;ox:number;oy:number;HP:Pt;SH:Pt;NB:Pt;nose:Pt;jaw:Pt;tail:Pt[];legs:Record<'ff'|'fh'|'nf'|'nh',LegM>;layers:Layer[];roar?:string};

// image px -> rig units (rig: facing right, ground y=0, same scale as Rig.tsx GEO)
const toRig=(m:Manifest,p:Pt):Pt=>[(p[0]-m.ox)*m.scale,(p[1]-m.oy)*m.scale];
const sub=(a:Pt,b:Pt):Pt=>[a[0]-b[0],a[1]-b[1]],addP=(a:Pt,b:Pt):Pt=>[a[0]+b[0],a[1]+b[1]];
const ang=(v:Pt)=>Math.atan2(v[1],v[0])*180/Math.PI,len=(v:Pt)=>Math.hypot(v[0],v[1]);
type Xf={a0:Pt;a1:Pt;th:number};   // v' = a1 + R(th)(v - a0)
const ap=(x:Xf,v:Pt):Pt=>addP(x.a1,rot(sub(v,x.a0),x.th));
const seg=(a0:Pt,b0:Pt,a1:Pt,b1:Pt):Xf=>({a0,a1,th:ang(sub(b1,a1))-ang(sub(b0,a0))});
type Bone={a:Pt;b:Pt};             // rest segment in rig units (for weights)

const REST:PA={lean:0,crouch:0,head:0,jaw:0,lid:0,brow:0,squeeze:0,stride:0,rear:0,smile:0,tongue:0,sweat:0,hood:0,rise:0,strike:0,grit:0,pupil:1,browUp:0,oh:0} as PA;
const Q=QSKS.lion;
const FOOT={ff:'fF',fh:'hF',nf:'fN',nh:'hN'} as const;

export const restBones=(m:Manifest)=>{
 const R=(p:Pt)=>toRig(m,p),B:Record<string,Bone>={};
 B.body={a:R(m.HP),b:R(m.SH)};B.head={a:R(m.NB),b:R(m.nose)};B.jaw={a:R(m.jaw),b:R(m.nose)};
 for(let i=0;i<m.tail.length-1;i++)B['tail'+i]={a:R(m.tail[i]),b:R(m.tail[i+1])};
 for(const k of Object.keys(m.legs) as (keyof Manifest['legs'])[]){const L=m.legs[k];B[k+'0']={a:R(L.a),b:R(L.j)};B[k+'1']={a:R(L.j),b:R(L.w)};B[k+'2']={a:R(L.w),b:R(L.f)};}
 return B;
};

// current bone transforms for pose p at time t
export const poseBones=(m:Manifest,p:PA,t:number,o:{jawDeg?:number}={})=>{
 const R=(q:Pt)=>toRig(m,q),r0=quadRig(Q,REST,0),r1=quadRig(Q,p,t),X:Record<string,Xf>={};
 // body: the rig's own rigid body transform T (rotation A about the moving hip)
 const d=sub(r0.hp,R(m.HP)),T1=(v:Pt)=>sub(r1.T(addP(v,d)),d),hp=R(m.HP),sh=R(m.SH);
 X.body=seg(hp,sh,T1(hp),T1(sh));
 // head: pivot follows the rig neck base, angle follows the rig head angle delta
 const nb=R(m.NB),nb1=addP(T1(nb),[0,0]),dh=r1.ha-r0.ha;X.head={a0:nb,a1:nb1,th:dh};
 const jd=o.jawDeg??22*c01(p.jaw),jw=R(m.jaw);X.jaw={a0:jw,a1:ap(X.head,jw),th:dh+jd};
 // tail: root rides the body, segments swing (own small oscillator; the art v3 tail curve is not exported)
 let prev=X.body;
 for(let i=0;i<m.tail.length-1;i++){const a=R(m.tail[i]),sw=(10+6*i)*Math.sin(t*.11-i*.7)+18*p.rear-10*p.stride*Math.sin(t*.8-i*.5);
  const a1=ap(prev,a);X['tail'+i]={a0:a,a1,th:prev.th+sw*(i===0?.5:.6)};prev=X['tail'+i];}
 // legs: root rides the body, foot = image rest foot + rig foot delta, two-bone IK with lengths measured on the image
 for(const k of Object.keys(m.legs) as (keyof Manifest['legs'])[]){
  const L=m.legs[k],a=R(L.a),j=R(L.j),w=R(L.w),f=R(L.f),key=FOOT[k];
  const df=sub(r1[key] as Pt,r0[key] as Pt),f1=addP(f,df),a1=T1(a);
  const lift=c01((-(r1[key] as Pt)[1]-Q.ankle)/50);       // paw curls when airborne (rig 'air')
  const w1=addP(f1,rot(sub(w,f),(L.kind==='fore'?-1:1)*lift*35));
  const cz=(j[0]-a[0])*(w[1]-a[1])-(j[1]-a[1])*(w[0]-a[0]),bend=cz>0?-1:1;   // bend side measured on the rest image
  const j1=ik(a1,w1,len(sub(j,a)),len(sub(w,j)),bend);
  X[k+'0']=seg(a,j,a1,j1);X[k+'1']=seg(j,w,j1,w1);X[k+'2']={a0:w,a1:w1,th:X[k+'1'].th+(L.kind==='fore'?1:-1)*lift*40};
 }
 return X;
};

// ---- mesh + weights ----
const dseg=(p:Pt,b:Bone)=>{const v=sub(b.b,b.a),u=c01(((p[0]-b.a[0])*v[0]+(p[1]-b.a[1])*v[1])/Math.max(1e-6,v[0]*v[0]+v[1]*v[1]));return len(sub(p,[b.a[0]+v[0]*u,b.a[1]+v[1]*u]));};
type Mesh={n:number;rest:Float32Array;uv:Float32Array;idx:Uint16Array;W:Float32Array;names:string[]};
const GX=48,GY=40;
const buildMesh=(m:Manifest,L:Layer,B:Record<string,Bone>):Mesh=>{
 const n=(GX+1)*(GY+1),rest=new Float32Array(n*2),uv=new Float32Array(n*2),W=new Float32Array(n*L.bones.length),idx:number[]=[];
 for(let j=0;j<=GY;j++)for(let i=0;i<=GX;i++){const v=j*(GX+1)+i,px:Pt=[L.x+L.w*i/GX,L.y+L.h*j/GY],r=toRig(m,px);
  rest[v*2]=r[0];rest[v*2+1]=r[1];uv[v*2]=i/GX;uv[v*2+1]=j/GY;
  let s=0;const ws=L.bones.map(b=>{const d=dseg(r,B[b]);const w=1/Math.pow(d+6,4);s+=w;return w;});
  ws.forEach((w,k)=>{W[v*L.bones.length+k]=w/s;});}
 for(let j=0;j<GY;j++)for(let i=0;i<GX;i++){const a=j*(GX+1)+i,b=a+1,c=a+GX+1,d=c+1;idx.push(a,b,c,b,d,c);}
 return {n,rest,uv,idx:new Uint16Array(idx),W,names:L.bones};
};
const skin=(M:Mesh,X:Record<string,Xf>,out:Float32Array,mode:'lbs'|'rigid')=>{
 const nb=M.names.length;
 for(let v=0;v<M.n;v++){const p:Pt=[M.rest[v*2],M.rest[v*2+1]];let x=0,y=0;
  if(mode==='rigid'){let bk=0;for(let k=1;k<nb;k++)if(M.W[v*nb+k]>M.W[v*nb+bk])bk=k;const q=ap(X[M.names[bk]],p);x=q[0];y=q[1];}
  else for(let k=0;k<nb;k++){const w=M.W[v*nb+k];if(w<1e-4)continue;const q=ap(X[M.names[k]],p);x+=w*q[0];y+=w*q[1];}
  out[v*2]=x;out[v*2+1]=y;}
};

// ---- WebGL ----
const VS=`#version 300 es
in vec2 aP;in vec2 aU;uniform vec4 uX;uniform vec2 uS;out vec2 vU;
void main(){vec2 s=vec2(uX.x+uX.z*aP.x,uX.y+uX.w*aP.y);gl_Position=vec4(s.x/uS.x*2.-1.,1.-s.y/uS.y*2.,0,1);vU=aU;}`;
const FS=`#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uT;uniform float uK;uniform float uA;out vec4 o;
void main(){vec4 c=texture(uT,vU);o=vec4(c.rgb*uK,c.a)*uA;}`;
export type Inst={x:number;y:number;s:number;p:PA;t:number;flip?:boolean;mode?:'lbs'|'rigid';swap?:boolean;debug?:boolean;alpha?:number;smear?:[number,number,number]};   // smear = [dx,dy,copies]: motion-blur trail behind the pose
export {REST};
type GLS={gl:WebGL2RenderingContext;pr:WebGLProgram;tex:Record<string,WebGLTexture>;meshes:{L:Layer;M:Mesh;ib:WebGLBuffer;pb:WebGLBuffer;ub:WebGLBuffer;out:Float32Array}[]};

const loadImg=(src:string)=>new Promise<HTMLImageElement>((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=()=>rej(new Error('img '+src));i.src=src;});

export const RasterLions:React.FC<{dir:string;w:number;h:number;inst:Inst[]}>=({dir,w,h,inst})=>{
 const cv=useRef<HTMLCanvasElement>(null),dbg=useRef<HTMLCanvasElement>(null),[st,setSt]=useState<{S:GLS;m:Manifest}|null>(null),[hd]=useState(()=>delayRender('raster-load'));
 useEffect(()=>{(async()=>{
  const m:Manifest=await (await fetch(staticFile(`${dir}/manifest.json`))).json();
  const gl=cv.current!.getContext('webgl2',{premultipliedAlpha:true,preserveDrawingBuffer:true,antialias:false})!;
  const sh=(t:number,s:string)=>{const o=gl.createShader(t)!;gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o)!);return o;};
  const pr=gl.createProgram()!;gl.attachShader(pr,sh(gl.VERTEX_SHADER,VS));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);
  const files=new Set(m.layers.map(l=>l.file));if(m.roar)m.layers.forEach(l=>{if(l.bones.includes('head'))files.add(l.file.replace('.png','_roar.png'));});
  const tex:Record<string,WebGLTexture>={};
  for(const f of files){let im:HTMLImageElement;try{im=await loadImg(staticFile(`${dir}/${f}`));}catch{continue;}
   const t=gl.createTexture()!;gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);gl.generateMipmap(gl.TEXTURE_2D);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);tex[f]=t;}
  const B=restBones(m);
  const meshes=m.layers.map(L=>{const M=buildMesh(m,L,B),ib=gl.createBuffer()!,pb=gl.createBuffer()!,ub=gl.createBuffer()!;
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,M.idx,gl.STATIC_DRAW);gl.bindBuffer(gl.ARRAY_BUFFER,ub);gl.bufferData(gl.ARRAY_BUFFER,M.uv,gl.STATIC_DRAW);
   return {L,M,ib,pb,ub,out:new Float32Array(M.n*2)};});
  setSt({S:{gl,pr,tex,meshes},m});
 })().catch(e=>{console.error(e);throw e;});},[dir]);
 const done=useRef(false);
 useLayoutEffect(()=>{if(!st)return;const {S:{gl,pr,tex,meshes},m}=st;
  gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.useProgram(pr);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  const aP=gl.getAttribLocation(pr,'aP'),aU=gl.getAttribLocation(pr,'aU');
  for(const I0 of inst){const X=poseBones(m,I0.p,I0.t),[sx,sy,sn]=I0.smear??[0,0,1];
   for(let ci=sn-1;ci>=0;ci--){const u=sn>1?ci/(sn-1):0,I={...I0,x:I0.x-sx*u,y:I0.y-sy*u},al=(I0.alpha??1)*(ci===0?1:.4*(1-u));
   for(const g of meshes){const f=I.swap&&g.L.bones.includes('head')&&tex[g.L.file.replace('.png','_roar.png')]?g.L.file.replace('.png','_roar.png'):g.L.file;if(!tex[f])continue;
    skin(g.M,X,g.out,I.mode??'lbs');
    gl.bindBuffer(gl.ARRAY_BUFFER,g.pb);gl.bufferData(gl.ARRAY_BUFFER,g.out,gl.DYNAMIC_DRAW);gl.enableVertexAttribArray(aP);gl.vertexAttribPointer(aP,2,gl.FLOAT,false,0,0);
    gl.bindBuffer(gl.ARRAY_BUFFER,g.ub);gl.enableVertexAttribArray(aU);gl.vertexAttribPointer(aU,2,gl.FLOAT,false,0,0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,g.ib);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,tex[f]);
    gl.uniform4f(gl.getUniformLocation(pr,'uX'),I.x,I.y,(I.flip?-1:1)*I.s,I.s);gl.uniform2f(gl.getUniformLocation(pr,'uS'),w,h);
    gl.uniform1f(gl.getUniformLocation(pr,'uK'),g.L.name.startsWith('f')?.78:1);gl.uniform1f(gl.getUniformLocation(pr,'uA'),al);
    gl.drawElements(gl.TRIANGLES,g.M.idx.length,gl.UNSIGNED_SHORT,0);}}}
  const c2=dbg.current?.getContext('2d');if(c2){c2.clearRect(0,0,w,h);const B=restBones(m);
   for(const I of inst){if(!I.debug)continue;const X=poseBones(m,I.p,I.t),S=(v:Pt):Pt=>[I.x+(I.flip?-1:1)*I.s*v[0],I.y+I.s*v[1]];
    for(const [k,b] of Object.entries(B)){const x=X[k];if(!x)continue;const a=S(ap(x,b.a)),e=S(ap(x,b.b));c2.strokeStyle=k[0]==='n'?'#0c0':k[0]==='f'?'#06f':'#f0f';c2.lineWidth=3;c2.beginPath();c2.moveTo(a[0],a[1]);c2.lineTo(e[0],e[1]);c2.stroke();c2.fillStyle='#000';c2.fillRect(a[0]-3,a[1]-3,6,6);c2.fillText(k,e[0]+3,e[1]);}}}
  gl.finish();if(!done.current){done.current=true;continueRender(hd);}
 },[st,inst,w,h,hd]);
 return <><canvas ref={cv} width={w} height={h} style={{position:'absolute',left:0,top:0,width:w,height:h}}/>{inst.some(i=>i.debug)&&<canvas ref={dbg} width={w} height={h} style={{position:'absolute',left:0,top:0,width:w,height:h}}/>}</>;
};
