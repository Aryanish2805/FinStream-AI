const {windowData,minutes}=require('../stream')
const {get,put}=require('@vercel/blob')
const {randomBytes,createHash}=require('node:crypto')
const {score,info}=require('../score')
const limits=new Map()
function allowed(ip){
 const slot=Math.floor(Date.now()/60000)
 if(limits.size>10000)limits.clear()
 const old=limits.get(ip)
 const n=old?.slot===slot?old.n+1:1
 limits.set(ip,{slot,n})
 return n<=20
}
const filename=key=>'reviews/'+createHash('sha256').update(key).digest('hex')+'.json'
const read=path=>get(path,{access:'private',useCache:false})
async function api(req,res){
 const route=req.query.route
 const send=(code,data)=>res.status(code).json(data)
 res.setHeader('Cache-Control','private, no-store')
 if(req.method==='GET'){
  if(route==='overview'){
   res.setHeader('Cache-Control','public, max-age=0, s-maxage=3')
   return send(200,await windowData())
  }
  if(route==='model')return send(200,info)
  if(route==='health'){
   await read('reviews/healthcheck.json')
   return send(200,{status:'ok',model:info.version,store:'available',time:Date.now()})
  }
  if(route==='minutes')return send(200,await minutes())
  if(route==='warehouse')return send(200,{enabled:false})
  if(route!=='reviews')return send(404,{error:'Not found'})
 }else if(req.method!=='POST')return send(405,{error:'Unsupported method'})
 if(req.method==='POST'){
  if(!req.headers['content-type']?.startsWith('application/json')||!req.body||JSON.stringify(req.body).length>1024)return send(400,{error:'Invalid JSON request'})
  if(route==='score'){
   try{return send(200,score(req.body))}catch{return send(422,{error:'Invalid transaction'})}
  }
 }
 if(!allowed(req.headers['x-real-ip']||req.socket?.remoteAddress))return send(429,{error:'Try again in a minute'})
 if(route==='workspace'&&req.method==='POST'){
  const key=randomBytes(32).toString('hex')
  await put(filename(key),'[]',{access:'private',addRandomSuffix:false,contentType:'application/json'})
  return send(201,{key,ids:[]})
 }
 if(route!=='reviews')return send(404,{error:'Not found'})
 const key=/^Bearer ([a-f0-9]{64})$/.exec(req.headers.authorization||'')?.[1]
 if(!key)return send(401,{error:'Workspace key required'})
 const path=filename(key),record=await read(path)
 if(!record)return send(401,{error:'Unknown workspace key'})
 const ids=await new Response(record.stream).json()
 if(req.method==='GET')return send(200,{ids})
 const {id,checked}=req.body
 if(typeof id!=='string'||!/^[a-f0-9]{32}$/.test(id)||typeof checked!=='boolean')return send(422,{error:'Invalid review'})
 const updated=ids.filter(x=>x!==id)
 if(checked)updated.push(id)
 if(updated.length>5000)return send(409,{error:'Workspace is full'})
 await put(path,JSON.stringify(updated),{access:'private',allowOverwrite:true,ifMatch:record.blob.etag,addRandomSuffix:false,contentType:'application/json'})
 return send(200,{ids:updated})
}
module.exports=async(req,res)=>{
 const start=Date.now()
 try{await api(req,res)}catch(error){
  const conflict=error.name==='BlobPreconditionFailedError'
  console.error('Request failed',error.name)
  res.status(conflict?409:503).json({error:conflict?'Updated elsewhere. Retry.':'Service unavailable'})
 }finally{console.log(JSON.stringify({endpoint:String(req.query.route).slice(0,24),status:res.statusCode,ms:Date.now()-start}))}
}
