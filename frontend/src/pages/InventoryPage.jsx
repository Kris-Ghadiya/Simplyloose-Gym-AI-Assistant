import { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import { Search, Plus, Loader2 } from 'lucide-react';
import DynamicForm from '../components/DynamicForm';

export default function InventoryPage() {
  const { isAdmin } = useAuth();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);

  const fetchInventory = async () => {
    setLoading(true);
    try {
      const res = await api.get('/inventory/', { params: { search, page } });
      setItems(res.data.data);
      setTotal(res.data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchInventory(); }, [search, page]);

  return (
    <div className="animate-fade-in">
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:24 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: '#f8fafc' }}>Inventory</h1>
          <p style={{ color: '#94a3b8', fontSize: 14 }}>{total} items in stock</p>
        </div>
        
        <div style={{ display:'flex', gap:12 }}>
          <div style={{ position:'relative', width:260 }}>
            <Search size={16} style={{ position:'absolute', left:12, top:'50%', transform:'translateY(-50%)', color:'#64748b' }} />
            <input 
              type="text" 
              placeholder="Search items..." 
              className="input-field" 
              style={{ paddingLeft: 36, borderRadius: 20 }}
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            />
          </div>
          {isAdmin && (
            <button className="btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
              <Plus size={16} /> Add Item
            </button>
          )}
        </div>
      </div>

      {showAddForm && isAdmin && (
        <div style={{ marginBottom: 32 }}>
          <DynamicForm 
            schema={{
              title: "Add Inventory Item",
              submit_endpoint: "POST /inventory/",
              fields: [
                { name: "item_name", label: "Item Name", type: "text", required: true },
                { name: "brand_id", label: "Brand ID", type: "number" },
                { name: "category_id", label: "Category ID", type: "number" },
                { name: "quantity", label: "Initial Quantity", type: "number", required: true },
                { name: "unit_price", label: "Unit Price ($)", type: "number" },
              ]
            }} 
            onSuccess={() => { setShowAddForm(false); fetchInventory(); }}
          />
        </div>
      )}

      <div className="glass" style={{ borderRadius: 12, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Item Name</th>
              <th>Brand</th>
              <th>Category</th>
              <th>Quantity</th>
              <th>Unit Price</th>
              <th>Supplier</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40 }}><Loader2 className="animate-pulse" size={24} style={{ margin:'0 auto', color:'#6366f1' }}/></td></tr>
            ) : items.length === 0 ? (
              <tr><td colSpan="6" style={{ textAlign:'center', padding:40, color:'#64748b' }}>No items found.</td></tr>
            ) : (
              items.map(i => (
                <tr key={i.id}>
                  <td style={{ color:'#f1f5f9', fontWeight:500 }}>{i.item_name}</td>
                  <td style={{ color:'#e2e8f0' }}>{i.brand_name || '—'}</td>
                  <td><span className="badge badge-purple">{i.category_name || 'General'}</span></td>
                  <td>
                    <span style={{ 
                      fontWeight: 600, 
                      color: i.quantity <= 10 ? '#ef4444' : i.quantity <= 50 ? '#eab308' : '#10b981'
                    }}>
                      {i.quantity}
                    </span>
                  </td>
                  <td>{i.unit_price ? `$${i.unit_price}` : '—'}</td>
                  <td style={{ color:'#94a3b8' }}>{i.supplier_name || '—'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
