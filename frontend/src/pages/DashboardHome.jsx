import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { Users, Activity, DollarSign, TrendingUp, BarChart2 } from 'lucide-react';

export default function DashboardHome() {
  const { user, isAdmin } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        if (isAdmin) {
          const res = await api.get('/revenue/monthly');
          setStats(res.data);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, [isAdmin]);

  return (
    <div className="animate-hud-in" style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-end', marginBottom: 40, borderBottom:'1px solid rgba(0,0,0,0.05)', paddingBottom:24 }}>
        <div>
          <h1 className="heading-hero" style={{ marginBottom: 12 }}>
            Overview
          </h1>
          <p style={{ color: 'var(--text-muted)', fontSize: 16, fontWeight: 500 }}>
            Welcome back, <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{user?.username}</span>. Here is your daily facility performance.
          </p>
        </div>
        <div style={{ fontSize: 12, fontWeight:700, color:'var(--text-muted)', fontFamily:'Inter', textTransform:'uppercase', letterSpacing:0.5 }}>
          {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
        </div>
      </div>

      {isAdmin && stats && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 24, marginBottom: 40 }}>
          
          <div className="glass-panel hud-stat-card">
            <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:24 }}>
              <div style={{ width:48, height:48, borderRadius:12, background:'#eff6ff', display:'flex', alignItems:'center', justifyContent:'center', color:'var(--primary)' }}>
                <DollarSign size={22} strokeWidth={2.5} />
              </div>
              <span className="badge badge-neon" style={{ fontSize:10 }}><TrendingUp size={12} style={{ marginRight:4 }}/> Live </span>
            </div>
            <div>
              <div style={{ color:'var(--text-muted)', fontSize:12, fontWeight:700, marginBottom:8, textTransform:'uppercase', letterSpacing:1, fontFamily:'Montserrat' }}>Monthly Revenue</div>
              <div style={{ fontSize:40, fontWeight:800, color:'var(--text-main)', letterSpacing:'-1px', fontFamily:'Montserrat' }}>
                ${stats.total_revenue?.toLocaleString()}
              </div>
            </div>
          </div>

          <div className="glass-panel hud-stat-card">
            <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:24 }}>
              <div style={{ width:48, height:48, borderRadius:12, background:'#f1f5f9', display:'flex', alignItems:'center', justifyContent:'center', color:'#475569' }}>
                <Users size={22} strokeWidth={2.5} />
              </div>
            </div>
            <div>
              <div style={{ color:'var(--text-muted)', fontSize:12, fontWeight:700, marginBottom:8, textTransform:'uppercase', letterSpacing:1, fontFamily:'Montserrat' }}>Active Members</div>
              <div style={{ fontSize:40, fontWeight:800, color:'var(--text-main)', letterSpacing:'-1px', fontFamily:'Montserrat' }}>
                {stats.unique_members || 0}
              </div>
            </div>
          </div>

          <div className="glass-panel hud-stat-card">
            <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:24 }}>
              <div style={{ width:48, height:48, borderRadius:12, background:'#f8fafc', display:'flex', alignItems:'center', justifyContent:'center', color:'#334155', border:'1px solid rgba(0,0,0,0.05)' }}>
                <BarChart2 size={22} strokeWidth={2.5} />
              </div>
            </div>
            <div>
              <div style={{ color:'var(--text-muted)', fontSize:12, fontWeight:700, marginBottom:8, textTransform:'uppercase', letterSpacing:1, fontFamily:'Montserrat' }}>Total Transactions</div>
              <div style={{ fontSize:40, fontWeight:800, color:'var(--text-main)', letterSpacing:'-1px', fontFamily:'Montserrat' }}>
                {stats.total_transactions || 0}
              </div>
            </div>
          </div>

        </div>
      )}

      {/* Empty State Action Area */}
      <div style={{ flex: 1, background:'rgba(255,255,255,0.4)', border:'1px dashed rgba(0,0,0,0.1)', borderRadius:16, display:'flex', alignItems:'center', justifyContent:'center', flexDirection:'column', gap:16, minHeight:200 }}>
          <div style={{ width:64, height:64, background:'white', border:'1px solid rgba(0,0,0,0.05)', borderRadius:'16px', display:'flex', alignItems:'center', justifyContent:'center', boxShadow: '0 4px 15px rgba(0,0,0,0.02)' }}>
            <Activity size={28} color="var(--primary)" />
          </div>
          <p style={{ color:'var(--text-muted)', fontWeight:600, fontSize:14, fontFamily:'Inter' }}>Dashboard ready. Please navigate the lateral menu.</p>
      </div>

    </div>
  );
}
