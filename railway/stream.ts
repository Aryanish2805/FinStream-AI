import {Database} from 'bun:sqlite'
import {Kafka,logLevel} from 'kafkajs'
import crypto from 'node:crypto'
const db=new Database('/data/feed.db',{create:true})
db.exec('PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,account TEXT,cents INTEGER,body TEXT); CREATE INDEX IF NOT EXISTS past ON events(account,seq)')
const insert=db.prepare('INSERT OR IGNORE INTO events VALUES(?,?,?,?)')
const trim=db.prepare('DELETE FROM events WHERE seq<?')
const latest=db.query('SELECT seq,account,body FROM events ORDER BY seq DESC LIMIT 600')
const prior=db.query('SELECT cents FROM events WHERE account=? AND seq<? AND seq>=? ORDER BY seq DESC LIMIT 5')
const kinds=['TRANSFER','CASH_OUT','PAYMENT','CASH_IN','DEBIT']
function event(seq){
 const bytes=crypto.createHash('sha256').update('fs-v1-'+seq).digest()
 const u=i=>(bytes.readUInt32LE(i)+.5)/2**32
 const account='C'+(1000+Math.floor(u(0)*150)),rare=u(4)<.025,r=u(8)
 const kind=rare?kinds[Math.floor(r*4)%3]:kinds[r<.30?0:r<.6?1:r<.94?2:r<.98?3:4]
 const cents=Math.round(100*(rare?Math.exp(11.15+Math.sqrt(-2*Math.log(u(12)))*Math.cos(2*Math.PI*u(16))):u(12)<.085?50000+100000*u(16):10+8990*u(16)))
 const reason=cents>=5000000&&kinds.indexOf(kind)<2?(kind==='TRANSFER'?'Large transfer':'Large withdrawal'):'Routine'
 return {seq,id:bytes.toString('hex',0,16),account,kind,cents,reason,received:seq}
}
const now=()=>Math.floor(Date.now()/1000)
db.exec('CREATE TABLE IF NOT EXISTS minutes(minute TEXT PRIMARY KEY,body TEXT)')
const writeMinute=db.prepare('INSERT OR REPLACE INTO minutes VALUES(?,?)')
const trimMinutes=db.prepare("DELETE FROM minutes WHERE minute<datetime('now','-2 hours')")
const readMinutes=db.query('SELECT body FROM minutes ORDER BY minute DESC LIMIT 60')
const topic='transactions'
const kafka=new Kafka({clientId:'finstream',brokers:['finstream-ingest.railway.internal:9092'],logLevel:logLevel.ERROR})
const producer=kafka.producer()
const consumer=kafka.consumer({groupId:'sqlite-v1'})
const commit=db.transaction(messages=>{
 for(const m of messages){
  const body=m.value.toString(),e=JSON.parse(body)
  insert.run(e.seq,e.account,e.cents,body)
 }
 trim.run(now()-43200)
})
let status='starting',last=0
async function start(){
 const admin=kafka.admin()
 await admin.connect()
 await admin.createTopics({topics:[{topic,numPartitions:1,replicationFactor:1},{topic:'minutes',numPartitions:1,replicationFactor:1}],waitForLeaders:true})
 await admin.disconnect()
 await producer.connect()
 await consumer.connect()
 await consumer.subscribe({topics:[topic,'minutes'],fromBeginning:true})
 consumer.on(consumer.events.CRASH,()=>process.exit(1))
 await consumer.run({eachBatch:async({batch})=>{
  if(batch.topic==='minutes'){
   for(const m of batch.messages)writeMinute.run(m.key!.toString(),m.value!.toString())
   trimMinutes.run()
   console.log('Spark minutes persisted',batch.messages.length)
   return
  }
  commit(batch.messages)
  last=JSON.parse(batch.messages.at(-1)!.value!.toString()).seq
  status='streaming'
 }})
 let seq=latest.all().length?now():now()-2399
 for(;;){
  const end=now(),messages=[]
  while(seq<=end&&messages.length<300){
   const e=event(seq++)
   messages.push({key:e.id,value:JSON.stringify(e)})
  }
  if(messages.length)await producer.send({topic,messages})
  if(seq>end)await Bun.sleep(1000)
 }
}
setInterval(()=>console.log('Consumer health',status,'lag seconds',now()-last,'retained',db.query('SELECT count(*) n FROM events').get()),60000)
start().catch(e=>{console.error(e.message);process.exit(1)})
let cached='',at=0
Bun.serve({hostname:'0.0.0.0',port:Number(process.env.PORT||8080),fetch(req){
 const path=new URL(req.url).pathname
 if(req.method!=='GET')return new Response(null,{status:405})
 const ready=last>now()-30
 if(path==='/health')return Response.json({status,last,now:now(),ready},{status:ready?200:503})
 if(path==='/minutes')return Response.json({minutes:readMinutes.all().map((row:any)=>JSON.parse(row.body))})
 if(path!=='/window')return new Response(null,{status:404})
 if(!ready)return new Response(null,{status:503})
 if(at!==last){
  const rows=latest.all().map((r:any)=>({...JSON.parse(r.body),prior_cents:prior.all(r.account,r.seq,r.seq-1800).map((v:any)=>v.cents)}))
  cached=JSON.stringify(rows)
  at=last
 }
 return new Response(cached,{headers:{'Content-Type':'application/json','Cache-Control':'public,max-age=2'}})
}})
