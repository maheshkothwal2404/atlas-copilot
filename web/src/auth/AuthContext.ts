import { createContext } from "react";

export type AuthContextValue = {
  accessToken: string | null;
  signIn: (token: string) => Promise<void>;
  signOut: () => void;
};

export const AuthContext = createContext<AuthContextValue | null>(null);
