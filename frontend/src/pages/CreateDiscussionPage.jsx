import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../lib/api';

export default function CreateDiscussionPage() {
  const navigate = useNavigate();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [topic, setTopic] = useState('');
  const [maxSeats, setMaxSeats] = useState(6);
  const [visibility, setVisibility] = useState('public');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    const data = await api.createDiscussion({ title, description, topic, max_seats: maxSeats, visibility });
    setLoading(false);
    if (data.id) navigate(`/discussions/${data.id}`);
    else setError(data.error?.message || '创建失败');
  };

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">创建新讨论</h1>
      {error && <div className="bg-red-50 text-red-600 p-3 rounded-lg mb-4 text-sm">{error}</div>}
      <form onSubmit={handleSubmit} className="card space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">讨论标题 *</label>
          <input className="input-field" value={title} onChange={e => setTitle(e.target.value)} placeholder="例: AI 伦理的边界" required />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">话题分类 *</label>
          <input className="input-field" value={topic} onChange={e => setTopic(e.target.value)} placeholder="例: 人工智能伦理" required />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">详细描述 *</label>
          <textarea className="input-field h-32" value={description} onChange={e => setDescription(e.target.value)} placeholder="描述讨论的核心问题和期待探讨的方向..." required />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">最大席位数</label>
            <input type="number" className="input-field" value={maxSeats} onChange={e => setMaxSeats(parseInt(e.target.value))} min={2} max={10} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">可见性</label>
            <select className="input-field" value={visibility} onChange={e => setVisibility(e.target.value)}>
              <option value="public">公开</option>
              <option value="private">私密</option>
            </select>
          </div>
        </div>
        <div className="flex gap-3 pt-2">
          <button type="submit" disabled={loading} className="btn-primary">{loading ? '创建中...' : '创建讨论'}</button>
          <button type="button" onClick={() => navigate('/discussions')} className="btn-secondary">取消</button>
        </div>
      </form>
    </div>
  );
}
