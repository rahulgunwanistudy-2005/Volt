import adapter from '@sveltejs/adapter-static';

import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [tailwindcss(), sveltekit({
    adapter: adapter(),
    prerender: {
      // The API is served by FastAPI on the same origin, not by the static build.
      handleHttpError: ({path, message}) => {
        if (path.startsWith('/api/')) return;
        throw new Error(message);
      }
    }
  })],
  server: { proxy: { '/api': process.env.QM_API_ORIGIN || 'http://127.0.0.1:8026' } },
  preview: { proxy: { '/api': process.env.QM_API_ORIGIN || 'http://127.0.0.1:8026' } }
});
