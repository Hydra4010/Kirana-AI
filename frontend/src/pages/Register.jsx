import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { UserPlus } from 'lucide-react';
import toast from 'react-hot-toast';

export default function Register() {
  const { register, login, loading } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: '', phone: '', email: '', password: '', store_name: '',
  });
  const [error, setError] = useState('');

  const handle = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    const result = await register(form);
    if (result.success) {
      toast.success('Account created! Logging in...');
      const loginResult = await login(form.email, form.password);
      if (loginResult.success) navigate('/dashboard');
    } else {
      setError(result.error);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: '500px' }}>
        <div className="auth-logo">🛒 KiranaAI</div>
        <div className="auth-tagline">Set up your store in minutes</div>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: '20px' }}>
            ⚠️ {error}
          </div>
        )}

        <form onSubmit={submit}>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input name="name" className="form-input" placeholder="Ramesh Kumar" value={form.name} onChange={handle} required />
            </div>
            <div className="form-group">
              <label className="form-label">Phone Number</label>
              <input name="phone" className="form-input" placeholder="+919876543210" value={form.phone} onChange={handle} required />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Store Name</label>
            <input name="store_name" className="form-input" placeholder="Ramesh General Store" value={form.store_name} onChange={handle} required />
          </div>

          <div className="form-group">
            <label className="form-label">Email</label>
            <input name="email" type="email" className="form-input" placeholder="owner@store.com" value={form.email} onChange={handle} required />
          </div>

          <div className="form-group">
            <label className="form-label">Password</label>
            <input name="password" type="password" className="form-input" placeholder="Min. 6 characters" value={form.password} onChange={handle} required minLength={6} />
          </div>

          <button className="btn btn-primary w-full btn-lg" type="submit" disabled={loading}>
            <UserPlus size={18} />
            {loading ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <p className="text-center text-sm text-secondary" style={{ marginTop: '24px' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--primary-light)', fontWeight: 600 }}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
