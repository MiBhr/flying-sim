import { defineConfig } from 'vitest/config';

// Vite serves the app from index.html; USF packages are workspace links into vendor/usf and are
// consumed as TypeScript source (Blueprint OD-15). Vitest runs only this project's tests.
export default defineConfig({
  plugins: [
    {
      // Two dev servers sharing one dependency cache overwrite each other's pre-bundled chunks
      // (504 "Outdated Optimize Dep"), so a server started with an explicit port gets its own.
      name: 'flying-sim-cache-per-port',
      config({ server }) {
        return server?.port ? { cacheDir: `node_modules/.vite-${server.port}` } : undefined;
      },
    },
  ],
  test: {
    include: ['src/**/*.test.ts'],
  },
});
