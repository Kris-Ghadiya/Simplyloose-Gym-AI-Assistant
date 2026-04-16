import { useState, useRef, useEffect } from 'react';
import api from '../api';
import { Send, Bot, User, Loader2, Sparkles, AlertCircle } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import DynamicForm from '../components/DynamicForm';

export default function ChatPage() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const scrollRef = useRef(null);

  // Check LLM status on mount
  useEffect(() => {
    api.get('/ai/chat/status').then(res => setStatus(res.data)).catch(console.error);
  }, []);

  // Auto-scroll to bottom of chat
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMsg = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setLoading(true);

    try {
      const res = await api.post('/ai/chat', { message: userMsg });
      setMessages(prev => [...prev, { role: 'assistant', data: res.data }]);
    } catch (err) {
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        data: { response_type: 'error', message: err.response?.data?.detail || 'Connection to AI failed.' }
      }]);
    } finally {
      setLoading(false);
    }
  };

  const renderResponseData = (data, idx) => {
    if (!data) return null;

    if (data.response_type === 'text') {
      return <div style={{ whiteSpace:'pre-wrap' }}>{data.message}</div>;
    }
    if (data.response_type === 'error') {
      return (
        <div style={{ color:'#f87171', display:'flex', alignItems:'flex-start', gap:8 }}>
          <AlertCircle size={18} style={{ marginTop:2 }}/>
          <span>{data.message}</span>
        </div>
      );
    }
    if (data.response_type === 'summary') {
      return (
        <div>
          <h4 style={{ fontSize:15, fontWeight:600, color:'#f1f5f9', marginBottom:12 }}>{data.title}</h4>
          <div style={{ display:'flex', flexWrap:'wrap', gap:12 }}>
            {Object.entries(data.data || {}).map(([c, v]) => (
              <div key={c} style={{ background:'rgba(0,0,0,0.2)', padding:'10px 16px', borderRadius:8, border:'1px solid rgba(255,255,255,0.05)' }}>
                <div style={{ fontSize:11, color:'#94a3b8', textTransform:'uppercase', marginBottom:4 }}>{c.replace(/_/g,' ')}</div>
                <div style={{ fontSize:18, fontWeight:700, color:'#6366f1' }}>{v}</div>
              </div>
            ))}
          </div>
        </div>
      );
    }
    if (data.response_type === 'chart') {
      return (
        <div style={{ width:'100%', maxWidth: 500 }}>
          <h4 style={{ fontSize:15, fontWeight:600, color:'#f1f5f9', marginBottom:16 }}>{data.title}</h4>
          <div style={{ height: 250, width: '100%', background:'rgba(0,0,0,0.1)', borderRadius:8, padding:'16px 16px 0 0' }}>
            <ResponsiveContainer>
              <BarChart data={data.data}>
                <XAxis dataKey={data.x_key} stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background:'rgba(15,23,42,0.9)', border:'1px solid rgba(99,102,241,0.2)', borderRadius:8, color:'#fff', fontSize:12 }} />
                <Bar dataKey={data.y_key} fill="#6366f1" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      );
    }
    if (data.response_type === 'table') {
      return (
        <div style={{ width:'100%', overflowX:'auto' }}>
          <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:12 }}>
            <h4 style={{ fontSize:15, fontWeight:600, color:'#f1f5f9' }}>{data.title}</h4>
            {data.total !== undefined && <span className="badge badge-purple">{data.total} records</span>}
          </div>
          <table className="data-table" style={{ background:'rgba(0,0,0,0.2)', borderRadius:8, overflow:'hidden' }}>
            <thead>
              <tr>
                {data.columns?.map(c => <th key={c}>{c.replace(/_/g,' ')}</th>)}
              </tr>
            </thead>
            <tbody>
              {data.rows?.map((row, i) => (
                <tr key={i}>
                  {data.columns?.map(c => <td key={`${i}-${c}`}>{row[c] !== null ? String(row[c]) : '—'}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }
    if (data.response_type === 'form') {
      return (
        <div>
          <div style={{ marginBottom:12 }}>{data.message}</div>
          <DynamicForm 
            schema={data.schema} 
            onSuccess={(res) => {
              setMessages(prev => [...prev.slice(0, prev.length-1), 
                { role: 'assistant', data: { response_type: 'summary', title: 'Success', data: res } } 
              ]);
            }} 
          />
        </div>
      );
    }
    return <div>Unsupported response type</div>;
  };

  return (
    <div className="animate-fade-in" style={{ display:'flex', flexDirection:'column', height:'calc(100vh - 56px)' }}>
      {/* Header */}
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc', display:'flex', alignItems:'center', gap:8 }}>
            AI Assistant <Sparkles size={20} color="#8b5cf6" />
          </h1>
          <p style={{ color: '#94a3b8', fontSize: 13, marginTop:4 }}>
            Ask natural language questions about your gym data or perform actions.
          </p>
        </div>
        {status && (
          <div className={`badge ${status.llm_available ? 'badge-green' : 'badge-yellow'}`} title={status.message}>
            {status.mode === 'llm' ? 'OpenAI Active' : 'Fallback Rules Active'}
          </div>
        )}
      </div>

      {/* Chat Area */}
      <div className="glass" style={{ flex:1, display:'flex', flexDirection:'column', overflow:'hidden', borderRadius:16 }}>
        
        {/* Messages */}
        <div ref={scrollRef} style={{ flex:1, overflowY:'auto', padding:24, display:'flex', flexDirection:'column', gap:24 }}>
          {messages.length === 0 ? (
             <div style={{ margin:'auto', textAlign:'center', color:'#64748b', maxWidth:400 }}>
                <Bot size={48} style={{ margin:'0 auto 16px', opacity:0.3 }} />
                <h3 style={{ fontSize:18, fontWeight:600, color:'#94a3b8', marginBottom:8 }}>How can I help you?</h3>
                <p style={{ fontSize:14, lineHeight:1.6 }}>Try asking me to <strong>"Show expiring memberships"</strong>, <strong>"Register a new member"</strong>, or <strong>"What was the revenue last month?"</strong></p>
             </div>
          ) : (
            messages.map((m, i) => (
              <div key={i} className="animate-slide-in" style={{ 
                display:'flex', 
                flexDirection: m.role === 'user' ? 'row-reverse' : 'row',
                gap: 12, alignItems: 'flex-start' 
              }}>
                <div style={{ 
                  width:32, height:32, borderRadius:'50%', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0,
                  background: m.role === 'user' ? '#6366f1' : 'rgba(99,102,241,0.15)',
                  color: m.role === 'user' ? 'white' : '#8b5cf6'
                }}>
                  {m.role === 'user' ? <User size={16} /> : <Bot size={18} />}
                </div>
                
                <div className={m.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-ai'}>
                  {m.role === 'user' ? m.content : renderResponseData(m.data, i)}
                  
                  {m.role === 'assistant' && m.data?.intent && m.data?.response_type !== 'error' && (
                    <div style={{ marginTop:16, paddingTop:12, borderTop:'1px solid rgba(255,255,255,0.05)', display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                      <span style={{ fontSize:10, color:'#64748b', fontFamily:'monospace' }}>
                        intent: {m.data.intent.domain}.{m.data.intent.action}
                      </span>
                      {m.data.llm_powered && <Sparkles size={11} color="#64748b" />}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          
          {loading && (
            <div className="animate-fade-in" style={{ display:'flex', gap: 12 }}>
              <div style={{ width:32, height:32, borderRadius:'50%', display:'flex', alignItems:'center', justifyContent:'center', background:'rgba(99,102,241,0.15)', color:'#8b5cf6' }}>
                <Bot size={18} />
              </div>
              <div className="chat-bubble-ai" style={{ display:'flex', alignItems:'center', gap:8, color:'#94a3b8' }}>
                <Loader2 size={16} className="animate-pulse" /> Processing intent...
              </div>
            </div>
          )}
        </div>

        {/* Input Form */}
        <form onSubmit={handleSend} style={{ padding: '16px 24px', background:'rgba(10,15,30,0.5)', borderTop:'1px solid rgba(99,102,241,0.1)', display:'flex', gap:12 }}>
          <input
            type="text"
            placeholder="Type a query or action..."
            className="input-field"
            style={{ flex:1, borderRadius:12, padding:'14px 20px', fontSize:15, background:'rgba(15,23,42,0.6)' }}
            value={input}
            onChange={e => setInput(e.target.value)}
            disabled={loading}
            autoFocus
          />
          <button type="submit" className="btn-primary" disabled={loading || !input.trim()} style={{ borderRadius:12, padding:'0 24px' }}>
            <Send size={18} />
          </button>
        </form>

      </div>
    </div>
  );
}
