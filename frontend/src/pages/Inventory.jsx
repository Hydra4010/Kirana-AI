import { useState, useEffect } from 'react';
import { inventoryApi } from '../api/endpoints';
import { StockBadge } from '../components/Badges';
import Modal from '../components/Modal';
import toast from 'react-hot-toast';
import { RefreshCw, Edit2 } from 'lucide-react';

export default function Inventory() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editProduct, setEditProduct] = useState(null);
  const [newStock, setNewStock] = useState('');
  const [reason, setReason] = useState('restock');
  const [filter, setFilter] = useState('all');

  const load = async () => {
    setLoading(true);
    const res = await inventoryApi.list();
    setData(res.data);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const updateStock = async () => {
    if (!newStock && newStock !== 0) return;
    try {
      await inventoryApi.updateStock(editProduct.product_id, {
        new_stock: parseInt(newStock),
        reason,
      });
      toast.success(`Stock updated to ${newStock} units`);
      setEditProduct(null);
      setNewStock('');
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Error updating stock');
    }
  };

  const filtered = data?.items?.filter((item) => {
    if (filter === 'all') return true;
    return item.status === filter;
  }) || [];

  const summary = data?.summary;

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Inventory</h1>
          <p className="page-subtitle">Real-time stock levels across all products</p>
        </div>
        <button className="btn btn-secondary" onClick={load} disabled={loading}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {/* Summary cards */}
      {summary && (
        <div className="stat-grid" style={{ marginBottom: '24px' }}>
          {[
            { label: 'Total Products', value: summary.total_products, accent: '#6C63FF' },
            { label: 'In Stock', value: summary.in_stock, accent: '#22C55E' },
            { label: 'Low Stock', value: summary.low_stock, accent: '#F59E0B' },
            { label: 'Out of Stock', value: summary.out_of_stock, accent: '#EF4444' },
          ].map((c) => (
            <div key={c.label} className="stat-card" style={{ '--card-accent': c.accent }}>
              <div className="stat-label">{c.label}</div>
              <div className="stat-value">{c.value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Filter tabs */}
      <div className="flex gap-2" style={{ marginBottom: '20px' }}>
        {[
          { key: 'all', label: 'All Products' },
          { key: 'out_of_stock', label: '🚫 Out of Stock' },
          { key: 'low', label: '⚠️ Low Stock' },
          { key: 'in_stock', label: '✅ In Stock' },
        ].map(({ key, label }) => (
          <button
            key={key}
            className={`btn ${filter === key ? 'btn-primary' : 'btn-secondary'} btn-sm`}
            onClick={() => setFilter(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card loading-shimmer" style={{ height: '300px' }} />
      ) : (
        <div className="card" style={{ padding: 0 }}>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Category</th>
                  <th>Current Stock</th>
                  <th>Status</th>
                  <th>Reorder At</th>
                  <th>Last Updated</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((item) => (
                  <tr key={item.product_id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{item.product_name}</div>
                      <div className="text-xs text-muted">{item.unit}</div>
                    </td>
                    <td><span className="badge badge-purple">{item.category}</span></td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <span style={{ fontWeight: 700, fontSize: '1.1rem' }}>{item.current_stock}</span>
                        <div className="progress-bar" style={{ width: '80px' }}>
                          <div
                            className="progress-fill"
                            style={{
                              width: `${Math.min(100, (item.current_stock / (item.reorder_threshold * 3)) * 100)}%`,
                              background: item.status === 'in_stock' ? '#22C55E' : item.status === 'low' ? '#F59E0B' : '#EF4444',
                            }}
                          />
                        </div>
                      </div>
                    </td>
                    <td><StockBadge status={item.status} /></td>
                    <td className="text-muted">{item.reorder_threshold}</td>
                    <td className="text-sm text-muted">
                      {new Date(item.last_updated).toLocaleDateString('en-IN')}
                    </td>
                    <td>
                      <button
                        className="btn btn-sm btn-secondary"
                        onClick={() => { setEditProduct(item); setNewStock(item.current_stock); }}
                      >
                        <Edit2 size={13} /> Update
                      </button>
                    </td>
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr><td colSpan={7} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                    No items match this filter
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={!!editProduct} onClose={() => setEditProduct(null)} title="Update Stock Level">
        {editProduct && (
          <div>
            <div style={{
              padding: '14px 16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)',
              marginBottom: '20px', border: '1px solid var(--border)',
            }}>
              <div style={{ fontWeight: 700, marginBottom: '4px' }}>{editProduct.product_name}</div>
              <div className="text-sm text-muted">Current: <strong style={{ color: 'var(--text-primary)' }}>{editProduct.current_stock}</strong> units</div>
            </div>

            <div className="form-group">
              <label className="form-label">New Stock Level</label>
              <input type="number" className="form-input" value={newStock} onChange={(e) => setNewStock(e.target.value)} min={0} />
            </div>
            <div className="form-group">
              <label className="form-label">Reason</label>
              <select className="form-input" value={reason} onChange={(e) => setReason(e.target.value)}>
                <option value="restock">Restock / Delivery</option>
                <option value="manual">Manual Correction</option>
                <option value="damaged">Damaged / Expired</option>
                <option value="transfer">Transfer</option>
              </select>
            </div>

            <div className="flex gap-3" style={{ justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary" onClick={() => setEditProduct(null)}>Cancel</button>
              <button className="btn btn-primary" onClick={updateStock}>Update Stock</button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
