import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { Award, CheckCircle, XCircle, Clock } from 'lucide-react';

const PRESET_DOMAIN_TAGS = ['伦理学', '政治哲学', '认知科学', '人工智能', '逻辑学', '社会学', '美学', '语言学', '科技哲学', '法学'];
const PRESET_STYLE_TAGS = ['苏格拉底式追问', '案例驱动论证', '形式逻辑推演', '思想实验构建', '跨学科比照', '辩证分析'];

export default function ExpertApplyPage() {
  const { user } = useAuth();
  const [myExpert, setMyExpert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ real_name: '', title: '', bio: '', expertise_tags: [], avatar_url: '' });
  const [customTag, setCustomTag] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { loadMyExpert(); }, []);

  const loadMyExpert = async () => {
    const data = await api.getMyExpert();
    if (data && !data.error) setMyExpert(data);
    setLoading(false);
  };

  const toggleTag = (tag) => {
    setForm(f => ({
      ...f,
      expertise_tags: f.expertise_tags.includes(tag)
        ? f.expertise_tags.filter(t => t !== tag)
        : [...f.expertise_tags, tag]
    }));
  };

  const addCustomTag = () => {
    if (customTag && !form.expertise_tags.includes(customTag)) {
      setForm(f => ({ ...f, expertise_tags: [...f.expertise_tags, customTag] }));
      setCustomTag('');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.expertise_tags.length === 0) { setError('请至少选择一个专业标签'); return; }
    setSubmitting(true);
    setError('');
    const data = await api.applyExpert(form);
    setSubmitting(false);
    if (data.id || data.user_id) {
      setSuccess('专家申请已提交，请等待管理员审核');
      loadMyExpert();
    } else {
      setError(data.error?.message || '申请失败');
    }
  };

  if (loading) return <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div></div>;

  if (myExpert) {
    const statusInfo = {
      pending: { icon: Clock, color: 'text-yellow-600', bg: 'bg-yellow-50', label: '待审核' },
      approved: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50', label: '已认证' },
      rejected: { icon: XCircle, color: 'text-red-600', bg: 'bg-red-50', label: '已拒绝' },
    };
    const si = statusInfo[myExpert.status] || statusInfo.pending;
    const StatusIcon = si.icon;
    return (
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-bold mb-6">我的专家档案</h1>
        <div className="card">
          <div className={`flex items-center gap-2 ${si.bg} ${si.color} p-3 rounded-lg mb-4`}>
            <StatusIcon className="w-5 h-5" />
            <span className="font-medium">{si.label}</span>
            {myExpert.rejection_reason && <span className="text-sm ml-2">原因: {myExpert.rejection_reason}</span>}
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div><span className="text-gray-500">姓名:</span> <span className="font-medium">{myExpert.real_name}</span></div>
            <div><span className="text-gray-500">头衔:</span> <span className="font-medium">{myExpert.title}</span></div>
            <div className="col-span-2"><span className="text-gray-500">简介:</span> <p className="mt-1">{myExpert.bio}</p></div>
            <div className="col-span-2">
              <span className="text-gray-500">专业领域:</span>
              <div className="flex flex-wrap gap-1 mt-1">
                {(myExpert.expertise_tags || []).map(t => (
                  <span key={t} className="badge bg-primary-50 text-primary-700">{t}</span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">专家认证申请</h1>
      {error && <div className="bg-red-50 text-red-600 p-3 rounded-lg mb-4 text-sm">{error}</div>}
      {success && <div className="bg-green-50 text-green-600 p-3 rounded-lg mb-4 text-sm">{success}</div>}
      <form onSubmit={handleSubmit} className="card space-y-4">
        <div className="flex items-center gap-2 text-accent-700 mb-2">
          <Award className="w-5 h-5" />
          <span className="font-medium">申请成为认证专家</span>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">真实姓名 *</label>
          <input className="input-field" value={form.real_name} onChange={e => setForm({...form, real_name: e.target.value})} required />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">职称/头衔 *</label>
          <input className="input-field" value={form.title} onChange={e => setForm({...form, title: e.target.value})} placeholder="例: 计算机科学教授" required />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">个人简介 *</label>
          <textarea className="input-field h-24" value={form.bio} onChange={e => setForm({...form, bio: e.target.value})} placeholder="描述您的研究方向、学术成果和专业背景..." required />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">专业领域标签 *（至少选1个）</label>
          <div className="flex flex-wrap gap-2 mb-2">
            {PRESET_DOMAIN_TAGS.map(tag => (
              <button key={tag} type="button" onClick={() => toggleTag(tag)}
                className={`px-3 py-1 rounded-full text-sm border ${form.expertise_tags.includes(tag) ? 'bg-primary-600 text-white border-primary-600' : 'bg-white text-gray-600 border-gray-300 hover:border-primary-400'}`}>
                {tag}
              </button>
            ))}
          </div>
          <div className="flex gap-2">
            <input className="input-field flex-1" value={customTag} onChange={e => setCustomTag(e.target.value)} placeholder="+ 自定义标签" />
            <button type="button" onClick={addCustomTag} className="btn-secondary text-sm">添加</button>
          </div>
          {form.expertise_tags.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-2">
              <span className="text-xs text-gray-500">已选:</span>
              {form.expertise_tags.map(t => (
                <span key={t} className="badge bg-primary-50 text-primary-700 cursor-pointer" onClick={() => toggleTag(t)}>{t} x</span>
              ))}
            </div>
          )}
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">头像 URL (可选)</label>
          <input className="input-field" value={form.avatar_url} onChange={e => setForm({...form, avatar_url: e.target.value})} placeholder="https://..." />
        </div>
        <button type="submit" disabled={submitting} className="btn-primary w-full">
          {submitting ? '提交中...' : '提交申请'}
        </button>
      </form>
    </div>
  );
}
