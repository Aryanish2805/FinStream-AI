const test=require('node:test'),assert=require('node:assert/strict')
const {windowData,minutes}=require('./stream')
test('Kafka input, scoring and fallback',async t=>{
 const now=Math.floor(Date.now()/1000)
 process.env.FINSTREAM_READ_ORIGIN='https://example.invalid'
 const e={id:'a'.repeat(32),seq:now,received:now,kind:'TRANSFER',cents:500,account:'C1001',reason:'Routine',prior_cents:[]}
 t.mock.method(global,'fetch',async url=>Response.json(url.pathname==='/window'?[e]:{minutes:[{transactions:60}]}))
 const d=await windowData()
 assert.equal(d.source,'Kafka')
 assert.equal(typeof d.rows[0].score,'number')
 assert.equal((await minutes()).minutes[0].transactions,60)
 e.received=e.seq=now-60
 assert.equal((await windowData()).source,'Simulator fallback')
 delete process.env.FINSTREAM_READ_ORIGIN
 assert.equal((await windowData()).source,'Cloud simulator')
})
