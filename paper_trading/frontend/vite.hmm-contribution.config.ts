import {defineConfig} from 'vite';
import {resolve} from 'node:path';
export default defineConfig({base:'/contribution-web/',cacheDir:'../../outputs/btp_hmm_markowitz_contribution/v1/vite-cache',
 build:{outDir:'../../outputs/btp_hmm_markowitz_contribution/v1/web',emptyOutDir:false,rollupOptions:{input:resolve(import.meta.dirname,'hmm-contribution.html')}}});
