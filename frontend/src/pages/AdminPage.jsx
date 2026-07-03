import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { CheckCircle, XCircle, Users, Shield } from 'lucide-react';

export default function AdminPage() {
  const [tab, setTab] = useState('pending');
  const [experts, setExperts] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [rejectReason, setRejectReason] = useState({});

  useEffect(() => { loadData(); }, [tab]);

  const loadData = async () => {
    setLoading(true);
    if (tab === 'users') {
      const data = await api.adminListUsers();
      setUsers(data.items || data || []);
    } else {
      const data = await api.adminListExperts(tab);
      setExperts(data.items || data || []);
    }
    setLoading(false);
  };

  const approve = async (id) => {
    await api.adminApproveExpert(id);
    loadData();
  };

  const reject = async (id) => {
    const reason = rejectReason[id];
    if (!reason || reason.length < 10) { alert('拒绝理由至少10个字符'); return; }
    await api.adminRejectExpert(id, reason);
    loadData();
  };

  return (
    <div>
      <div className="flex items-center gap-2 mb-6">
        <Shield className="w-6 h-6 text-accent-600" />
        <h1 className="text-2xl font-bold">管理后台</h1>
      </div>

      <div className="flex gap-2 mb-6">
        {[['pending', '待审核'], ['approved', '已通过'], ['rejected', '已拒绝'], ['users', '用户管理']].map(([key, label]) => (
          <button key={key} onClick={() => setTab(key)}
            className={`px-4 py-2 rounded-lg text-sm font-medium ${tab === key ? 'bg-accent-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-100'}`}>
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent-600"></div></div>
      ) : tab === 'users' ? (
        <div className="grid gap-3">
          {(Array.isArray(users) ? users : []).map(u => (
            <div key={u.id} className="card flex items-center justify-between">
              <div>
                <p className="font-medium">{u.nickname || u.email}</p>
                <p className="text-xs text-gray-500">{u.email} · {u.role} · {u.status}</p>
              </div>
              <span className={`badge ${u.role === 'admin' ? 'bg-accent-100 text-accent-700' : 'bg-gray-100 text-gray-600'}`}>{u.role}</span>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid gap-3">
          {(Array.isArray(experts) ? experts : []).map(exp => (
            <div key={exp.id} className="card">
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-medium text-lg">{exp.real_name}</p>
                  <p className="text-sm text-gray-500">{exp.title}</p>
                  <p className="text-sm text-gray-600 mt-2">{exp.bio}</p>
                  <div className="flex flex-wrap gap-1 mt-2">
                    {(exp.expertise_tags || []).map(t => (
                      <span key={t} className="badge bg-primary-50 text-primary-700">{t}</span>
                    ))}
                  </div>
                  {exp.rejection_reason && (
                    <p className="text-sm text-red-500 mt-2">拒绝原因: {exp.rejection_reason}</p>
                  )}
                </div>
                {tab === 'pending' && (
                  <div className="flex flex-col gap-2 items-end">
                    <button onClick={() => approve(exp.id)} className="flex items-center gap-1 text-sm text-green-600 hover:text-green-700">
                      <CheckCircle className="w-4 h-4" />批准
                    </button>
                    <div className="flex gap-1">
                      <input className="input-field text-xs w-48" placeholder="拒绝理由(≥10字)"
                        value={rejectReason[exp.id] || ''}
                        onChange={e => setRejectReason({...rejectReason, [exp.id]: e.target.value})} />
                      <button onClick={() => reject(exp.id)} className="flex items-center gap-1 text-sm text-red-600 hover:text-red-700">
                        <XCircle className="w-4 h-4" />拒绝
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
          {(Array.isArray(experts) ? experts : []).length === 0 && (
            <div className="card text-center text-gray-500 py-8">暂无数据</div>
          )}
        </div>
      )}
    </div>
  );
}
