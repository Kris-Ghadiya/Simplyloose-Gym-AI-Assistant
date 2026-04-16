import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Dumbbell, ArrowRight, Loader2, AlertCircle } from 'lucide-react';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(form.username, form.password);
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="app-viewport" />
      
      <div className="min-h-screen flex items-center justify-center relative z-10 px-4">
        
        {/* Soft Glass Login Card */}
        <div className="glass-panel animate-hud-in" style={{ width: '100%', maxWidth: 440, padding: '48px 36px' }}>
          
          <div style={{ textAlign: 'center', marginBottom: 40 }}>
            <div style={{ display:'inline-flex', alignItems:'center', justifyContent:'center', width:64, height:64, background:'var(--primary)', borderRadius: '14px', marginBottom: 20, boxShadow: '0 8px 20px rgba(37, 99, 235, 0.3)' }}>
              <Dumbbell size={32} color="white" strokeWidth={2.5} />
            </div>
            <h1 className="heading-hero" style={{ paddingBottom: 4, letterSpacing: -1, fontSize: 36 }}>GYM<span style={{ color: 'var(--primary)' }}>ERP</span></h1>
            <div style={{ letterSpacing: 1.5, fontSize: 12, color: 'var(--text-muted)', fontWeight: 700, fontFamily: 'Montserrat', textTransform: 'uppercase' }}>
              Management Portal
            </div>
          </div>

          <h2 style={{ fontSize: 15, fontFamily: 'Inter', fontWeight: 600, marginBottom: 32, textAlign: 'center', color: 'var(--text-main)' }}>
            Sign in to access your facility
          </h2>

          {error && (
            <div style={{ display:'flex', alignItems:'center', gap:8, background:'#fee2e2', border:'1px solid #fecaca', borderRadius:8, padding:'14px', marginBottom:24, color:'#dc2626', fontSize:14 }}>
              <AlertCircle size={18} /> {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div style={{ marginBottom: 20 }}>
              <label style={{ display:'block', color:'var(--text-main)', fontSize:13, fontWeight:600, marginBottom:8 }}>Username</label>
              <input className="input-field" type="text" placeholder="Enter username" value={form.username}
                onChange={e => setForm(f => ({...f, username: e.target.value}))} required />
            </div>

            <div style={{ marginBottom: 36 }}>
              <label style={{ display:'block', color:'var(--text-main)', fontSize:13, fontWeight:600, marginBottom:8 }}>Password</label>
              <input className="input-field" type="password" placeholder="••••••••" value={form.password}
                onChange={e => setForm(f => ({...f, password: e.target.value}))} required />
            </div>

            <button className="btn-primary" type="submit" disabled={loading}
              style={{ width:'100%', padding:'14px' }}>
              <span>{loading ? 'Authenticating...' : 'Sign In'}</span>
              {loading ? <Loader2 size={20} className="animate-pulse" /> : <ArrowRight size={20} />}
            </button>
          </form>

        </div>

      </div>
    </>
  );
}
