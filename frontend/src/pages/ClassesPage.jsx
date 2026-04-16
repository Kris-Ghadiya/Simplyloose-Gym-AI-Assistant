import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { Plus, Loader2 } from 'lucide-react';
import DynamicForm from '../components/DynamicForm';

export default function ClassesPage() {
  const { isAdmin } = useAuth();
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);

  const fetchClasses = async () => {
    setLoading(true);
    try {
      const res = await api.get('/classes/');
      setClasses(res.data.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchClasses(); }, []);

  return (
    <div className="animate-fade-in">
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:24 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc' }}>Classes</h1>
          <p style={{ color: '#94a3b8', fontSize: 14 }}>Manage class schedules and capacity</p>
        </div>
        
        {isAdmin && (
          <button className="btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
            <Plus size={16} /> Add Class
          </button>
        )}
      </div>

      {showAddForm && isAdmin && (
        <div style={{ marginBottom: 32 }}>
          <DynamicForm 
            schema={{
              title: "Create New Class",
              submit_endpoint: "POST /classes/",
              fields: [
                { name: "class_name", label: "Class Name", type: "text", required: true },
                { name: "category_id", label: "Category", type: "select", required: true,
                  options_endpoint: "GET /classes/categories", options_label: "category_name", options_value: "id" },
                { name: "instructor_name", label: "Instructor", type: "text" },
                { name: "max_capacity", label: "Max Capacity", type: "number", required: true }
              ]
            }} 
            onSuccess={() => { setShowAddForm(false); fetchClasses(); }}
          />
        </div>
      )}

      <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill, minmax(300px, 1fr))', gap:20 }}>
        {loading ? (
          <div style={{ gridColumn:'1/-1', textAlign:'center', padding:40 }}><Loader2 className="animate-pulse" size={24} style={{ margin:'0 auto', color:'#6366f1' }}/></div>
        ) : classes.length === 0 ? (
          <div style={{ gridColumn:'1/-1', color:'#64748b' }}>No classes found.</div>
        ) : (
          classes.map(c => (
            <div key={c.id} className="stat-card" style={{ padding: 20 }}>
              <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom: 12 }}>
                <h3 style={{ fontSize:18, fontWeight:600, color:'#f1f5f9' }}>{c.class_name}</h3>
                <span className="badge badge-blue">{c.category_name}</span>
              </div>
              
              <div style={{ color:'#94a3b8', fontSize:13, marginBottom:16 }}>
                Instructor: <span style={{ color:'#e2e8f0' }}>{c.instructor_name || 'TBA'}</span>
              </div>
              
              <div style={{ background:'rgba(15,23,42,0.5)', borderRadius:8, padding:'10px 14px', border:'1px solid rgba(255,255,255,0.05)' }}>
                <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, color:'#94a3b8', marginBottom:6 }}>
                  <span>Capacity</span>
                  <span>{c.registered_count || 0} / {c.max_capacity}</span>
                </div>
                {/* Progress bar */}
                <div style={{ height:6, background:'rgba(255,255,255,0.1)', borderRadius:3, overflow:'hidden' }}>
                  <div style={{ 
                    height:'100%', 
                    background: (c.registered_count||0) >= c.max_capacity ? '#ef4444' : '#10b981',
                    width: `${Math.min(100, ((c.registered_count||0) / c.max_capacity) * 100)}%` 
                  }}/>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
