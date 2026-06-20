const API_BASE = '/api';

async function request<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const response = await fetch(input, init);
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      data && typeof data === 'object' && 'detail' in data
        ? String((data as { detail: unknown }).detail)
        : `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return data as T;
}

export interface SessionResponse {
  success: boolean;
  session_id?: string;
  message?: string;
}

export interface ConsentApiResponse {
  success: boolean;
  agentic_mode?: boolean;
  consent_result?: {
    user_id: string;
    password?: string;
    preferred_name?: string;
  };
  result?: {
    status?: string;
    message?: string;
  };
}

export interface AuthResponse {
  success: boolean;
  auth_result?: {
    status?: string;
    message?: string;
  };
  chat_history?: Array<{
    role: string;
    content: string;
    timestamp?: string;
  }>;
}

export interface SessionHistoryResponse {
  status: string;
  history: Array<{
    role: string;
    content: string;
    timestamp?: string;
  }>;
}

export interface DashboardResponse {
  status: string;
  data: Record<string, unknown>;
}

export interface VoiceListenResponse {
  status: string;
  text: string;
  result?: {
    success?: boolean;
    error?: string;
    error_type?: string;
    timestamp?: string;
  };
}

export const createSession = async (sessionType: string = 'therapy', userId?: string) => {
  return request<SessionResponse>(`${API_BASE}/session/new`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_type: sessionType, user_id: userId }),
  });
};

export const respondToConsent = async (payload: {
  session_id?: string;
  consent_given?: boolean;
  user_choice?: {
    choice: 'private' | 'remember';
    retention_days?: number;
    preferred_name?: string;
    password?: string;
  };
}) => {
  return request<ConsentApiResponse>(`${API_BASE}/privacy/consent/respond`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
};

export const authenticateUser = async (userId: string, password: string, sessionId?: string) => {
  return request<AuthResponse>(`${API_BASE}/user/authenticate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, password, session_id: sessionId }),
  });
};

export const sendMessage = async (
  sessionId: string,
  message: string,
  includeVideo: boolean = false,
  userId?: string,
) => {
  return request<ChatResponse>(`${API_BASE}/chat/send`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      session_id: sessionId, 
      message: message,
      include_video: includeVideo,
      user_id: userId,
    }),
  });
};

export const getDashboardData = async (userId?: string) => {
  const url = userId ? `${API_BASE}/dashboard?user_id=${userId}` : `${API_BASE}/dashboard`;
  return request<DashboardResponse>(url);
};

export const getSessionHistory = async (sessionId: string) => {
  return request<SessionHistoryResponse>(`${API_BASE}/session/history`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, limit: 50 }),
  });
};

export const transcribeVoiceAudio = async (audio: Blob) => {
  const formData = new FormData();
  formData.append('audio', audio, 'voice-session.wav');

  return request<VoiceListenResponse>(`${API_BASE}/voice/listen`, {
    method: 'POST',
    body: formData,
  });
};

export const getVoiceReplyAudio = async (text: string, sessionId?: string) => {
  const response = await fetch(`${API_BASE}/voice/speak/audio`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, session_id: sessionId }),
  });

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const message =
      data && typeof data === 'object' && 'detail' in data
        ? String((data as { detail: unknown }).detail)
        : `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return response.blob();
};

// Types
export interface ChatResponse {
  success: boolean;
  assistant_response: {
    role: string;
    content: string;
    timestamp: string;
  };
  analysis: {
    emotion?: Record<string, unknown>;
    sentiment?: Record<string, unknown>;
    crisis_detected?: boolean;
    crisis_level?: string;
  };
  crisis_detected: boolean;
}
