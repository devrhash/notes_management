/** Empty by default: the API is on the same origin (FastAPI serves the built app, Vite proxies /api in dev). */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')
