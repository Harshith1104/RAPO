// Additive HTML composition: preserve all prior sealed HTML and source files.
import {mergeConfig,defineConfig} from 'vite';
import original from './vite.config';
export default mergeConfig(original,defineConfig({plugins:[{
 name:'b47-readonly-research',
 transformIndexHtml(){return [{tag:'script',attrs:{type:'module',src:'/src/b47-addon.tsx'},injectTo:'body' as const}]},
}]}));
