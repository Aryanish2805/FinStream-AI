const fs=require('fs'),esbuild=require('esbuild')
const js=esbuild.buildSync({entryPoints:['main.jsx'],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text
const font=fs.readFileSync('../public/dm.woff2','base64')
const serif=fs.readFileSync('../public/fraunces.woff2','base64')
const html=(data='null')=>`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FinStream AI · Transaction monitoring</title><style>@font-face{font-family:Fraunces;src:url(data:font/woff2;base64,${serif});font-weight:100 900}@font-face{font-family:Inter;src:url(data:font/woff2;base64,${font});font-weight:100 900}${fs.readFileSync('style.css','utf8')}</style><body><div id="root"></div><script>window.snapshot=${data.replaceAll('<','\\u003c')};</script><script>${js.replace(/<\/script/gi,'<\\/script')}</script><template id="licenses">${fs.readFileSync('notices.txt','utf8').replaceAll('&','&amp;').replaceAll('<','&lt;')}</template></body></html>`
fs.writeFileSync('../index.html',html())
if(process.argv[2])fs.writeFileSync(process.argv[3],html(fs.readFileSync(process.argv[2],'utf8')))
