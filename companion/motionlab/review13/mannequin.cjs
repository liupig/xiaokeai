// Reuse the studio's own mannequin geometry. Match the shorter bind offsets of this rig.
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const base=path.resolve(__dirname,'../../frontend/node_modules')
const build=require(path.join(base,'esbuild')).buildSync
const wd=path.resolve(__dirname,'../out/v13')
let code=fs.readFileSync(path.resolve(__dirname,'../review12/form.mjs'),'utf8')
for(const [before,after] of [
 ['../out/v12','../out/v13'],['动作参考底模-12/动作人台.glb','原创短舞-13/编舞人台.glb'],
 ['V(0,1.062,-.014)','V(0,1.063754,-.008961)'],['V(side*.084,0,0)','V(side*.084349,0,0)'],
 ['V(0,-.4576,-.0168)','V(side*.006712,-.457413,-.016442)'],
 ['V(0,-.4904,-.0648)','V(side*.006597,-.49035,-.064637)']]){
 if(!code.includes(before))throw Error(before)
 code=code.replace(before,after)
}
const outfile=path.join(wd,'mannequin.mjs')
build({bundle:true,format:'esm',nodePaths:[base],platform:'node',logLevel:'error',
 stdin:{contents:code,resolveDir:__dirname},outfile,
 define:{'import.meta.url':JSON.stringify(pathToFileURL(path.join(__dirname,'mannequin.cjs')).href)}})
import(pathToFileURL(outfile).href).catch(e=>{console.error(e);process.exitCode=1})
