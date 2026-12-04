/** Empty by default: the API is on the same origin (FastAPI serves the built app, Vite proxies /api in dev). */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

/** Supabase Auth. Both values are public; set them in frontend/.env.local (see frontend/.env.example). */
export const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL ?? ''
export const SUPABASE_PUBLISHABLE_KEY = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? ''
