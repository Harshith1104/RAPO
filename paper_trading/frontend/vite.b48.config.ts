import {defineConfig,mergeConfig} from 'vite';
import previous from './vite.b47.config.ts';
export default mergeConfig(previous,defineConfig({plugins:[{name:'b48-evidence-only',transformIndexHtml(){return [{tag:'script',attrs:{type:'module',src:'/src/b48-addon.tsx'},injectTo:'body' as const}]}}]}));
