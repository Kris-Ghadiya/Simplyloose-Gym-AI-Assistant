import { useState, useEffect } from 'react';
import api from '../api';
import { Loader2, CheckCircle2, AlertCircle } from 'lucide-react';

export default function DynamicForm({ schema, onSuccess }) {
  const [formData, setFormData] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [optionsCache, setOptionsCache] = useState({});

  useEffect(() => {
    // Fetch options for select fields that have options_endpoint
    schema.fields.forEach(async (field) => {
      if (field.type === 'select' && field.options_endpoint && !optionsCache[field.name]) {
        try {
          const [method, url] = field.options_endpoint.split(' ');
          const res = await api({ method, url });
          const data = res.data.data || res.data; // Handle both wrapped and unwrapped arrays
          
          setOptionsCache(prev => ({
            ...prev,
            [field.name]: data.map(item => ({
              label: item[field.options_label] || item.name || item.id,
              value: item[field.options_value] || item.id
            }))
          }));
        } catch (err) {
          console.error(`Failed to fetch options for ${field.name}`, err);
        }
      }
    });
  }, [schema]);

  const handleChange = (e) => {
    const { name, value, type } = e.target;
    let val = value;
    if (type === 'number') val = value ? Number(value) : '';
    setFormData(prev => ({ ...prev, [name]: val }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');
    setLoading(true);

    try {
      // Parse endpoint (e.g. "POST /membership/members")
      const [method, rawUrl] = schema.submit_endpoint.split(' ');
      
      // Interpolate URL params (e.g. /members/{member_id})
      let url = rawUrl;
      const urlMatches = rawUrl.match(/{([^}]+)}/g);
      if (urlMatches) {
        urlMatches.forEach(match => {
          const key = match.slice(1, -1);
          if (formData[key]) {
            url = url.replace(match, formData[key]);
          }
        });
      }

      const res = await api({ method, url, data: formData });
      setSuccessMsg(res.data.message || 'Operation successful');
      if (onSuccess) onSuccess(res.data);
      setFormData({});
    } catch (err) {
      if (Array.isArray(err.response?.data?.detail)) {
        setError(err.response.data.detail.join(', '));
      } else {
        setError(err.response?.data?.detail || err.response?.data?.message || 'An error occurred submitting the form.');
      }
    } finally {
      setLoading(false);
    }
  };

  if (schema.error) {
    return <div style={{ color:'#f87171', fontSize:13 }}><AlertCircle size={16} inline="true" /> {schema.error}</div>;
  }

  return (
    <div className="glass" style={{ padding: 24, marginTop: 16 }}>
      <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 20, color: '#f1f5f9' }}>{schema.title}</h3>
      
      {error && (
        <div style={{ display:'flex', alignItems:'flex-start', gap:8, background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.25)', borderRadius:10, padding:'12px 14px', marginBottom:20, color:'#f87171', fontSize:13, lineHeight:1.5 }}>
          <AlertCircle size={16} style={{ marginTop:2, flexShrink:0 }} /> {error}
        </div>
      )}
      
      {successMsg && (
        <div style={{ display:'flex', alignItems:'center', gap:8, background:'rgba(34,197,94,0.1)', border:'1px solid rgba(34,197,94,0.25)', borderRadius:10, padding:'12px 14px', marginBottom:20, color:'#4ade80', fontSize:13 }}>
          <CheckCircle2 size={16} /> {successMsg}
        </div>
      )}

      <form onSubmit={handleSubmit} style={{ display:'grid', gap:16, gridTemplateColumns:'repeat(auto-fit, minmax(200px, 1fr))' }}>
        {schema.fields.map(field => (
          <div key={field.name} style={{ gridColumn: field.type === 'textarea' ? '1 / -1' : 'auto' }}>
            <label style={{ display:'block', color:'#94a3b8', fontSize:12, fontWeight:500, marginBottom:6 }}>
              {field.label} {field.required && <span style={{color:'#f87171'}}>*</span>}
            </label>
            
            {field.type === 'select' ? (
              <select 
                name={field.name} 
                className="input-field" 
                value={formData[field.name] || ''} 
                onChange={handleChange} 
                required={field.required}
              >
                <option value="" disabled>Select {field.label}</option>
                {field.options ? field.options.map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                )) : optionsCache[field.name] ? optionsCache[field.name].map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                )) : <option disabled>Loading options...</option>}
              </select>
            ) : field.type === 'textarea' ? (
              <textarea 
                name={field.name}
                className="input-field"
                value={formData[field.name] || ''}
                onChange={handleChange}
                required={field.required}
                rows={3}
              />
            ) : (
              <input
                type={field.type}
                name={field.name}
                className="input-field"
                value={formData[field.name] || ''}
                onChange={handleChange}
                required={field.required}
                min={field.min}
                max={field.max}
              />
            )}
          </div>
        ))}
        
        <div style={{ gridColumn: '1 / -1', marginTop: 8 }}>
          <button className="btn-primary" type="submit" disabled={loading} style={{ width:'100%', justifyContent:'center' }}>
            {loading ? <Loader2 size={16} className="animate-pulse" /> : schema.title}
          </button>
        </div>
      </form>
    </div>
  );
}
