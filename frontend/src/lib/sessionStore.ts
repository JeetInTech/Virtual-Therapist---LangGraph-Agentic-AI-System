export type StoredMessage = {
  id: string;
  role: 'user' | 'ai';
  text: string;
  timestamp: string;
  analysis?: {
    emotion?: Record<string, unknown>;
    sentiment?: Record<string, unknown>;
    crisis_detected?: boolean;
    crisis_level?: string;
  };
};

export type StoredSession = {
  sessionId: string;
  createdAt: string;
  updatedAt: string;
  messages: StoredMessage[];
};

const STORAGE_KEY = 'vt_sessions';

function readSessions(): Record<string, StoredSession> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return {};
    }

    const parsed = JSON.parse(raw) as Record<string, StoredSession>;
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeSessions(sessions: Record<string, StoredSession>) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
}

export function getAllSessions(): StoredSession[] {
  return Object.values(readSessions()).sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export function getSession(sessionId: string): StoredSession | null {
  return readSessions()[sessionId] ?? null;
}

export function getSessionMessages(sessionId: string): StoredMessage[] {
  return getSession(sessionId)?.messages ?? [];
}

export function ensureStoredSession(sessionId: string) {
  const sessions = readSessions();
  if (!sessions[sessionId]) {
    const now = new Date().toISOString();
    sessions[sessionId] = {
      sessionId,
      createdAt: now,
      updatedAt: now,
      messages: [],
    };
    writeSessions(sessions);
  }
}

export function replaceSessionMessages(sessionId: string, messages: StoredMessage[]) {
  const sessions = readSessions();
  const now = new Date().toISOString();
  sessions[sessionId] = {
    sessionId,
    createdAt: sessions[sessionId]?.createdAt ?? now,
    updatedAt: now,
    messages,
  };
  writeSessions(sessions);
}

export function appendSessionMessages(sessionId: string, messages: StoredMessage[]) {
  const session = getSession(sessionId);
  replaceSessionMessages(sessionId, [...(session?.messages ?? []), ...messages]);
}

export function importChatHistory(
  sessionId: string,
  history: Array<{ role: string; content: string; timestamp?: string }>,
) {
  const imported = history
    .filter((entry) => entry.role === 'user' || entry.role === 'assistant')
    .map((entry, index) => ({
      id: `${sessionId}_${index}_${entry.timestamp ?? Date.now()}`,
      role: entry.role === 'assistant' ? 'ai' : 'user',
      text: entry.content,
      timestamp: entry.timestamp ?? new Date().toISOString(),
    })) as StoredMessage[];

  replaceSessionMessages(sessionId, imported);
}

export function clearStoredSession(sessionId: string) {
  const sessions = readSessions();
  delete sessions[sessionId];
  writeSessions(sessions);
}
