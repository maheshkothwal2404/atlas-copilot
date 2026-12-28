import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../../auth/useAuth";

export default function Header() {
  const { signOut } = useAuth();
  const navigate = useNavigate();

  function handleSignOut() {
    signOut();
    navigate("/login", { replace: true });
  }

  return (
    <header className="flex items-center justify-between border-b bg-white px-6 py-4">
      <Link to="/dashboard" className="text-xl font-bold text-primary">
        Atlas Copilot
      </Link>
      <button
        type="button"
        onClick={handleSignOut}
        className="rounded border px-3 py-2 text-sm"
      >
        Sign out
      </button>
    </header>
  );
}