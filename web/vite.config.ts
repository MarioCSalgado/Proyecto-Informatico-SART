/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const proxyApi = {
  '/api': {
    target: 'http://127.0.0.1:8000',
    rewrite: (ruta: string) => ruta.replace(/^\/api/, ''),
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // /api/auth/sesion → http://127.0.0.1:8000/auth/sesion. Mismo origen para la cookie httpOnly (RNF-S-1).
    // 127.0.0.1 y no localhost: en Windows localhost prueba primero IPv6, donde uvicorn no escucha.
    proxy: proxyApi,
  },
  preview: {
    proxy: proxyApi,
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
  },
})