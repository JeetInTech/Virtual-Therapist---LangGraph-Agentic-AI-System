/* eslint-disable react-refresh/only-export-components */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  authenticateUser,
  createSession,
  respondToConsent,
  type AuthResponse,
  type ConsentApiResponse,
  type SessionResponse,
} from '../api/apiClient';
import { ensureStoredSession, importChatHistory } from '../lib/sessionStore';

type ThemeMode = 'light' | 'dark';
type CalmMode = 'calm' | 'grounded' | 'reflect';

type AuthUser = {
  userId: string;
  preferredName: string;
  mode: 'guest' | 'remembered';
};

type AppContextValue = {
  theme: ThemeMode;
  toggleTheme: () => void;
  calmMode: CalmMode;
  setCalmMode: (mode: CalmMode) => void;
  authUser: AuthUser;
  currentSessionId: string | null;
  startNewSession: () => Promise<SessionResponse>;
  enableMemory: (preferredName: string, password: string) => Promise<ConsentApiResponse>;
  signIn: (userId: string, password: string, preferredName?: string) => Promise<AuthResponse>;
  signOut: () => Promise<void>;
};

const THEME_KEY = 'vt_theme';
const CALM_MODE_KEY = 'vt_calm_mode';
const AUTH_USER_KEY = 'vt_auth_user';
const SESSION_ID_KEY = 'sessionId';

const AppContext = createContext<AppContextValue | null>(null);

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function readTheme(): ThemeMode {
  return localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light';
}

function readCalmMode(): CalmMode {
  const mode = localStorage.getItem(CALM_MODE_KEY);
  return mode === 'grounded' || mode === 'reflect' ? mode : 'calm';
}

function readAuthUser(): AuthUser {
  return readJson<AuthUser>(AUTH_USER_KEY, {
    userId: 'guest',
    preferredName: 'Guest User',
    mode: 'guest',
  });
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeMode>(readTheme);
  const [calmMode, setCalmModeState] = useState<CalmMode>(readCalmMode);
  const [authUser, setAuthUser] = useState<AuthUser>(readAuthUser);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(() => localStorage.getItem(SESSION_ID_KEY));

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(THEME_KEY, theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.calmMode = calmMode;
    localStorage.setItem(CALM_MODE_KEY, calmMode);
  }, [calmMode]);

  useEffect(() => {
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(authUser));
  }, [authUser]);

  useEffect(() => {
    if (currentSessionId) {
      localStorage.setItem(SESSION_ID_KEY, currentSessionId);
      ensureStoredSession(currentSessionId);
    } else {
      localStorage.removeItem(SESSION_ID_KEY);
    }
  }, [currentSessionId]);

  const startNewSession = useCallback(async () => {
    const result = await createSession('therapy', authUser.mode === 'remembered' ? authUser.userId : undefined);
    if (result.success && result.session_id) {
      setCurrentSessionId(result.session_id);
    }
    return result;
  }, [authUser]);

  const enableMemory = useCallback(
    async (preferredName: string, password: string) => {
      const sessionResult = currentSessionId ? null : await startNewSession();
      const sessionId = currentSessionId ?? sessionResult?.session_id;
      if (!sessionId) {
        throw new Error('Unable to start a session for memory setup.');
      }

      const result = await respondToConsent({
        session_id: sessionId,
        consent_given: true,
        user_choice: {
          choice: 'remember',
          retention_days: 30,
          preferred_name: preferredName,
          password,
        },
      });

      if (result.success && result.consent_result) {
        setAuthUser({
          userId: result.consent_result.user_id,
          preferredName: result.consent_result.preferred_name || preferredName,
          mode: 'remembered',
        });
      }

      return result;
    },
    [currentSessionId, startNewSession],
  );

  const signIn = useCallback(async (userId: string, password: string, preferredName?: string) => {
    const sessionResult = await createSession('therapy', userId);
    const sessionId = sessionResult.session_id ?? undefined;
    const result = await authenticateUser(userId, password, sessionId);

    if (result.success) {
      setAuthUser({
        userId,
        preferredName: preferredName || userId,
        mode: 'remembered',
      });

      if (sessionId) {
        setCurrentSessionId(sessionId);
      }

      if (sessionId && result.chat_history?.length) {
        importChatHistory(sessionId, result.chat_history);
      }
    }

    return result;
  }, []);

  const signOut = useCallback(async () => {
    setAuthUser({
      userId: 'guest',
      preferredName: 'Guest User',
      mode: 'guest',
    });
    setCurrentSessionId(null);
  }, []);

  const value = useMemo<AppContextValue>(
    () => ({
      theme,
      toggleTheme: () => setTheme((current) => (current === 'light' ? 'dark' : 'light')),
      calmMode,
      setCalmMode: setCalmModeState,
      authUser,
      currentSessionId,
      startNewSession,
      enableMemory,
      signIn,
      signOut,
    }),
    [theme, calmMode, authUser, currentSessionId, startNewSession, enableMemory, signIn, signOut],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppContext() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useAppContext must be used within AppProvider');
  }
  return context;
}
