import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import { AuthProvider } from "./auth/AuthProvider";
import App from "./App";

function renderApp(initialPath = "/chat") {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialPath]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("application routes", () => {
  it("redirects protected routes to sign-in", async () => {
    renderApp();

    expect(
      await screen.findByRole("heading", { name: "Sign in to Atlas Copilot" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Atlas Copilot Assistant" }),
    ).not.toBeInTheDocument();
  });

  it("validates a bearer token and returns to the requested protected route", async () => {
    const fetchMock = vi.fn(
      async (...args: Parameters<typeof fetch>) => {
        expect(new Headers(args[1]?.headers).get("Authorization")).toBe(
          "Bearer valid-token",
        );
        return new Response(JSON.stringify({ total_records: 0, records: [] }), {
          headers: { "content-type": "application/json" },
        });
      },
    );
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    fireEvent.change(screen.getByLabelText("Bearer token"), {
      target: { value: "valid-token" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Atlas Copilot Assistant" }),
    ).toBeInTheDocument();
    expect(
      fetchMock.mock.calls.map(([, init]) =>
        new Headers(init?.headers).get("Authorization"),
      ),
    ).toContain("Bearer valid-token");
    expect(window.sessionStorage.getItem("atlas.accessToken")).toBe(
      "valid-token",
    );
  });
});
