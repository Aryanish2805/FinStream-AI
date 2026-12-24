import TubesBackground from "./TubesBackground"
import React,{useState as state,useEffect as effect} from 'react'
import {createRoot} from 'react-dom/client'
import {Sun,Moon,Layers,ArrowDownLeft,CreditCard,ArrowUpFromLine,Landmark,ChartPie,LayoutDashboard,ArrowLeftRight,ShieldAlert,Activity,BrainCircuit,Download,Search,ArrowUpRight,ChevronRight,ChevronLeft,Pause,Play,X,Wallet,ScanLine,Menu,CheckCircle2,Flag,ChartNoAxesCombined,Radio,Database} from 'lucide-react'
const hosted=!!window.snapshot && location.protocol!=="file:"
const offline=!!window.snapshot&&!hosted
function guestMarks(){try{return JSON.parse(localStorage.getItem('fs-checked')||'[]')}catch{return []}}
async function request(route,key,body){
 const res=await fetch('/api/'+route,{method:body?'POST':'GET',headers:{...(key?{Authorization:'Bearer '+key}:{}),...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(15000)})
 const data=await res.json()
 if(!res.ok)throw Error(data.error||'Unable to sync')
 return data
}
function Workspace({token,close,session}){
 const [key,setKey]=state(''),[error,message]=state(''),[busy,wait]=state(false),[reveal,show]=state(false)
 async function auth(create){
  wait(true);message('')
  try{
   const result=create?await request('workspace',null,{}):await request('reviews',key.trim())
   session(result.key||key.trim(),result.ids)
   show(create)
  }catch(e){message(e.message)}finally{wait(false)}
 }
 return <div className="shade"><aside role="dialog" aria-label="Review workspace" className="workspace">
 <header><h3>Review workspace</h3><button aria-label="Close" disabled={busy} onClick={close}><X/></button></header>
 {token?<><p>Signed in. Review marks are stored privately. Save your key before leaving. Anyone with this key can access your marks.</p>
 <input readOnly aria-label="Workspace key" type={reveal?'text':'password'} value={token} onFocus={e=>e.target.select()}/>
 <button onClick={()=>show(!reveal)}>{reveal?'Hide key':'Show key'}</button> <button onClick={()=>{session('',guestMarks());setKey('');show(false)}}>Sign out</button></>:<>
 <p>Use a private key to sync review marks across devices. Guest marks stay on this device. You will need the key again after reloading.</p>
 <form onSubmit={e=>{e.preventDefault();auth(false)}}><input required type="password" aria-label="Workspace key" placeholder="Paste workspace key" value={key} autoComplete="off" onChange={e=>setKey(e.target.value)}/>
 <button className="primary" disabled={busy}>Sign in</button></form><p>New here? Create a workspace and save its key. Lost keys cannot be recovered.</p>
 <button disabled={busy} onClick={()=>auth(true)}>Create workspace</button></>}
 <p role="status">{busy?'Connecting…':error}</p></aside></div>
}
const nav=[['Overview',LayoutDashboard],['Transactions',ArrowLeftRight],['Review queue',ShieldAlert],['Model performance',BrainCircuit],['Pipeline health',Activity]]
const colors=['#978e81','#b3bfc1','#777f83','#d9c9af','#595f66']
const kinds=['TRANSFER','CASH_OUT','PAYMENT','CASH_IN','DEBIT']
const label=s=>s[0]+s.slice(1).toLowerCase().replace('_',' ')
const pct=x=>(100*x).toFixed(1)+'%'
const num=x=>x.toLocaleString('en-IN',{maximumFractionDigits:2})
const clock=x=>new Date(x*1000).toLocaleTimeString('en-GB')
const sum=rows=>rows.reduce((s,r)=>s+r.cents/100,0)
function exportRows(rows){
 const keys=['id','account','kind','cents','score','review','unusual','reason','received']
 const quote=v=>'"'+String(v).replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"'
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([[keys.join(','),...rows.map(r=>keys.map(k=>quote(r[k])).join(','))].join('\r\n')],{type:'text/csv'}))
 a.download='finstream-transactions.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function Trend({rows,unit}){
 const [metric,set]=state('Volume'),[hover,over]=state(null)
 const size=Math.max(1,Math.ceil(rows.length/30)),groups=[]
 for(let i=0;i<rows.length;i+=size)groups.unshift(rows.slice(i,i+size))
 const values=groups.map(g=>metric==='Volume'?sum(g):g.filter(r=>r.review).length)
 const max=Math.max(...values,1),step=metric==='Volume'?Math.pow(10,Math.floor(Math.log10(max))-1):1
 const top=Math.ceil(max/(4*step))*4*step
 const pt=values.map((v,i)=>[i*600/Math.max(1,values.length-1),174-v/top*168])
 const line=pt.map(([x,y],i)=>i?'C'+(x+pt[i-1][0])/2+' '+pt[i-1][1]+' '+(x+pt[i-1][0])/2+' '+y+' '+x+' '+y:'M0 '+y).join(' ')
 const idx=hover===null?pt.length-1:Math.min(pt.length-1,hover)
 return <article className="trend"><header><h3><ChartNoAxesCombined/>Transaction activity</h3><select value={metric} onChange={e=>set(e.target.value)}><option>Volume</option><option>Reviews</option></select></header>
 <small>{size} events per group · oldest to newest</small>
 <div className="plot" onMouseLeave={()=>over(null)} onPointerMove={e=>{const r=e.currentTarget.getBoundingClientRect();over(Math.max(0,Math.round((e.clientX-r.left)/r.width*(pt.length-1))))}}>
 {[4,3,2,1,0].map(i=>{let n=top*i/4;return <div key={i} className="grid" style={{top:(174-i*42)/1.8+'%'}}><small>{n>=1000?+(n/1000).toFixed(1)+'k':+n.toFixed(1)}</small></div>})}
 {pt.length>0&&<><svg viewBox="0 0 600 180" preserveAspectRatio="none"><defs><linearGradient id="fade" x2="0" y2="1"><stop stopColor="var(--soft)" stopOpacity=".32"/><stop offset="1" stopColor="var(--soft)" stopOpacity=".015"/></linearGradient></defs>
 <path d={line+' L600 174 H0 Z'} fill="url(#fade)"/><path d={line} className="curve" stroke="var(--accent)" strokeWidth="2.6" fill="none" vectorEffect="non-scaling-stroke"/></svg>
 <div className="pointer" style={{left:pt[idx][0]/6+'%',top:pt[idx][1]/1.8+'%'}}>{hover!==null&&<strong>{metric==='Volume'?unit:''}{num(values[idx])}</strong>}</div></>}
 </div><footer>{[0,.5,1].map(f=><small key={f}>{groups.length?'#'+groups[Math.round(f*(groups.length-1))][0].seq:'—'}</small>)}</footer></article>
}
function Mix({rows,pick}){
 const [active,highlight]=state(-1)
 let start=0
 const data=kinds.map((k,i)=>{let n=rows.filter(r=>r.kind===k).length,frac=n/(rows.length||1)*100
 const arc=(active<0||active===i?colors[i]:colors[i]+'49')+' '+start+'% '+(start+=frac)+'%';return {k,n,arc,i}})
 return <article><h3><ChartPie/>Transaction mix</h3><small>Choose a type to inspect</small><div className="mix">
 <div className="ring" style={{background:rows.length?'conic-gradient('+data.map(x=>x.arc).join(',')+')':'#ddd'}}><div><b>{active<0?rows.length:pct(data[active].n/(rows.length||1))}</b><small>{active<0?'Events':label(kinds[active])}</small></div></div>
 <div>{data.map(({k,n,i})=><button key={k} onMouseEnter={()=>highlight(i)} onMouseLeave={()=>highlight(-1)} onFocus={()=>highlight(i)} onBlur={()=>highlight(-1)} onClick={()=>pick(k)}><i style={{background:colors[i]}}/>{label(k)}<b>{n}</b></button>)}</div></div></article>
}
function Details({row,close,unit,done,toggle,token,sync}){
 effect(()=>{const fn=e=>e.key==='Escape'&&close();window.addEventListener('keydown',fn);return()=>window.removeEventListener('keydown',fn)},[])
 const drivers=Object.entries(row.shap).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
 return <div className="shade" onClick={close}><aside role="dialog" aria-label="Transaction details" onClick={e=>e.stopPropagation()}>
 <header><h3>Transaction details</h3><button aria-label="Close" onClick={close}><X/></button></header><p className="mono">{row.id}</p>
 <h1>{unit}{num(row.cents/100)}</h1><p>{row.account} · {label(row.kind)} · {clock(row.received)}</p>
 <div className="line">XGBoost risk score<b>{pct(row.score)}</b></div>
 <div className="line">Isolation Forest<b>{row.unusual?'Unusual':'Typical'}</b></div>
 <div className="line">Rule check<b>{row.reason}</b></div>
 <h3>What influenced this score?</h3><p>SHAP contributions in log-odds. Orange raises the score, teal lowers it.</p>
 {drivers.slice(0,5).map(([name,value])=><div className="driver" key={name}><header>{name}<b>{value>0?'+':''}{value.toFixed(3)}</b></header><div><i style={{width:Math.abs(value)/(Math.abs(drivers[0][1])||1)*100+'%',background:value>0?'#eb944b':'#058375'}}/></div></div>)}
 <button className="primary" disabled={sync==='Saving…'} onClick={toggle}>{done?'Reopen case':'Mark as checked'}</button><p>{sync||(token?'Private workspace':'Review status is saved in this browser only.')}</p></aside></div>
}
function Health({d,paused,failed}){
 const [info,set]=state({})
 effect(()=>{if(offline||paused||(hosted&&d.source!=='Kafka'))return
 let active=true
 function update(){for(let key of ['minutes','warehouse'])fetch('/api/'+key,{signal:AbortSignal.timeout(10000)}).then(r=>r.ok?r.json():Promise.reject()).then(body=>{if(active)set(s=>({...s,[key]:body}))}).catch(()=>active&&set(s=>({...s,[key]:null})))}
 update();let t=setInterval(update,15000);return()=>{active=false;clearInterval(t)}},[paused,d.source])
 let spark=hosted&&d.source!=='Kafka'?null:info.minutes?.minutes?.[0],wh=info.warehouse
 return <article><h3>Observed pipeline signals</h3><p>Based on application responses and stored events. Service processes are not probed directly.</p>
 {[[hosted?'Cloud API':'FastAPI',offline?'Offline snapshot':failed?'Unreachable':paused?'Paused':'Responding'],[d.source+' input',d.last?Math.max(0,d.now-d.last)+'s since receipt':'No live input'],['Model worker',snapshot?'Saved scores':d.worker?d.pending+' waiting':'Stopped'],['Spark • latest minute',spark?spark.minute_utc+' UTC':hosted&&(d.source!=='Kafka'||!info.minutes?.enabled)?'Not connected':offline?'Offline':info.minutes===null?'Unavailable':info.minutes?'No snapshot':'Checking'],['ClickHouse',wh?.enabled?wh.customers.length+' top accounts returned':hosted?'Not connected':offline?'Offline':wh===null?'Unavailable':wh?'Disabled':'Checking']].map(([a,b])=><div className="line" key={a}>{a}<b>{b}</b></div>)}
 {wh?.enabled&&<><h3>Warehouse · top accounts</h3>{wh.customers.map(r=><div className="line" key={r.account}>{r.account}<b>₹{num(Number(r.total_paise)/100)}</b></div>)}</>}</article>
}
function Kind({type}){
 const i=kinds.indexOf(type),Icon=[ArrowUpRight,ArrowUpFromLine,CreditCard,ArrowDownLeft,Landmark][i]||ArrowLeftRight
 return <span className="kind"><Icon size={14} style={{color:colors[i]}}/>{label(type)}</span>
}
function Spark({rows,index}){
 const data=rows.slice().reverse(),step=Math.max(1,Math.floor(data.length/15)),values=[]
 for(let i=0;i+step<=data.length;i+=step){
  const part=data.slice(i,i+step)
  values.push(index===0?new Set(part.map(x=>x.account)).size:index===1?sum(part):part.filter(x=>index===2?x.review:x.unusual).length)
 }
 if(values.length<2)return null
 const low=Math.min(...values),span=Math.max(...values)-low||1
 const path=values.map((v,i)=>(i?'L':'M')+i*88/(values.length-1)+' '+(26-(v-low)*23/span)).join(' ')
 return <svg className="spark" viewBox="0 0 88 30" aria-hidden="true"><defs><linearGradient id={'mini'+index} x2="0" y2="1"><stop stopColor="currentColor" stopOpacity=".34"/><stop offset="1" stopColor="currentColor" stopOpacity="0"/></linearGradient></defs><path d={path+' L88 30 H0 Z'} fill={'url(#mini'+index+')'}/><path d={path} stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinejoin="round"/></svg>
}
function App(){
 const [light,theme]=state(()=>{try{return localStorage.getItem('fs-label-mode')==='light'}catch{return false}})
 effect(()=>{document.body.classList.toggle('light',light);try{localStorage.setItem('fs-label-mode',light?'light':'dark')}catch{}},[light])

 const [d,data]=state(window.snapshot),[failed,fail]=state(false),[paused,pause]=state(false),[page,go]=state(()=>Math.max(0,['overview','transactions','review','model','health'].indexOf(location.hash.slice(1)))),[mobile,menu]=state(false),[row,open]=state(null),[count,limit]=state(600),[q,search]=state(''),[filter,choose]=state('All types'),[status,change]=state('All scores'),[offset,move]=state(0)
 const [saved,save]=state(guestMarks),[token,login]=state(''),[workspace,showWorkspace]=state(false),[sync,setSync]=state('')
 const snapshot=d?.source==='Snapshot'
 function session(key,ids){login(key);save(ids);setSync('')}
 async function toggle(){
  const checked=!saved.includes(row.id)
  if(token){
   setSync('Saving…')
   try{save((await request('reviews',token,{id:row.id,checked})).ids);setSync('Saved to private workspace')}
   catch(e){setSync('Could not save. '+e.message)}
  }else{
   const updated=checked?[...saved,row.id]:saved.filter(id=>id!==row.id)
   save(updated)
   try{localStorage.setItem('fs-checked',JSON.stringify(updated))}catch{setSync('Only saved until reload')}
  }
 }
 effect(()=>{setSync('')},[row])
 effect(()=>{if(offline||paused)return
 let active=true,t
 async function load(){if(document.hidden){t=setTimeout(load,5000);return}try{const res=await fetch('/api/overview',{signal:AbortSignal.timeout(8000)});if(!res.ok)throw Error();const v=await res.json();if(active){data(v);fail(false)}}catch{if(active)fail(true)}finally{if(active)t=setTimeout(load,hosted?10000:3000)}}
 load();return()=>{active=false;clearTimeout(t)}},[paused])
 if(!d)return <main><h2>{failed?'Unable to reach FastAPI. Retrying…':'Loading FinStream…'}</h2></main>
 const rows=d.rows.slice(0,count),review=rows.filter(r=>r.review),unit=d.source==='PaySim'?'':'₹',md=d.model
 const result=(page===2?review:rows).filter(r=>(filter==='All types'||r.kind===filter)&&[r.account,r.id].some(x=>x.toLowerCase().includes(q.trim().toLowerCase()))&&(status==='All scores'||(status==='Review'?r.review:status==='Unusual'?r.unusual:status==='Checked'?saved.includes(r.id):!saved.includes(r.id))))
 const size=page===0?6:15,start=Math.min(offset,Math.max(0,Math.floor((result.length-1)/size)*size))
 function navigate(i,k='All types'){if(hosted)history.replaceState(null,'','#'+['overview','transactions','review','model','health'][i]);go(i);menu(false);choose(k);move(0);search('');change('All scores');window.scrollTo(0,0)}
 const summary=[['Transactions',rows.length,ArrowLeftRight,'Scored events'],['Total volume',unit+num(Math.round(sum(rows))),Wallet,'In selected window'],['Flagged for review',review.length,Flag,'Score ≥ '+pct(md.threshold)],['Anomalies',rows.filter(r=>r.unusual).length,ScanLine,'Isolation Forest']]
 return <>
 {mobile&&<div className="shade" onClick={()=>menu(false)}/>}
 <nav className={mobile?'show':''}><div className="brand"><div><svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="3"><path d="M2 11Q10 4 17 10T31 9M2 17Q10 10 17 16T31 15M2 23Q10 16 17 22T31 21"/></svg></div>{hosted?<a href="./" style={{color:'inherit',textDecoration:'none',margin:0}}>FinStream <em>AI</em></a>:<>FinStream <em>AI</em></>}</div>
 <small>WORKSPACE</small>{nav.map(([name,Icon],i)=><button className={page===i?'active':''} key={i} aria-current={page===i?"page":undefined} onClick={()=>navigate(i)}><Icon size={18}/>{name}{i===2&&<b>{review.length}</b>}</button>)}
 {(!offline||hosted)&&<a className="lab" target="_blank" rel="noopener" href={hosted?'/evaluation.html':'/evaluation'}><BrainCircuit size={19}/>Threshold lab<ArrowUpRight size={16}/></a>}{hosted&&<button className="account" disabled={sync==="Saving…"} onClick={()=>{menu(false);showWorkspace(true)}}>{token?"My workspace":"Sign in"}</button>}<div className="profile"><strong>AR</strong><div>Aryanish Rathore<small>Data engineering</small></div></div></nav>
 <main><header className="top"><button className="burger" aria-label="Menu" onClick={()=>menu(true)}><Menu/></button><div className="crumb">Monitoring <ChevronRight size={14}/> <b>{nav[page][0]}</b></div>
 <div className="tools"><span className={'live '+(offline?'sample':failed||paused||!d.worker||!d.last||d.now-d.last>30?'muted':'')}><i/>{offline?'Synthetic demo':snapshot?(failed?'Offline snapshot':'Connecting…'):failed?'Disconnected':paused?'Paused':!d.worker?'Scoring stopped':d.source==='PaySim'?'Historical data':!d.last||d.now-d.last>30?'Feed idle':'Live · '+d.source}</span>
 {!offline&&<button className="outline" onClick={()=>pause(!paused)}>{paused?<Play/>:<Pause/>}{paused?'Resume':'Pause'}</button>}<button className="mode" aria-label={light?'Dark mode':'Light mode'} title={light?'Dark mode':'Light mode'} onClick={()=>theme(!light)}>{light?<Moon/>:<Sun/>}</button></div></header>
 <div className="content"><TubesBackground className="title"><div><h1>{page===0?'Risk overview':nav[page][0]}</h1>
 <small>{page<3?(snapshot?'Simulated snapshot':d.source==='PaySim'?'Historical import':'Simulated stream')+' · '+rows.length+' latest scored events · '+clock(d.now):page===3?md.source+' · Held-out evaluation':'Latest available observations'}</small></div>
 {page<3&&<div className="tools"><select aria-label="Window" value={count} onChange={e=>{limit(+e.target.value);move(0)}}>{[100,300,600].map(n=><option key={n} value={n}>Last {n}</option>)}</select><button className="primary" disabled={!result.length} onClick={()=>exportRows(result)}><Download/>Export CSV</button></div>}</TubesBackground>
 {page===0&&<><section>{summary.map(([name,value,Icon,hint],i)=><button key={i} className={'stat s'+i} onClick={()=>{navigate(i===2?2:1);if(i===3)change('Unusual')}} title={['Browse transactions · chart shows distinct accounts per group','Inspect amounts','Open flagged transactions','Inspect unusual transactions'][i]}><header><span className="icon"><Icon size={18}/></span>{name}<ArrowUpRight className="jump"/></header><b className="big">{value}</b><small>{hint}</small><Spark rows={rows} index={i}/></button>)}</section>
 {rows.length>0&&rows[0].seq<8000&&<p className="cold">New accounts have limited history. Isolation Forest may flag more anomalies during startup.</p>}<div className="charts"><Trend rows={rows} unit={unit}/><Mix rows={rows} pick={k=>navigate(1,k)}/></div></>}
 {page<3&&<article className="table"><header><h3><Radio/>{page===2?'Model flags':'Transaction feed'}</h3><div className="tools">
 <label><Search size={15}/><input aria-label="Search" placeholder="Account or ID" value={q} onChange={e=>{search(e.target.value);move(0)}}/></label>
 <select aria-label="Type" value={filter} onChange={e=>{choose(e.target.value);move(0)}}><option>All types</option>{kinds.map(k=><option key={k} value={k}>{label(k)}</option>)}</select>
 <select aria-label="Status" value={status} onChange={e=>{change(e.target.value);move(0)}}>{['All scores','Review','Unusual','Checked','Unchecked'].map(k=><option key={k}>{k}</option>)}</select></div></header>
 <div className="scroll"><table><thead><tr>{['Transaction','Account','Type','Amount','Risk score','Status','Received',''].map(k=><th key={k}>{k}</th>)}</tr></thead>
 <tbody>{result.slice(start,start+size).map(r=><tr tabIndex={0} key={r.id} onClick={()=>open(r)} onKeyDown={e=>e.key==='Enter'&&open(r)}>
 <td className="mono">{r.id.slice(0,9)}</td><td>{r.account}</td><td><Kind type={r.kind}/></td><td>{unit}{num(r.cents/100)}</td><td><span className="bar"><i style={{width:pct(r.score),background:r.review?'#ed8841':'#119985'}}/></span>{pct(r.score)}</td>
 <td><span className={'pill '+(r.review?'warn':'')}>{r.review?'Review':'Below threshold'}</span>{saved.includes(r.id)&&<CheckCircle2 size={14}/>}</td><td>{clock(r.received)}</td><td><ChevronRight size={15}/></td></tr>)}</tbody></table></div>
 <footer><small>{result.length?(start+1)+'–'+Math.min(start+size,result.length)+' of '+result.length:'No matching events'}</small><div className="tools"><button aria-label="Previous" disabled={!start} onClick={()=>move(start-size)}><ChevronLeft/></button><button aria-label="Next" disabled={start+size>=result.length} onClick={()=>move(start+size)}><ChevronRight/></button></div></footer></article>}
 {page===3&&<><section>{['precision','recall','f1','roc_auc'].map((k,i)=><article key={k}>{['Precision','Recall','F1 score','ROC-AUC'][i]}<b className="big">{pct(md.metrics[k])}</b></article>)}</section>
 <article><h3>XGBoost · {num(md.splits[2])} test events</h3><p>These benchmark results apply to the indicated dataset. Scores are uncalibrated.</p>
 {['Correctly cleared','False alerts','Missed cases','Detected cases'].map((k,i)=><div className="line" key={k}>{k}<b>{num(md.confusion.flat()[i])}</b></div>)}
 {(!offline||hosted)&&<a href={hosted?'./evaluation.html':'/evaluation'} target="_blank" rel="noopener">Explore thresholds ↗</a>}</article></>}
 {page===4&&<Health d={d} paused={paused} failed={failed}/>}
 </div></main>
 {row&&<Details row={row} close={()=>open(null)} unit={unit} done={saved.includes(row.id)} toggle={toggle} token={token} sync={sync}/>}
 {workspace&&<Workspace token={token} close={()=>showWorkspace(false)} session={session}/>}
 </>
}
createRoot(document.getElementById('root')).render(<App/>)
