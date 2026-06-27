import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Eye, EyeOff, LogIn } from 'lucide-react';
import toast from 'react-hot-toast';

export default function Login() {
  const { login, loading } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', password: '' });
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState('');

  const handle = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }));

  const fillDemo = () => setForm({ email: 'demo@kiranaai.com', password: 'demo123' });

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    const result = await login(form.email, form.password);
    if (result.success) {
      toast.success('Welcome back! 🛒');
      navigate('/dashboard');
    } else {
      setError(result.error);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">🛒 KiranaAI</div>
        <div className="auth-tagline">AI-powered inventory for your kirana store</div>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: '20px' }}>
            ⚠️ {error}
          </div>
        )}

        <form onSubmit={submit}>
          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              name="email"
              type="email"
              className="form-input"
              placeholder="owner@store.com"
              value={form.email}
              onChange={handle}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <div style={{ position: 'relative' }}>
              <input
                name="password"
                type={showPass ? 'text' : 'password'}
                className="form-input"
                placeholder="••••••••"
                value={form.password}
                onChange={handle}
                required
                style={{ paddingRight: '44px' }}
              />
              <button
                type="button"
                onClick={() => setShowPass((s) => !s)}
                style={{
                  position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)',
                  background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer',
                }}
              >
                {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <button className="btn btn-primary w-full btn-lg" type="submit" disabled={loading}>
            <LogIn size={18} />
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="auth-divider">or</div>

        <button
          className="btn btn-secondary w-full"
          onClick={fillDemo}
          style={{ marginBottom: '20px' }}
        >
          🎯 Use Demo Account
        </button>

        <p className="text-center text-sm text-secondary">
          New to KiranaAI?{' '}
          <Link to="/register" style={{ color: 'var(--primary-light)', fontWeight: 600 }}>
            Create an account
          </Link>
        </p>

        <div style={{
          marginTop: '24px', padding: '14px', borderRadius: 'var(--radius-md)',
          background: 'rgba(108, 99, 255, 0.08)', border: '1px solid rgba(108, 99, 255, 0.15)',
        }}>
          <p className="text-xs text-secondary" style={{ textAlign: 'center' }}>
            📧 <strong>demo@kiranaai.com</strong> · 🔑 <strong>demo123</strong>
          </p>
        </div>
      </div>
    </div>
  );
}
