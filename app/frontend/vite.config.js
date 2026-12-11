import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Django serves the build, so file names are fixed for the template to reference.
export default defineConfig({
  plugins: [react()],
  base: '/static/chat/',
  build: {
    outDir: '../chat/static/chat',
    emptyOutDir: true,
    rollupOptions: {
      input: 'src/main.jsx',
      output: { entryFileNames: 'app.js', assetFileNames: '[name][extname]' },
    },
  },
})
