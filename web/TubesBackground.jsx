import React,{useEffect,useRef,useState} from 'react'
import {Palette,Pause,Play} from 'lucide-react'

// Inspired by Kevin Levron's Tubes Cursor. Parameterized tube surfaces in WebGL.
const palettes=[
 ['#7052ff','#25eaff','#fa52cf','#adaaff'],
 ['#00efbc','#127aff','#60faff','#7afccc'],
 ['#ff316e','#ff922f','#c051ff','#ffd3a7'],
 ['#c1fc49','#1dd6e9','#7364ff','#d5fff5'],
 ['#fd50e8','#6245ff','#ff966e','#ffbef0']
]
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255)
const vs=`
attribute vec2 uv;
uniform vec2 size,mouse;
uniform float t,id,force;
uniform mediump float halo;
varying vec3 N;
varying float depth,phase,edge;
vec3 spine(float x){
 float a=x*11.0+t*.68+id*1.92;
 float b=x*6.9-t*.45;
 float k=exp(-pow(abs(x-mouse.x)*5.3,2.0))*force;
 float y=.5+.22*sin(b+1.3)+.22*sin(a)+.065*sin(1.76*a-t*.42);
 y=mix(y,mouse.y+.065*sin(a*1.5),.89*k);
 float z=.25*cos(a)+.12*sin(b+id)+.10*k;
 return vec3(x*size.x,y*size.y,z*size.y);
}
void main(){
 vec3 center=spine(uv.x);
 vec3 tangent=normalize(spine(uv.x+.001)-spine(uv.x-.001));
 vec3 side=normalize(cross(vec3(0.,0.,1.),tangent));
 vec3 up=cross(tangent,side);
 depth=center.z/size.y;
 phase=uv.x*18.+id*2.0-t;
 float radius=size.y*(.033+.022*(1.-id*.35)+depth*.027);
 N=side*cos(uv.y)+up*sin(uv.y);
 edge=uv.y;
 vec3 pos=center+radius*(halo>.5?vec3(0.,uv.y*5.,0.):N);
 gl_Position=vec4(pos.xy/size*2.-1.,-pos.z/size.y,1.);
}`
const fs=`
precision mediump float;
uniform vec3 color,light;
uniform float halo;
varying vec3 N;
varying float depth,phase,edge;
void main(){
 vec3 base=mix(color,light,.13+.13*sin(phase));
 if(halo>.5){
    gl_FragColor=vec4(base,.32*exp(-edge*edge*5.5));return;
 }
 vec3 n=normalize(N);
 float glint=pow(max(0.,dot(n,normalize(vec3(.12,.55,1.)))),32.);
 float rim=pow(1.-abs(n.z),2.);
 float diffuse=.65+.38*n.y+.34*depth;
 vec3 surface=base*diffuse+vec3(.78)*glint+rim*light*.64;
 surface+=.23*base*pow(max(0.,sin(phase)),8.);
 gl_FragColor=vec4(surface,1.);
}`
function renderer(canvas){
 const gl=canvas.getContext('webgl',{alpha:true,antialias:true,premultipliedAlpha:true})
 if(!gl)return null
 const program=gl.createProgram()
 for(const [type,source] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
   const shader=gl.createShader(type)
   gl.shaderSource(shader,source);gl.compileShader(shader)
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader))
   gl.attachShader(program,shader);gl.deleteShader(shader)
 }
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
 gl.useProgram(program)
 const loc=name=>gl.getUniformLocation(program,name)
 const u=Object.fromEntries('size mouse force t id halo color light'.split(' ').map(n=>[n,loc(n)]))
 const buffer=gl.createBuffer(),coords=[],steps=144,sides=20
 function strip(a,b){
   for(let i=0;i<=steps;i++)coords.push(i/steps,a,i/steps,b)
 }
 strip(-1,1)
 for(let j=0;j<sides;j++)strip(j*Math.PI/sides,(j+1)*Math.PI/sides)
 gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(coords),gl.STATIC_DRAW)
 const attr=gl.getAttribLocation(program,'uv')
 gl.enableVertexAttribArray(attr);gl.vertexAttribPointer(attr,2,gl.FLOAT,false,0,0)
 return {
 draw(time,m,p){
   gl.viewport(0,0,canvas.width,canvas.height)
   gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
   gl.uniform2f(u.size,canvas.width,canvas.height);gl.uniform2f(u.mouse,m.x,m.y)
   gl.uniform1f(u.force,m.f);gl.uniform1f(u.t,time);gl.uniform3fv(u.light,rgb(p[3]))
   const len=(steps+1)*2
   for(const halo of [1,0]){
     gl.uniform1f(u.halo,halo)
     if(halo){gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE,gl.ONE,gl.ONE)}
     else{gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND)}
     for(let i=0;i<3;i++){
       gl.uniform1f(u.id,i);gl.uniform3fv(u.color,rgb(p[i]))
       if(halo)gl.drawArrays(gl.TRIANGLE_STRIP,0,len)
       else for(let j=1;j<=sides;j++)gl.drawArrays(gl.TRIANGLE_STRIP,j*len,len)
     }
   }
 },
 dispose(){gl.deleteBuffer(buffer);gl.deleteProgram(program)}
 }
}
export default function TubesBackground({children,className='',enableClickInteraction=true}){
 const canvas=useRef(null),host=useRef(null),refresh=useRef(()=>{}),palette=useRef(0),stopped=useRef(false)
 const [paused,setPaused]=useState(()=>matchMedia('(prefers-reduced-motion: reduce)').matches)
 const [fallback,setFallback]=useState(false)
 function shuffle(){
  palette.current=(palette.current+1+Math.floor(Math.random()*(palettes.length-1)))%palettes.length
  refresh.current()
 }
 useEffect(()=>{stopped.current=paused;refresh.current()},[paused])
 useEffect(()=>{
   const el=host.current,c=canvas.current
   let engine
   try{engine=renderer(c)}catch(err){console.warn(err)}
   let frame=0,last=0,time=1,visible=true
   const target={x:.6,y:.5,f:0},pos={...target}
   function draw(){
     const p=palettes[palette.current]
     if(engine)engine.draw(time,pos,p)
     else{
       const paths=el.querySelectorAll('.backup path')
       paths.forEach((path,i)=>{
         let d=''
         for(let j=0;j<=120;j++){
           const x=j/120,a=x*11+time*.68+i*1.92
           const k=Math.exp(-(((x-pos.x)*5.3)**2))*pos.f
           const y=(.5+.22*Math.sin(x*6.9-time*.45+1.3)+.26*Math.sin(a))*(1-k)+k*pos.y
           d+=(j?'L':'M')+x*1000+' '+(1-y)*180
         }
         path.setAttribute('d',d);path.setAttribute('stroke',p[i])
       })
     }
   }
   function loop(now){
     frame=0
     if(!visible||document.hidden||stopped.current)return
     if(now-last>=32){
       time+=Math.min(.06,(now-last)/1000);last=now
       for(const k in pos)pos[k]+=(target[k]-pos[k])*.18
       draw()
     }
     frame=requestAnimationFrame(loop)
   }
   function resume(){draw();if(!frame&&!stopped.current&&visible&&!document.hidden)frame=requestAnimationFrame(loop)}
   refresh.current=resume
   function resize(){
     const ratio=Math.min(devicePixelRatio||1,1.5)
     c.width=Math.max(1,Math.round(el.clientWidth*ratio));c.height=Math.max(1,Math.round(el.clientHeight*ratio));resume()
   }
   function move(e){
     const r=el.getBoundingClientRect()
     target.x=(e.clientX-r.left)/r.width;target.y=1-(e.clientY-r.top)/r.height;target.f=1
   }
   function leave(){target.f=0}
   function lost(e){e.preventDefault();engine=null;setFallback(true);resume()}
   function restored(){engine=renderer(c);setFallback(!engine);resize()}
   const ro=new ResizeObserver(resize),io=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(visible)resume()})
   ro.observe(el);io.observe(el)
   el.addEventListener('pointermove',move);el.addEventListener('pointerleave',leave);el.addEventListener('pointercancel',leave)
   document.addEventListener('visibilitychange',resume)
   c.addEventListener('webglcontextlost',lost);c.addEventListener('webglcontextrestored',restored)
   setFallback(!engine);resize()
   return ()=>{
     cancelAnimationFrame(frame);ro.disconnect();io.disconnect();engine?.dispose()
     el.removeEventListener('pointermove',move);el.removeEventListener('pointerleave',leave);el.removeEventListener('pointercancel',leave)
     document.removeEventListener('visibilitychange',resume)
     c.removeEventListener('webglcontextlost',lost);c.removeEventListener('webglcontextrestored',restored)
   }
 },[])
 return <header ref={host} className={'tubes '+className} onClick={e=>{
   if(enableClickInteraction&&!e.target.closest('button,select,a,input,label,option'))shuffle()
 }}>
  <canvas ref={canvas} aria-hidden="true"/>
  <svg className="backup" aria-hidden="true" hidden={!fallback} viewBox="0 0 1000 180" preserveAspectRatio="none">{[0,1,2].map(i=><path key={i} strokeWidth={14-2*i} fill="none"/>)}</svg>
  {children}
  <div className="fx">
   {enableClickInteraction&&<button title="Shuffle neon colors" aria-label="Shuffle neon colors" onClick={shuffle}><Palette/></button>}
   <button title={paused?'Play animation':'Pause animation'} aria-label={paused?'Play animation':'Pause animation'} onClick={()=>setPaused(!paused)}>{paused?<Play/>:<Pause/>}</button>
  </div>
 </header>
}
