import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  Activity, Users, Dumbbell, DollarSign,
  Package, UserCheck, MessageSquare, LogOut
} from 'lucide-react';

const navItems = [
  { to: '/',          label: 'Overview',   icon: Activity, end: true },
  { to: '/members',   label: 'Members',    icon: Users },
  { to: '/classes',   label: 'Classes',    icon: Dumbbell },
  { to: '/revenue',   label: 'Revenue',    icon: DollarSign },
  { to: '/inventory', label: 'Inventory',  icon: Package },
  { to: '/employees', label: 'Employees',  icon: UserCheck },
  { to: '/chat',      label: 'AI Chat',    icon: MessageSquare },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/login'); };

  return (
    <>
      <div className="app-viewport" />
      
      <div className="app-container">
        
        {/* Soft Glass Sidebar */}
        <aside className="glass-panel hud-sidebar animate-hud-in">
          
          {/* Logo Zone */}
          <div style={{ padding: '32px 24px 24px', borderBottom: '1px solid rgba(0,0,0,0.05)' }}>
            <div style={{ display:'flex', alignItems:'center', gap:12 }}>
              <div style={{ width:40, height:40, background:'var(--primary)', borderRadius:'10px', display:'flex', alignItems:'center', justifyContent:'center', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.3)' }}>
                <Dumbbell size={22} color="white" strokeWidth={2.5} />
              </div>
              <div style={{ fontFamily:'Montserrat', fontSize:24, fontWeight:800, color:'var(--text-main)', letterSpacing:-0.5 }}>
                GYM<span style={{color:'var(--primary)'}}>ERP</span>
              </div>
            </div>
            <div style={{ marginTop: 12, fontSize:11, fontFamily:'Montserrat', fontWeight:700, letterSpacing:1, color:'var(--text-muted)', textTransform:'uppercase' }}>
              Facility Manager
            </div>
          </div>

          {/* Navigation Zone */}
          <nav style={{ flex: 1, padding: '24px 16px', display: 'flex', flexDirection: 'column', gap: 6, overflowY: 'auto' }}>
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <NavLink key={to} to={to} end={end}
                className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
                <Icon size={18} />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          {/* User Profile Zone */}
          <div style={{ padding: '24px', borderTop: '1px solid rgba(0,0,0,0.05)', background: 'rgba(255,255,255,0.4)' }}>
            <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom: 20 }}>
              <div style={{ width:40, height:40, background:'white', border:'1px solid rgba(0,0,0,0.05)', borderRadius:'10px', display:'flex', alignItems:'center', justifyContent:'center', fontSize:16, fontWeight:700, color:'var(--primary)', fontFamily:'Montserrat', boxShadow: '0 2px 8px rgba(0,0,0,0.02)' }}>
                {(user?.username || 'U')[0].toUpperCase()}
              </div>
              <div style={{ flex:1, minWidth:0 }}>
                <div style={{ fontSize:14, fontWeight:600, color:'var(--text-main)', fontFamily:'Inter', overflow:'hidden', textOverflow:'ellipsis' }}>{user?.username}</div>
                <div style={{ fontSize:11, fontWeight:600, color:'var(--text-muted)', fontFamily:'Inter' }}>{user?.role}</div>
              </div>
            </div>
            <button onClick={handleLogout} className="btn-secondary" style={{ width:'100%', justifyContent:'center', padding:'10px', fontSize:13 }}>
              <LogOut size={16} /> Sign Out
            </button>
          </div>

        </aside>

        {/* Soft Glass Main Window */}
        <main className="glass-panel hud-main animate-hud-in" style={{ animationDelay: '0.1s' }}>
          <div className="hud-content">
            <Outlet />
          </div>
        </main>

      </div>
    </>
  );
}
