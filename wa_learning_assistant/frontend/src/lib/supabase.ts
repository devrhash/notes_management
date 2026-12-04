import { createClient } from '@supabase/supabase-js'
import { SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL } from '@/config/env'

/** Null when the two VITE_SUPABASE_* values are missing; the sign-in page then says so. */
export const supabase =
  SUPABASE_URL && SUPABASE_PUBLISHABLE_KEY
    ? createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
        // Keep the session in localStorage, renew the access token before it expires,
        // and read the session from the link in the confirmation email.
        auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
      })
    : null
