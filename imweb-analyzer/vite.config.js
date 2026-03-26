import { defineConfig } from 'vite';

export default defineConfig({
    root: './webapp',
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:3002',
                changeOrigin: true
            }
        }
    }
});
