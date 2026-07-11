import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// For cPanel subfolder deploy, set base e.g. '/ner/' before npm run build
const base = process.env.VITE_BASE || '/'

export default defineConfig({
  base,
  plugins: [react()],
  build: {
    outDir: 'dist',
  },
  server: {
    port: 5173,
    host: 'localhost',
    proxy: {
      '/api': {
        target: 'http://localhost:5002',
        changeOrigin: true,
      },
    },
  },
})
