import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { fetchCurrentSession, type UserSession } from '../api/client';
import { isSupabaseConfigured, supabase } from '../lib/supabase';

interface AuthContextValue {
  user: UserSession | null;
  loading: boolean;
  error: string | null;
  isConfigured: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserSession | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadBackendSession = useCallback(async () => {
    if (!supabase) {
      setUser(null);
      setLoading(false);
      return;
    }

    const {
      data: { session },
    } = await supabase.auth.getSession();

    if (!session) {
      setUser(null);
      setLoading(false);
      return;
    }

    try {
      const profile = await fetchCurrentSession();
      if (profile.role === 'admin') {
        await supabase.auth.signOut();
        setUser(null);
        setError('Admin accounts should sign in through the Admin Web Dashboard.');
      } else {
        setUser(profile);
        setError(null);
      }
    } catch (err) {
      setUser(null);
      setError(err instanceof Error ? err.message : 'Unable to verify mobile session.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBackendSession();
    if (!supabase) return;

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (!session) {
        setUser(null);
        setLoading(false);
        return;
      }
      if (event !== 'TOKEN_REFRESHED') {
        void loadBackendSession();
      }
    });

    return () => subscription.unsubscribe();
  }, [loadBackendSession]);

  const signIn = async (email: string, password: string) => {
    if (!supabase) {
      throw new Error('Configure EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env.');
    }
    setError(null);
    const { error: signInError } = await supabase.auth.signInWithPassword({ email, password });
    if (signInError) {
      throw new Error(signInError.message);
    }
    await loadBackendSession();
  };

  const signOut = async () => {
    if (supabase) {
      await supabase.auth.signOut();
    }
    setUser(null);
    setError(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        error,
        isConfigured: isSupabaseConfigured,
        signIn,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
