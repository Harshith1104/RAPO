import {defineConfig} from 'vite';
export default defineConfig({base:'/markowitz-assets/',cacheDir:'../../outputs/rama_live_markowitz_qualification/v1/vite-cache',
 server:{host:'127.0.0.1',port:5173,strictPort:true,proxy:{'/api':{target:'http://127.0.0.1:8000',changeOrigin:true,ws:true}}},
 build:{outDir:'../../outputs/rama_live_markowitz_qualification/v1/web',emptyOutDir:true,rollupOptions:{input:'live-markowitz.html'}}});
