// Opt in only after an approved read-only HTTPS endpoint is available.
const {score,overview,info}=require('./score')
async function read(path){
 const origin=process.env.FINSTREAM_READ_ORIGIN
 if(!origin)return null
 const url=new URL(path,origin)
 if(url.protocol!=='https:')throw Error('HTTPS required')
 const result=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(3500)})
 if(!result.ok)throw Error('Source unavailable')
 return result.json()
}
async function windowData(){
 if(!process.env.FINSTREAM_READ_ORIGIN)return overview()
 try{
  const events=await read('/window')
  const now=Math.floor(Date.now()/1000)
  if(!Array.isArray(events)||!events.length||events.length>600||Math.abs(now-events[0].seq)>30)throw Error('Stale window')
  const rows=events.map((e,i)=>{
   if(!Number.isSafeInteger(e.seq)||e.received!==e.seq||(i&&events[i-1].seq<=e.seq)||
      !/^[a-f0-9]{32}$/.test(e.id)||!/^C[0-9]+$/.test(e.account)||
      !['Large transfer','Large withdrawal','Routine'].includes(e.reason))throw Error('Invalid event')
   const {id,seq,account,kind,cents,received,reason}=e
   return {id,seq,account,kind,cents,received,reason,...score(e)}
  })
  return {rows,model:info,source:'Kafka',worker:true,last:rows[0].seq,now,pending:0}
 }catch{
  console.warn('Private feed unavailable, using synthetic fallback')
  return {...overview(),source:'Simulator fallback'}
 }
}
async function minutes(){
 try{
  const data=await read('/minutes')
  if(Array.isArray(data?.minutes))return {enabled:true,minutes:data.minutes.slice(0,60)}
 }catch{console.warn('Spark summary unavailable')}
 return {enabled:false,minutes:[]}
}
module.exports={windowData,minutes}
