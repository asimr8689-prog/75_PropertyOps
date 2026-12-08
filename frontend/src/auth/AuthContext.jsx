import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, apiFetch, clearTokens, getTokens, setTokens } from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      if (getTokens()) {
        try {
          const me = await api.get("/auth/me/");
          if (active) setUser(me);
        } catch {
          clearTokens();
        }
      }
      if (active) setLoading(false);
    }
    restoreSession();
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo(() => {
    async function login(username, password) {
      const tokens = await apiFetch("/auth/token/", {
        method: "POST",
        body: { username, password },
        auth: false,
      });
      setTokens(tokens);
      const me = await api.get("/auth/me/");
      setUser(me);
      return me;
    }

    function logout() {
      clearTokens();
      setUser(null);
    }

    const isManagement = Boolean(user) && ["administrator", "property_manager"].includes(user.role);
    const isAdministrator = Boolean(user) && user.role === "administrator";
    return { user, loading, login, logout, isManagement, isAdministrator };
  }, [user, loading]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
