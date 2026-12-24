const input=document.querySelector('#query'),links=[...document.querySelectorAll('#results a')]
let visible=links,current=0
function select(index){
 current=visible.length?(index+visible.length)%visible.length:0
 links.forEach(link=>link.classList.toggle('active',link===visible[current]))
}
function filter(){
 const key=input.value.trim().toLowerCase()
 visible=links.filter(link=>{
  link.hidden=!(link.textContent+' '+link.dataset.tags).toLowerCase().includes(key)
  return !link.hidden
 })
 document.querySelector('#empty').hidden=!!visible.length
 select(0)
}
input.addEventListener('input',filter)
links.forEach(link=>{
 for(const event of ['mouseenter','focus'])link.addEventListener(event,()=>select(visible.indexOf(link)))
})
const menu=document.querySelector('.menu')
function toggleMenu(open){
 menu.setAttribute('aria-expanded',String(open))
 document.querySelector('nav').classList.toggle('open',open)
}
menu.onclick=()=>toggleMenu(menu.getAttribute('aria-expanded')!=='true')
document.addEventListener('click',e=>{if(!e.target.closest('nav'))toggleMenu(false)})
document.addEventListener('keydown',e=>{
 if(e.metaKey||e.ctrlKey||e.altKey||e.isComposing)return
 if(e.key==='Escape'){toggleMenu(false);input.value='';filter();input.blur();return}
 if(e.target!==input&&/^[1-4]$/.test(e.key)&&!links[+e.key-1].hidden){links[+e.key-1].click();return}
 if(e.key==='/'&&e.target!==input){e.preventDefault();input.focus();return}
 if(e.key==='ArrowDown'||e.key==='ArrowUp'){
   e.preventDefault();input.focus();select(current+(e.key==='ArrowDown'?1:-1))
 }else if(e.key==='Enter'&&(e.target===input||e.target===document.body)){e.preventDefault();visible[current]?.click()}
})
const motion=document.querySelector('#motion')
function pause(stop){
 document.body.classList.toggle('paused',stop)
 motion.title=(stop?'Play':'Pause')+' background'
 motion.setAttribute('aria-label',motion.title)
 motion.querySelector('path').setAttribute('d',stop?'M8 5v14l11-7Z':'M9 6v12m6-12v12')
}
const preference=matchMedia('(prefers-reduced-motion: reduce)')
pause(preference.matches)
preference.addEventListener('change',e=>pause(e.matches))
motion.onclick=()=>pause(!document.body.classList.contains('paused'))
