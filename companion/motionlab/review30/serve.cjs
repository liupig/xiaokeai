// Local review stage. Compile the same engine modules as the app, serve only the review files.
const path=require('node:path'),fs=require('node:fs'),http=require('node:http'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..'), frontend=path.join(root,'frontend');
const out=path.resolve(__dirname,'../out/v30/viewer');
const pack=require('../../assets/motions/xiaokeai-original/manifest.json');
const port=18330,host='127.0.0.1';
const model='深蓝鲸女仆·灵动呆毛-PMX';
const files=new Map();
function add(url,p){files.set(url,path.resolve(p))}
function folder(url,dir,re){
 for(const e of fs.readdirSync(dir,{withFileTypes:true})){
   const p=path.join(dir,e.name),q=url+'/'+e.name;
   if(e.isDirectory())folder(q,p,re);
   if(e.isFile()&&re.test(e.name))add(q,p);
 }
}
async function build(){
 const {build}=await import(pathToFileURL(path.join(frontend,'node_modules/vite/dist/node/index.js')));
 await build({configFile:false,root:frontend,publicDir:false,logLevel:'error',resolve:{dedupe:['three','three-stdlib']},
   build:{outDir:out,emptyOutDir:false,target:'es2022',minify:'esbuild',rollupOptions:{
     input:path.join(__dirname,'show.js'),output:{entryFileNames:'show.js',chunkFileNames:'[name].js'}
   }}});
}
function serve(){
 add('/',path.join(__dirname,'index.html'));
 folder('',out,/\.js$/);
 folder('/assets/models/'+model,path.join(root,'assets/models',model),/\.(?:png|pmx|json|bin|jpg|webp)$/i);
 for(const row of pack.motions.filter(r=>r.props.length)){
   const file='/assets/motions/'+pack.pack+'/'+row.file;
   add(file,path.join(root,file));
 }
 add('/assets/motions/idle-breathing.xkmotion',path.join(root,'assets/motions/idle-breathing.xkmotion'));
 for(const name of ['ammo.wasm.js','ammo.wasm.wasm'])add('/libs/'+name,path.join(frontend,'public/libs',name));
 const types={'.html':'text/html; charset=utf-8','.png':'image/png','.js':'text/javascript','.json':'application/json','.wasm':'application/wasm','.jpg':'image/jpeg'};
 http.createServer((req,res)=>{
   if(!['GET','HEAD'].includes(req.method)||req.headers.host!==host+':'+port){res.writeHead(403);return res.end()}
   let p;try{p=decodeURIComponent(req.url.split('?')[0])}catch{res.writeHead(400);return res.end()}
   if(p==='/favicon.ico'){res.writeHead(204);return res.end()}
   const file=files.get(p);
   if(!file||!fs.existsSync(file)){res.writeHead(404);return res.end()}
   res.writeHead(200,{'Content-Type':types[path.extname(file)]||'application/octet-stream',
     'Content-Length':fs.statSync(file).size,'Cache-Control':'no-store','Cross-Origin-Resource-Policy':'same-origin'});
   if(req.method==='HEAD')return res.end();
   fs.createReadStream(file).on('error',()=>res.destroy()).pipe(res);
 }).listen(port,host,()=>console.log('http://'+host+':'+port));
}
(async()=>{
 if(!process.argv.includes('--serve'))await build();
 if(!process.argv.includes('--build'))serve()
})().catch(err=>{console.error(err);process.exitCode=1});
