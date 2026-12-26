const path=require('node:path'),{pathToFileURL}=require('node:url')
const base=path.resolve(__dirname,'../../frontend/node_modules')
const build=require(path.join(base,'esbuild')).buildSync
const wd=path.resolve(__dirname,'../out/v12')
const common={bundle:true,format:'esm',nodePaths:[base],logLevel:'error'}
if(process.argv[2]==='app'){
 build({...common,entryPoints:[path.join(__dirname,'app.js')],outfile:path.join(wd,'app.js'),platform:'browser',minify:true,legalComments:'inline'})
}else{
 const outfile=path.join(wd,'form.mjs')
 build({...common,entryPoints:[path.join(__dirname,'form.mjs')],outfile,platform:'node',define:{'import.meta.url':JSON.stringify(pathToFileURL(path.join(__dirname,'form.mjs')).href)}})
 import(pathToFileURL(outfile).href).catch(e=>{console.error(e);process.exitCode=1})
}
