import {defineConfig} from 'vite';
import {resolve} from 'node:path';
export default defineConfig({
 cacheDir:'../../outputs/btp_strategy_demo/v1/vite-cache',
 server:{host:'127.0.0.1',port:5176,strictPort:true,proxy:{'/api':{target:'http://127.0.0.1:8036',changeOrigin:true}}},
 build:{outDir:'../../outputs/btp_strategy_demo/v1/web',emptyOutDir:false,rollupOptions:{input:resolve(import.meta.dirname,'strategies.html')}}
});
