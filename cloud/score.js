const fs=require('node:fs'),crypto=require('node:crypto')
const {leaves,bias,trees,norm,info}=JSON.parse(require('node:zlib').gunzipSync(fs.readFileSync(__dirname+'/model.gz')))
const kinds=info.features.slice(4)
let base=bias
const factorial=[1,1,2,6,24,120,720,5040,40320,362880]
// For each leaf, integrate out unknown path features using training cover.
// Cache its Shapley values for each possible set of satisfied features.
const paths=leaves.map(([weight,path])=>{
 const ids=[...new Set(path.map(s=>s[0]))],n=ids.length,all=(1<<n)-1
 const tests=path.map(([f,t,left])=>[f,Math.fround(t),left,1<<ids.indexOf(f)])
 const cover=ids.map(id=>path.reduce((v,[f,,,p])=>f===id?v*p:v,1))
 base+=weight*cover.reduce((a,b)=>a*b,1)
 const table=Array.from({length:all+1},(_,matched)=>ids.map((_,j)=>{
  let sum=0
  for(let mask=0;mask<=all;mask++){
   if(mask&(1<<j))continue
   let k=0,v=weight
   for(let i=0;i<n;i++){
    if(i===j)continue
    if(mask&(1<<i)){k++;if(!(matched&(1<<i)))v=0}
    else v*=cover[i]
   }
   sum+=v*factorial[k]*factorial[n-k-1]/factorial[n]
  }
  return sum*(((matched>>j)&1)-cover[j])
 }))
 return {tests,table,ids,weight,all}
})
function score({cents,kind,prior_cents:past=[]}){
 const valid=n=>Number.isSafeInteger(n)&&n>0&&n<1e15
 if(!valid(cents)||!kinds.includes(kind)||!Array.isArray(past)||past.length>5||!past.every(valid))throw new RangeError('Invalid transaction')
 const a=Math.log1p(cents/100),b=Math.log1p(past.reduce((u,v)=>u+v,0)/(past.length||1)/100)
 const x=[a,b,past.length?a-b:0,past.length,...kinds.map(k=>+(k===kind))].map(Math.fround)
 const phi=Array(x.length).fill(0)
 let margin=Math.fround(bias)
 for(const {tests,table,ids,weight,all} of paths){
  let m=all
  for(const [f,t,left,bit] of tests)if((x[f]<t)!==left)m&=~bit
  if(m===all)margin=Math.fround(margin+Math.fround(weight))
  for(let i=0;i<ids.length;i++)phi[ids[i]]+=table[m][i]
 }
 let depth=0
 for(const tree of trees){
  let node=tree[0]
  while(node.length>1){depth++;node=tree[x[node[0]]<=node[1]?node[2]:node[3]]}
  depth+=node[0]
 }
 const anomaly_score=2**(-depth/trees.length/norm),p=Math.fround(1/(1+Math.exp(-margin)))
 return {score:p,review:p>=info.threshold,anomaly_score,unusual:anomaly_score>=info.anomaly_threshold,base,shap:Object.fromEntries(info.features.map((f,i)=>[f,phi[i]]))}
}
// Advancing, reproducible synthetic input, independent of cold starts.
function event(seq){
 const bytes=crypto.createHash('sha256').update('fs-v1-'+seq).digest()
 const u=i=>(bytes.readUInt32LE(i)+.5)/2**32
 const account='C'+(1000+Math.floor(u(0)*150)),rare=u(4)<.025,r=u(8)
 const kind=rare?kinds[Math.floor(r*4)%3]:kinds[r<.30?0:r<.6?1:r<.94?2:r<.98?3:4]
 const cents=Math.round(100*(rare?Math.exp(11.15+Math.sqrt(-2*Math.log(u(12)))*Math.cos(2*Math.PI*u(16))):u(12)<.085?50000+100000*u(16):10+8990*u(16)))
 const reason=cents>=5000000&&kinds.indexOf(kind)<2?(kind==='TRANSFER'?'Large transfer':'Large withdrawal'):'Routine'
 return {seq,id:bytes.toString('hex',0,16),account,kind,cents,reason,received:seq}
}
const cache=new Map()
function overview(now=Math.floor(Date.now()/1000)){
 const rows=[],history=new Map()
 for(let i=now-599;i<=now;i++){
  let row=cache.get(i)
  if(!row){
   const e=event(i),past=[]
   for(let j=i-1;j>=i-1800&&past.length<5;j--){
    let prev=cache.get(j)||history.get(j); if(!prev){prev=event(j);history.set(j,prev)}
    if(prev.account===e.account)past.push(prev.cents)
   }
   row={...e,...score({...e,prior_cents:past})}
   cache.set(i,row)
  }
  rows.push(row)
 }
 for(const key of cache.keys())if(key<now-599||key>now)cache.delete(key)
 return {rows:rows.reverse(),model:info,source:'Cloud simulator',worker:true,now,last:now,pending:0}
}
module.exports={score,info,overview}
