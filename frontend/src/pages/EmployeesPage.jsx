import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { Search, Loader2 } from 'lucide-react';

export default function EmployeesPage() {
  const { isAdmin } = useAuth();
  const [employees, setEmployees] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  if (!isAdmin) {
    return <div style={{ color:'#f87171', padding:40, textAlign:'center' }}>Access Denied. Admins only.</div>;
  }

  const fetchEmployees = async () => {
    setLoading(true);
    try {
      const res = await api.get('/employees/', { params: { search, page } });
      setEmployees(res.data.data);
      setTotal(res.data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchEmployees(); }, [search, page]);

  return (
    <div className="animate-fade-in">
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:24 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc' }}>Employees</h1>
          <p style={{ color: '#94a3b8', fontSize: 14 }}>{total} staff members</p>
        </div>
        
        <div style={{ display:'flex', gap:12 }}>
          <div style={{ position:'relative', width:260 }}>
            <Search size={16} style={{ position:'absolute', left:12, top:'50%', transform:'translateY(-50%)', color:'#64748b' }} />
            <input 
              type="text" 
              placeholder="Search staff..." 
              className="input-field" 
              style={{ paddingLeft: 36, borderRadius: 20 }}
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            />
          </div>
        </div>
      </div>

      <div className="glass" style={{ borderRadius: 12, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Role</th>
              <th>Designation</th>
              <th>Mobile</th>
              <th>Join Date</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40 }}><Loader2 className="animate-pulse" size={24} style={{ margin:'0 auto', color:'#6366f1' }}/></td></tr>
            ) : employees.length === 0 ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40, color:'#64748b' }}>No employees found.</td></tr>
            ) : (
              employees.map(e => (
                <tr key={e.id}>
                  <td style={{ fontWeight:600, color:'#94a3b8' }}>#{e.id}</td>
                  <td style={{ color:'#f1f5f9', fontWeight:500 }}>{e.first_name} {e.last_name}</td>
                  <td>
                    <span className={`badge badge-${e.role === 'admin' ? 'purple' : 'blue'}`}>
                      {e.role || 'staff'}
                    </span>
                  </td>
                  <td>{e.designation || '—'}</td>
                  <td>{e.mobile_no}</td>
                  <td>{new Date(e.join_date).toLocaleDateString()}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
