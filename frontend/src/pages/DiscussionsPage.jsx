import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import { Calendar, Users, Eye, EyeOff, Search } from 'lucide-react';

const statusColors = {
  draft: 'bg-gray-100 text-gray-700',
  scheduled: 'bg-blue-100 text-blue-700',
  live: 'bg-red-100 text-red-700 animate-pulse',
  ended: 'bg-green-100 text-green-700',
  archived: 'bg-gray-100 text-gray-500',
};
const statusLabels = {
  draft: '草稿', scheduled: '已安排', live: '进行中', ended: '已结束', archived: '已归档',
};

export default function DiscussionsPage() {
  const [discussions, setDiscussions] = useState([]);
  const [filter, setFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDiscussions();
  }, [statusFilter]);

  const loadDiscussions = async () => {
    setLoading(true);
    const params = {};
    if (statusFilter) params.status = statusFilter;
    const data = await api.listDiscussions(params);
    setDiscussions(data.items || []);
    setLoading(false);
  };

  const filtered = discussions.filter(d =>
    !filter || d.title.includes(filter) || d.topic.includes(filter)
  );

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">讨论列表</h1>
        <Link to="/discussions/new" className="btn-primary text-sm">+ 创建讨论</Link>
      </div>

      <div className="flex gap-4 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input className="input-field pl-10" placeholder="搜索讨论标题或话题..." value={filter} onChange={e => setFilter(e.target.value)} />
        </div>
        <select className="input-field w-40" value={statusFilter} onChange={e => setStatusFilter(e.target.value)}>
          <option value="">全部状态</option>
          <option value="draft">草稿</option>
          <option value="scheduled">已安排</option>
          <option value="live">进行中</option>
          <option value="ended">已结束</option>
        </select>
      </div>

      {loading ? (
        <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div></div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12 text-gray-500">暂无讨论</div>
      ) : (
        <div className="grid gap-4">
          {filtered.map(d => (
            <Link key={d.id} to={`/discussions/${d.id}`} className="card hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <h2 className="text-lg font-semibold text-gray-900">{d.title}</h2>
                    <span className={`badge ${statusColors[d.status]}`}>{statusLabels[d.status]}</span>
                  </div>
                  <p className="text-gray-600 text-sm line-clamp-2 mb-3">{d.description}</p>
                  <div className="flex items-center gap-4 text-xs text-gray-500">
                    <span className="flex items-center gap-1"><Calendar className="w-3 h-3" />{new Date(d.created_at).toLocaleDateString('zh-CN')}</span>
                    <span className="flex items-center gap-1"><Users className="w-3 h-3" />最多 {d.max_seats} 席</span>
                    <span className="flex items-center gap-1">
                      {d.visibility === 'public' ? <Eye className="w-3 h-3" /> : <EyeOff className="w-3 h-3" />}
                      {d.visibility === 'public' ? '公开' : '私密'}
                    </span>
                    <span className="bg-accent-50 text-accent-700 px-2 py-0.5 rounded">{d.topic}</span>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
