import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";

export function RegisterPage() {
  const { user, loading, register } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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
      await register(name, email, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create account");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-svh flex items-center justify-center p-6">
      <form onSubmit={onSubmit} className="w-full max-w-md bg-white/70 border border-line rounded-2xl p-8 shadow-sm">
        <p className="font-mono text-[11px] tracking-[0.22em] uppercase text-ink/50">Pulseboard</p>
        <h2 className="mt-2 text-2xl font-semibold">Create an account</h2>
        <label className="mt-6 block text-sm font-medium">
          Name
          <input
            className="mt-1 w-full rounded-md border border-line bg-paper px-3 py-2 outline-none focus:border-copper"
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
          />
        </label>
        <label className="mt-4 block text-sm font-medium">
          Email
          <input
            className="mt-1 w-full rounded-md border border-line bg-paper px-3 py-2 outline-none focus:border-copper"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            type="email"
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
            minLength={8}
            required
          />
        </label>
        {error ? <p className="mt-4 text-sm text-rose">{error}</p> : null}
        <button
          type="submit"
          disabled={submitting}
          className="mt-6 w-full rounded-md bg-ink text-paper py-2.5 text-sm font-medium hover:bg-ink-soft disabled:opacity-60"
        >
          {submitting ? "Creating…" : "Create account"}
        </button>
        <p className="mt-4 text-sm text-ink/60">
          Already have access?{" "}
          <Link to="/login" className="text-copper-dark underline underline-offset-2">
            Sign in
          </Link>
        </p>
      </form>
    </div>
  );
}
