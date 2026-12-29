import "./Login.css";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

export default function Register({ onRegister }) {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch("/api/register", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        credentials: "include",
        body: JSON.stringify({
          username: username.trim(),
          email: email.trim(),
          password,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
          ? detail.map((item) => item.msg).join(" ")
          : detail;

        throw new Error(message || "Could not create your account.");
      }

      try {
        await onRegister(data.user);
        navigate("/");
      } catch {
        navigate("/login", {
          state: {
            message: "Your account was created. Please log in to continue.",
          },
        });
      }
    } catch (err) {
      setError(err.message || "Registration failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-visual">
        <button
          className="login-brand"
          onClick={() => navigate("/")}
          type="button"
        >
          roamly<span>.</span>
        </button>

        <div className="login-visual-content">
          <span className="login-eyebrow">A WORLD OF POSSIBILITIES</span>
          <h1>
            Your next
            <br />
            adventure
            <br />
            <span>begins here.</span>
          </h1>
          <p>
            Create your account and turn your travel dreams into journeys
            worth remembering.
          </p>
        </div>

        <p className="login-image-caption">FIND YOUR SOMEWHERE</p>
      </section>

      <section className="login-form-side">
        <Link className="login-back" to="/">
          ← Back to home
        </Link>

        <div className="login-form-container">
          <span className="login-eyebrow">JOIN ROAMLY</span>
          <h2>Create your account.</h2>
          <p className="login-subtitle">
            Sign up to start planning your next adventure.
          </p>

          <form onSubmit={handleSubmit}>
            <label htmlFor="username">Username</label>
            <input
              id="username"
              type="text"
              placeholder="Choose a username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              minLength={3}
              maxLength={50}
              required
            />

            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />

            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              placeholder="Create a password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              required
            />

            <label htmlFor="confirmPassword">Confirm password</label>
            <input
              id="confirmPassword"
              type="password"
              placeholder="Enter your password again"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              autoComplete="new-password"
              required
            />

            {error && <p className="login-error">{error}</p>}

            <button
              className="login-submit"
              type="submit"
              disabled={loading}
            >
              {loading ? "Creating your account..." : "Create account →"}
            </button>
          </form>

          <p className="login-subtitle">
            Already have an account? <Link to="/login">Log in</Link>
          </p>

          <p className="login-footer">
            YOUR JOURNEY STARTS HERE <span>✳</span>
          </p>
        </div>
      </section>
    </main>
  );
}