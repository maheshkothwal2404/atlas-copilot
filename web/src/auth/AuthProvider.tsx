import { useState, type PropsWithChildren } from "react";

import { AuthContext } from "./AuthContext";
import { ACCESS_TOKEN_STORAGE_KEY } from "../services/apiClient";
import { validateAccessToken } from "../services/chatService";

function readStoredToken(): string | null {
  return typeof window === "undefined"
    ? null
    : window.sessionStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
}

export function AuthProvider({ children }: PropsWithChildren) {
  const [accessToken, setAccessToken] = useState(readStoredToken);

  async function signIn(token: string) {
    await validateAccessToken(token);
    window.sessionStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token);
    setAccessToken(token);
  }

  function signOut() {
    window.sessionStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
    setAccessToken(null);
  }

  return (
    <AuthContext.Provider value={{ accessToken, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}
