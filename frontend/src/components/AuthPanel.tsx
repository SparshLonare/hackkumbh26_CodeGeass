import { useState, type FormEvent } from "react";
import { Activity, ArrowLeft, Eye, EyeOff, LockKeyhole, ShieldCheck } from "lucide-react";
import "./AuthPanel.css";

type AuthView = "login" | "register" | "forgot" | "reset";

export default function AuthPanel({ onBack }: { onBack: () => void }) {
  const [view, setView] = useState<AuthView>("login");
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [message, setMessage] = useState("");

  function changeView(next: AuthView) {
    setView(next);
    setMessage("");
    setPasswordVisible(false);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const password = String(formData.get("password") ?? "");
    const confirmation = String(formData.get("confirmPassword") ?? "");

    if ((view === "register" || view === "reset") && password !== confirmation) {
      setMessage("The passwords do not match.");
      return;
    }

    const messages: Record<AuthView, string> = {
      login: "Sign-in is not connected to an authentication service. Nothing was sent or saved.",
      register: "Account creation is not available yet. No account was created and no password was sent.",
      forgot: "Password recovery is not available yet. No reset email was sent.",
      reset: "Password reset is not available yet. Your password was not changed.",
    };
    setMessage(messages[view]);
  }

  const titles: Record<AuthView, string> = {
    login: "Welcome back",
    register: "Create an account",
    forgot: "Recover your account",
    reset: "Set a new password",
  };

  const descriptions: Record<AuthView, string> = {
    login: "Sign in to your BIOTRACE research workspace.",
    register: "Create an account to save your research when authentication is available.",
    forgot: "Request a password recovery link for your account.",
    reset: "Enter the reset code and choose a new password.",
  };

  return (
    <main className="auth-page">
      <header className="auth-topbar">
        <div className="auth-brand">
          <span className="auth-brand-icon"><Activity size={20} /></span>
          <strong>BIOTRACE</strong>
        </div>
        <button type="button" className="auth-back-button" onClick={onBack}>
          <ArrowLeft size={16} /> Back to explore
        </button>
      </header>

      <section className="auth-card" aria-labelledby="auth-title">
        <div className="auth-card-icon"><LockKeyhole size={21} /></div>
        <div className="auth-eyebrow"><ShieldCheck size={14} /> ACCOUNT ACCESS</div>
        <h1 id="auth-title">{titles[view]}</h1>
        <p className="auth-description">{descriptions[view]}</p>

        <div className="auth-status" role="note">
          <strong>Authentication is not configured.</strong>
          <span>This project has no account API yet. This screen will not sign in, create accounts, or send reset emails.</span>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          {view === "register" && (
            <label className="auth-field">
              <span>Name</span>
              <input name="name" type="text" autoComplete="name" required />
            </label>
          )}

          {(view === "login" || view === "register" || view === "forgot" || view === "reset") && (
            <label className="auth-field">
              <span>Email</span>
              <input name="email" type="email" autoComplete="email" placeholder="you@example.com" required />
            </label>
          )}

          {view === "reset" && (
            <label className="auth-field">
              <span>Reset code</span>
              <input name="resetCode" autoComplete="one-time-code" required />
            </label>
          )}

          {(view === "login" || view === "register" || view === "reset") && (
            <>
              <div className="auth-field">
                <label htmlFor="auth-password">{view === "reset" ? "New password" : "Password"}</label>
                <span className="auth-password-wrap">
                  <input
                    id="auth-password"
                    name="password"
                    type={passwordVisible ? "text" : "password"}
                    autoComplete={view === "login" ? "current-password" : "new-password"}
                    minLength={8}
                    required
                  />
                  <button
                    type="button"
                    className="auth-password-toggle"
                    aria-label={passwordVisible ? "Hide password" : "Show password"}
                    onClick={() => setPasswordVisible(value => !value)}
                  >
                    {passwordVisible ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </span>
                {view !== "login" && <small>Use at least 8 characters.</small>}
              </div>

              {(view === "register" || view === "reset") && (
                <div className="auth-field">
                  <label htmlFor="auth-confirm-password">Confirm password</label>
                  <input
                    id="auth-confirm-password"
                    name="confirmPassword"
                    type={passwordVisible ? "text" : "password"}
                    autoComplete="new-password"
                    minLength={8}
                    required
                  />
                </div>
              )}
            </>
          )}

          {view === "login" && (
            <label className="auth-remember">
              <input type="checkbox" name="remember" />
              Remember me on this device
            </label>
          )}

          {view === "register" && (
            <label className="auth-remember">
              <input type="checkbox" name="acknowledge" required />
              I understand registration is unavailable in this preview.
            </label>
          )}

          {message && <p className="auth-message" role="status">{message}</p>}

          <button type="submit" className="auth-submit">
            {view === "login" ? "Sign in" : view === "register" ? "Create account" : view === "forgot" ? "Request reset link" : "Reset password"}
          </button>
        </form>

        <div className="auth-links">
          {view === "login" && (
            <>
              <button type="button" onClick={() => changeView("forgot")}>Forgot password?</button>
              <span>New here? <button type="button" onClick={() => changeView("register")}>Create an account</button></span>
            </>
          )}
          {view === "register" && (
            <span>Already have an account? <button type="button" onClick={() => changeView("login")}>Sign in</button></span>
          )}
          {view === "forgot" && (
            <>
              <button type="button" onClick={() => changeView("reset")}>I have a reset code</button>
              <span><button type="button" onClick={() => changeView("login")}>Back to sign in</button></span>
            </>
          )}
          {view === "reset" && (
            <span><button type="button" onClick={() => changeView("login")}>Back to sign in</button></span>
          )}
        </div>

        <button type="button" className="auth-demo-link" onClick={onBack}>
          Continue to the public demo without signing in
        </button>
      </section>
    </main>
  );
}
