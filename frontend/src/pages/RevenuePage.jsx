import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Loader2 } from 'lucide-react';

export default function RevenuePage() {
  const { isAdmin } = useAuth();
  const [chartData, setChartData] = useState([]);
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);

  if (!isAdmin) {
    return <div style={{ color:'#f87171', padding:40, textAlign:'center' }}>Access Denied. Admins only.</div>;
  }

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [chartRes, payRes] = await Promise.all([
          api.get(`/revenue/yearly-chart?year=${new Date().getFullYear()}`),
          api.get('/revenue/payments')
        ]);
        setChartData(chartRes.data);
        setPayments(payRes.data.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom:32 }}>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc' }}>Financial Overview</h1>
        <p style={{ color: '#94a3b8', fontSize: 14 }}>Revenue tracking and payment history</p>
      </div>

      <div className="glass" style={{ padding: 24, marginBottom: 32 }}>
        <h3 style={{ fontSize: 16, fontWeight: 600, color: '#f1f5f9', marginBottom: 20 }}>Monthly Revenue ({new Date().getFullYear()})</h3>
        
        {loading ? <div style={{ height:300, display:'flex', alignItems:'center', justifyContent:'center' }}><Loader2 className="animate-pulse" /></div> : (
          <div style={{ height: 300, width: '100%' }}>
            <ResponsiveContainer>
              <BarChart data={chartData}>
                <XAxis dataKey="month_name" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} tickFormatter={(val)=>`$${val}`} />
                <Tooltip 
                  cursor={{ fill: 'rgba(99,102,241,0.1)' }}
                  contentStyle={{ background:'rgba(15,23,42,0.9)', border:'1px solid rgba(99,102,241,0.2)', borderRadius:8, color:'#fff' }} 
                />
                <Bar dataKey="revenue" fill="#6366f1" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="glass" style={{ borderRadius: 12, overflow: 'hidden' }}>
        <div style={{ padding:'16px 20px', borderBottom:'1px solid rgba(99,102,241,0.1)' }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, color: '#f1f5f9' }}>Recent Payments</h3>
        </div>
        <table className="data-table">
          <thead>
            <tr>
              <th>POS ID</th>
              <th>Date</th>
              <th>Member ID</th>
              <th>Amount</th>
              <th>Mode</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="5" style={{ textAlign:'center', padding:20 }}><Loader2 className="animate-pulse" size={16} style={{margin:'0 auto'}}/></td></tr>
            ) : payments.map(p => (
              <tr key={p.id}>
                <td style={{ color:'#94a3b8' }}>#{p.id}</td>
                <td>{new Date(p.sale_date).toLocaleDateString()}</td>
                <td>#{p.member_id}</td>
                <td style={{ color:'#4ade80', fontWeight:600 }}>${p.paid_amount || p.amount}</td>
                <td><span className="badge badge-purple">{p.payment_mode || 'Cash'}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
