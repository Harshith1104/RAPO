import {defineConfig} from 'vite';

export default defineConfig({
  base: '/terminal-assets/',
  build: {
    outDir: 'dist/rapo-unified',
    rollupOptions: {input: 'rapo.html'},
  },
});
