// Build the isolated orbit viewer without using or changing the main app build.
const path=require('path'),{pathToFileURL}=require('url')
const web=path.resolve(__dirname,'../../frontend')
;(async()=>{
 const {build}=await import(pathToFileURL(path.join(web,'node_modules/vite/dist/node/index.js')))
 await build({root:web,configFile:false,publicDir:false,logLevel:'error',base:'/',worker:{format:'es'},
  build:{target:'es2022',outDir:path.resolve(__dirname,'../out/v16/viewer'),copyPublicDir:false,emptyOutDir:false,
    rollupOptions:{input:path.join(web,'src/engine/stage.ts'),preserveEntrySignatures:'strict',
    output:{entryFileNames:'stage.js',chunkFileNames:'[name]-[hash].js',assetFileNames:'[name]-[hash].[ext]'}}}})
})().catch(e=>{console.error(e);process.exitCode=1})
