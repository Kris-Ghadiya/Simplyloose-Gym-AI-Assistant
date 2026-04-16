import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { Search, Plus, Loader2, Trash2 } from 'lucide-react';
import DynamicForm from '../components/DynamicForm';

export default function MembersPage() {
  const { isAdmin } = useAuth();
  const [members, setMembers] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);

  const fetchMembers = async () => {
    setLoading(true);
    try {
      const res = await api.get('/membership/members', { params: { search, page } });
      setMembers(res.data.data);
      setTotal(res.data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchMembers(); }, [search, page]);

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this member?')) return;
    try {
      await api.delete(`/membership/members/${id}`);
      fetchMembers();
    } catch (err) {
      alert(err.response?.data?.detail || 'Delete failed');
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:24 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc' }}>Members</h1>
          <p style={{ color: '#94a3b8', fontSize: 14 }}>{total} total registered members</p>
        </div>
        
        <div style={{ display:'flex', gap:12 }}>
          <div style={{ position:'relative', width:260 }}>
            <Search size={16} style={{ position:'absolute', left:12, top:'50%', transform:'translateY(-50%)', color:'#64748b' }} />
            <input 
              type="text" 
              placeholder="Search members..." 
              className="input-field" 
              style={{ paddingLeft: 36, borderRadius: 20 }}
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            />
          </div>
          {isAdmin && (
            <button className="btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
              <Plus size={16} /> Add Member
            </button>
          )}
        </div>
      </div>

      {showAddForm && isAdmin && (
        <div style={{ marginBottom: 32 }}>
          <DynamicForm 
            schema={{
              title: "Create New Member",
              submit_endpoint: "POST /membership/members",
              fields: [
                { name: "first_name", label: "First Name", type: "text", required: true },
                { name: "last_name", label: "Last Name", type: "text", required: true },
                { name: "email", label: "Email", type: "email", required: true },
                { name: "mobile_no", label: "Mobile No", type: "text", required: true },
                { name: "gender", label: "Gender", type: "select", options: [
                  {label:"Male",value:"M"},{label:"Female",value:"F"}
                ] }
              ]
            }} 
            onSuccess={() => { setShowAddForm(false); fetchMembers(); }}
          />
        </div>
      )}

      <div className="glass" style={{ borderRadius: 12, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Email</th>
              <th>Mobile</th>
              <th>Join Date</th>
              {isAdmin && <th style={{ textAlign:'right' }}>Actions</th>}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40 }}><Loader2 className="animate-pulse" size={24} style={{ margin:'0 auto', color:'#6366f1' }}/></td></tr>
            ) : members.length === 0 ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40, color:'#64748b' }}>No members found.</td></tr>
            ) : (
              members.map(m => (
                <tr key={m.id}>
                  <td style={{ fontWeight:600, color:'#94a3b8' }}>#{m.id}</td>
                  <td style={{ color:'#f1f5f9', fontWeight:500 }}>{m.first_name} {m.last_name}</td>
                  <td>{m.email}</td>
                  <td>{m.mobile_no}</td>
                  <td>{new Date(m.join_date).toLocaleDateString()}</td>
                  {isAdmin && (
                    <td style={{ textAlign:'right' }}>
                      <button className="btn-danger" onClick={() => handleDelete(m.id)} title="Delete Member">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
