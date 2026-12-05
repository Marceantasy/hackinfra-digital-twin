import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Los mocks del contrato (decisión 0006) viven en ../data/mock y se importan directo,
// así que el dev server necesita poder leer la carpeta padre.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, fs: { allow: ['..'] } },
});
