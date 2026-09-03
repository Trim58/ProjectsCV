import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const [email, setEmail] = useState("alex@nimbus.dev");
  const [password, setPassword] = useState("password123");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-svh grid lg:grid-cols-[1.1fr_0.9fr]">
      <section className="hidden lg:flex flex-col justify-between bg-ink text-paper p-12">
        <p className="font-mono text-xs tracking-[0.28em] uppercase text-paper/60">Internal metrics</p>
        <div>
          <h1 className="text-5xl font-semibold tracking-tight leading-[1.05]">
            See how Nimbus is actually doing.
          </h1>
          <p className="mt-6 max-w-md text-paper/70 leading-relaxed">
            Pulseboard is the weekly source of truth for revenue, customers, engagement, and support load.
          </p>
        </div>
        <p className="font-mono text-xs text-paper/45">Demo login is filled in for you.</p>
      </section>
      <section className="flex items-center justify-center p-6">
        <form onSubmit={onSubmit} className="w-full max-w-md bg-white/70 border border-line rounded-2xl p-8 shadow-sm">
          <p className="font-mono text-[11px] tracking-[0.22em] uppercase text-ink/50">Pulseboard</p>
          <h2 className="mt-2 text-2xl font-semibold">Sign in</h2>
          <label className="mt-6 block text-sm font-medium">
            Email
            <input
              className="mt-1 w-full rounded-md border border-line bg-paper px-3 py-2 outline-none focus:border-copper"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              type="email"
              autoComplete="email"
              required
            />
          </label>
          <label className="mt-4 block text-sm font-medium">
            Password
            <input
              className="mt-1 w-full rounded-md border border-line bg-paper px-3 py-2 outline-none focus:border-copper"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              autoComplete="current-password"
              required
            />
          </label>
          {error ? <p className="mt-4 text-sm text-rose">{error}</p> : null}
          <button
            type="submit"
            disabled={submitting}
            className="mt-6 w-full rounded-md bg-ink text-paper py-2.5 text-sm font-medium hover:bg-ink-soft disabled:opacity-60"
          >
            {submitting ? "Signing in…" : "Sign in"}
          </button>
          <p className="mt-4 text-sm text-ink/60">
            New here?{" "}
            <Link to="/register" className="text-copper-dark underline underline-offset-2">
              Create an account
            </Link>
          </p>
        </form>
      </section>
    </div>
  );
}
