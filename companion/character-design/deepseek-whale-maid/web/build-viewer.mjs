import { build } from '../../../frontend/node_modules/vite/dist/node/index.js';
import vue from '../../../frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs';
import {fileURLToPath} from 'node:url';
const here = fileURLToPath(new URL('.', import.meta.url));
await build({root:here,configFile:false,publicDir:false,base:'./',plugins:[vue()],
  resolve:{alias:[{find:/^vue$/,replacement:fileURLToPath(new URL('../../../frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js',import.meta.url))},
    {find:/^three$/,replacement:fileURLToPath(new URL('../../../frontend/node_modules/three/build/three.module.js',import.meta.url))}]},
  build:{outDir:'site',target:'es2020',rollupOptions:{input:here+'viewer.html'}}});
