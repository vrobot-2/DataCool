import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// @ts-expect-error plain JavaScript
import { live } from './live.mjs';

export default defineConfig({
  plugins: [react(), live()],
  build: { target: 'es2022' },
});
