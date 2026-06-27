import { useState, useEffect } from 'react';
import { suppliersApi } from '../api/endpoints';
import Modal from '../components/Modal';
import toast from 'react-hot-toast';
import { Plus, Edit2, Trash2, Truck } from 'lucide-react';

function SupplierForm({ initial, onSave, onClose }) {
  const [form, setForm] = useState(initial || {
    name: '', contact_name: '', phone: '', email: '', address: '', lead_time_days: 2,
  });
  const handle = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSave(form); }}>
      <div className="form-row">
        <div className="form-group">
          <label className="form-label">Supplier Name</label>
          <input name="name" className="form-input" value={form.name} onChange={handle} placeholder="Gujarat Dairy Co-op" required />
        </div>
        <div className="form-group">
          <label className="form-label">Contact Person</label>
          <input name="contact_name" className="form-input" value={form.contact_name} onChange={handle} placeholder="Suresh Patel" required />
        </div>
      </div>
      <div className="form-row">
        <div className="form-group">
          <label className="form-label">Phone</label>
          <input name="phone" className="form-input" value={form.phone} onChange={handle} placeholder="+919988776655" required />
        </div>
        <div className="form-group">
          <label className="form-label">Lead Time (days)</label>
          <input name="lead_time_days" type="number" className="form-input" value={form.lead_time_days} onChange={handle} />
        </div>
      </div>
      <div className="form-group">
        <label className="form-label">Email</label>
        <input name="email" type="email" className="form-input" value={form.email} onChange={handle} placeholder="supplier@email.com" />
      </div>
      <div className="form-group">
        <label className="form-label">Address</label>
        <input name="address" className="form-input" value={form.address} onChange={handle} placeholder="Anand, Gujarat" />
      </div>
      <div className="flex gap-3" style={{ justifyContent: 'flex-end' }}>
        <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
        <button type="submit" className="btn btn-primary">{initial ? 'Update' : 'Add Supplier'}</button>
      </div>
    </form>
  );
}

export default function Suppliers() {
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);

  const load = async () => {
    setLoading(true);
    const res = await suppliersApi.list();
    setSuppliers(res.data || []);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const save = async (form) => {
    try {
      if (editing) {
        await suppliersApi.update(editing.id, form);
        toast.success('Supplier updated!');
      } else {
        await suppliersApi.create(form);
        toast.success('Supplier added!');
      }
      setShowModal(false);
      setEditing(null);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Error saving supplier');
    }
  };

  const del = async (id, name) => {
    if (!confirm(`Remove "${name}"?`)) return;
    await suppliersApi.delete(id);
    toast.success('Supplier removed');
    load();
  };

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Suppliers</h1>
          <p className="page-subtitle">Manage your supplier contacts ({suppliers.length})</p>
        </div>
        <button className="btn btn-primary" onClick={() => { setEditing(null); setShowModal(true); }}>
          <Plus size={18} /> Add Supplier
        </button>
      </div>

      {loading ? (
        <div className="card loading-shimmer" style={{ height: '300px' }} />
      ) : suppliers.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon"><Truck size={64} /></div>
            <div className="empty-state-title">No suppliers yet</div>
            <button className="btn btn-primary" style={{ marginTop: '16px' }} onClick={() => setShowModal(true)}>
              <Plus size={16} /> Add First Supplier
            </button>
          </div>
        </div>
      ) : (
        <div className="grid-3" style={{ gap: '16px' }}>
          {suppliers.map((s) => (
            <div key={s.id} className="card" style={{ position: 'relative' }}>
              <div style={{ position: 'absolute', top: '16px', right: '16px', display: 'flex', gap: '6px' }}>
                <button className="btn btn-sm btn-secondary btn-icon" onClick={() => { setEditing(s); setShowModal(true); }}><Edit2 size={13} /></button>
                <button className="btn btn-sm btn-danger btn-icon" onClick={() => del(s.id, s.name)}><Trash2 size={13} /></button>
              </div>
              <div style={{ fontSize: '2rem', marginBottom: '12px' }}>🏭</div>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '4px', paddingRight: '60px' }}>{s.name}</h3>
              <p className="text-sm text-secondary" style={{ marginBottom: '14px' }}>{s.contact_name}</p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div className="text-sm">📞 {s.phone}</div>
                {s.email && <div className="text-sm text-muted">✉️ {s.email}</div>}
                {s.address && <div className="text-sm text-muted">📍 {s.address}</div>}
                <div style={{ marginTop: '8px' }}>
                  <span className="badge badge-info">🚚 {s.lead_time_days} day delivery</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={showModal} onClose={() => { setShowModal(false); setEditing(null); }}
        title={editing ? 'Edit Supplier' : 'Add New Supplier'}>
        <SupplierForm initial={editing} onSave={save} onClose={() => { setShowModal(false); setEditing(null); }} />
      </Modal>
    </div>
  );
}
