import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { ApiClient, ApiError } from "@/api/client";

type AuthStatus = "checking" | "anonymous" | "authenticated";

interface AuthValue {
  client: ApiClient;
  status: AuthStatus;
  username: string | null;
  startupError: string | null;
  login(username: string, password: string): Promise<void>;
  logout(): Promise<void>;
  expireSession(): void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ client, children }: { client: ApiClient; children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>("checking");
  const [username, setUsername] = useState<string | null>(null);
  const [startupError, setStartupError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void client
      .restoreSession()
      .then((session) => {
        if (!active) return;
        setUsername(session.username);
        setStatus("authenticated");
        setStartupError(null);
      })
      .catch((error: unknown) => {
        if (!active) return;
        client.clearSession();
        setStatus("anonymous");
        setUsername(null);
        if (!(error instanceof ApiError && error.status === 401)) {
          setStartupError(error instanceof Error ? error.message : "Session check failed.");
        }
      });
    return () => {
      active = false;
    };
  }, [client]);

  const login = useCallback(
    async (candidate: string, password: string) => {
      const session = await client.login(candidate, password);
      setUsername(session.username);
      setStatus("authenticated");
      setStartupError(null);
    },
    [client],
  );

  const logout = useCallback(async () => {
    try {
      await client.logout();
    } finally {
      client.clearSession();
      setUsername(null);
      setStatus("anonymous");
    }
  }, [client]);

  const expireSession = useCallback(() => {
    client.clearSession();
    setUsername(null);
    setStatus("anonymous");
  }, [client]);

  const value = useMemo<AuthValue>(
    () => ({ client, status, username, startupError, login, logout, expireSession }),
    [client, status, username, startupError, login, logout, expireSession],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (value === null) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
