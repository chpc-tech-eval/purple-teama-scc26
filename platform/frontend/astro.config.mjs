import { defineConfig } from 'astro/config';

// Fully static site. Stylesheets and scripts are emitted as separate files (never inline)
// so the nginx Content-Security-Policy can stay at `default-src 'self'`.
export default defineConfig({
  output: 'static',
  build: { inlineStylesheets: 'never' },
  devToolbar: { enabled: false },
});
