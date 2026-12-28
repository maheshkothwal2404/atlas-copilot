import { useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/useAuth";
import { ChatApiError } from "../services/chatService";

type RedirectLocation = {
  from?: {
    pathname?: string;
  };
};

export default function LoginPage() {
  const { signIn } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [token, setToken] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSigningIn, setIsSigningIn] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSigningIn(true);

    try {
      await signIn(token.trim());
      const redirect = (location.state as RedirectLocation | null)?.from
        ?.pathname;
      navigate(redirect || "/dashboard", { replace: true });
    } catch (cause) {
      setError(
        cause instanceof ChatApiError
          ? cause.message
          : "Could not sign in. Please try again.",
      );
    } finally {
      setIsSigningIn(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md items-center px-6">
      <section className="w-full rounded-xl border bg-white p-8 shadow">
        <h1 className="text-2xl font-bold">Sign in to Atlas Copilot</h1>
        <p className="mt-2 text-sm text-slate-600">
          Enter your API access token to continue.
        </p>
        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <label htmlFor="access-token" className="block text-sm font-medium">
            Bearer token
          </label>
          <input
            id="access-token"
            name="access-token"
            type="password"
            autoComplete="current-password"
            required
            value={token}
            onChange={(event) => setToken(event.target.value)}
            className="w-full rounded border px-3 py-2"
          />
          {error && (
            <p role="alert" className="text-sm text-red-700">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={isSigningIn || !token.trim()}
            className="w-full rounded bg-primary px-4 py-2 font-semibold text-white disabled:opacity-50"
          >
            {isSigningIn ? "Checking token..." : "Sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}
