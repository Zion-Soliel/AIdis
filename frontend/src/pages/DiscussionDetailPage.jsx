import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../lib/api';
import { StudioSocket } from '../lib/websocket';
import { useAuth } from '../contexts/AuthContext';
import { ArrowLeft, Users, MessageSquare, BarChart3, Clock, Mic, MicOff } from 'lucide-react';

const statusLabels = { draft: '草稿', scheduled: '已安排', live: '进行中', ended: '已结束', archived: '已归档' };
const statusColors = { draft: 'bg-gray-100 text-gray-700', scheduled: 'bg-blue-100 text-blue-700', live: 'bg-red-100 text-red-700', ended: 'bg-green-100 text-green-700', archived: 'bg-gray-100 text-gray-500' };

export default function DiscussionDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [discussion, setDiscussion] = useState(null);
  const [seats, setSeats] = useState([]);
  const [messages, setMessages] = useState([]);
  const [analysis, setAnalysis] = useState([]);
  const [summary, setSummary] = useState(null);
  const [tab, setTab] = useState('seats');
  const [wsEvents, setWsEvents] = useState([]);
  const [timer, setTimer] = useState(null);
  const wsRef = useRef(null);
  const msgEndRef = useRef(null);

  useEffect(() => {
    loadData();
    return () => { if (wsRef.current) wsRef.current.disconnect(); };
  }, [id]);

  useEffect(() => {
    if (msgEndRef.current) msgEndRef.current.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadData = async () => {
    const d = await api.getDiscussion(id);
    setDiscussion(d);
    if (d.seats) setSeats(d.seats);
    const msgs = await api.getMessages(id, { limit: '100' });
    setMessages(msgs.items || []);
    const an = await api.getAnalysis(id);
    setAnalysis(an.items || []);
    if (d.status === 'ended') {
      const s = await api.getSummary(id);
      if (s && !s.error) setSummary(s);
    }
  };

  const connectWs = () => {
    if (wsRef.current) return;
    const ws = new StudioSocket(id, (event) => {
      setWsEvents(prev => [...prev, event]);
      if (event.type === 'TIMER_TICK') setTimer(event.data?.remaining);
      if (event.type === 'SPEAKER_CHANGE') loadData();
      if (event.type === 'DISCUSSION_ENDED') loadData();
    });
    ws.connect(localStorage.getItem('access_token'));
    wsRef.current = ws;
  };

  if (!discussion) return <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div></div>;

  return (
    <div>
      <Link to="/discussions" className="text-sm text-gray-500 hover:text-gray-700 flex items-center gap-1 mb-4">
        <ArrowLeft className="w-4 h-4" />返回列表
      </Link>

      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-2">
          <h1 className="text-2xl font-bold">{discussion.title}</h1>
          <span className={`badge ${statusColors[discussion.status]}`}>{statusLabels[discussion.status]}</span>
        </div>
        <p className="text-gray-600 mb-4">{discussion.description}</p>
        <div className="flex gap-4 text-sm text-gray-500">
          <span>话题: {discussion.topic}</span>
          <span>最多 {discussion.max_seats} 席</span>
          {discussion.started_at && <span>开始: {new Date(discussion.started_at).toLocaleString('zh-CN')}</span>}
        </div>
        {discussion.status === 'scheduled' && user && (
          <button onClick={connectWs} className="btn-primary mt-4">连接实时频道</button>
        )}
        {timer !== null && (
          <div className="mt-3 flex items-center gap-2 text-lg font-mono">
            <Clock className="w-5 h-5" />
            <span className={timer <= 30 ? 'text-red-600 font-bold' : 'text-gray-700'}>
              {Math.floor(timer / 60)}:{String(timer % 60).padStart(2, '0')}
            </span>
          </div>
        )}
      </div>

      <div className="flex gap-2 mb-4">
        {[['seats', '座位', Users], ['messages', '发言', MessageSquare], ['analysis', '分析', BarChart3]].map(([key, label, Icon]) => (
          <button key={key} onClick={() => setTab(key)} className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-1 ${tab === key ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-100'}`}>
            <Icon className="w-4 h-4" />{label}
          </button>
        ))}
      </div>

      {tab === 'seats' && (
        <div className="grid gap-3">
          {seats.length === 0 ? (
            <div className="card text-center text-gray-500 py-8">暂无座位安排</div>
          ) : seats.map(seat => (
            <div key={seat.id} className="card flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-full flex items-center justify-center ${seat.type === 'expert' ? 'bg-primary-100 text-primary-700' : 'bg-accent-100 text-accent-700'}`}>
                  {seat.type === 'expert' ? <Mic className="w-5 h-5" /> : <MicOff className="w-5 h-5" />}
                </div>
                <div>
                  <p className="font-medium">{seat.display_name}</p>
                  <p className="text-xs text-gray-500">座位 #{seat.seat_order} · {seat.type === 'expert' ? '专家席' : 'AI 席'}</p>
                </div>
              </div>
              {seat.speech_state && (
                <span className={`badge ${seat.speech_state === 'speaking' ? 'bg-red-100 text-red-700' : seat.speech_state === 'waiting' ? 'bg-yellow-100 text-yellow-700' : 'bg-gray-100 text-gray-500'}`}>
                  {seat.speech_state === 'speaking' ? '发言中' : seat.speech_state === 'waiting' ? '等待中' : '空闲'}
                </span>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'messages' && (
        <div className="card">
          {messages.length === 0 ? (
            <div className="text-center text-gray-500 py-8">暂无发言记录</div>
          ) : (
            <div className="space-y-4 max-h-[600px] overflow-y-auto">
              {messages.map(msg => {
                const seat = seats.find(s => s.id === msg.seat_id);
                return (
                  <div key={msg.id} className="flex gap-3">
                    <div className="w-8 h-8 rounded-full bg-primary-100 text-primary-700 flex items-center justify-center text-xs font-bold flex-shrink-0">
                      {msg.turn_order}
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-700 mb-1">{seat?.display_name || `座位${msg.seat_id}`}</p>
                      <p className="text-gray-800 leading-relaxed">{msg.content}</p>
                    </div>
                  </div>
                );
              })}
              <div ref={msgEndRef} />
            </div>
          )}
        </div>
      )}

      {tab === 'analysis' && (
        <div className="space-y-4">
          {summary && (
            <div className="card border-l-4 border-green-500">
              <h3 className="font-semibold mb-3">讨论摘要</h3>
              <div className="grid md:grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="font-medium text-green-700 mb-1">共识点</p>
                  <ul className="list-disc list-inside text-gray-600 space-y-1">
                    {(summary.key_agreements || []).map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                </div>
                <div>
                  <p className="font-medium text-red-700 mb-1">分歧点</p>
                  <ul className="list-disc list-inside text-gray-600 space-y-1">
                    {(summary.key_disagreements || []).map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                </div>
              </div>
              {summary.highlights?.length > 0 && (
                <div className="mt-3">
                  <p className="font-medium text-accent-700 mb-1">精彩时刻</p>
                  <ul className="list-disc list-inside text-gray-600 text-sm space-y-1">
                    {summary.highlights.map((h, i) => <li key={i}>{h}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
          {analysis.length === 0 ? (
            <div className="card text-center text-gray-500 py-8">暂无分析事件</div>
          ) : analysis.map(ae => {
            const typeColors = { consensus: 'bg-green-100 text-green-700', divergence: 'bg-red-100 text-red-700', emotion_shift: 'bg-yellow-100 text-yellow-700', key_quote: 'bg-blue-100 text-blue-700' };
            const typeLabels = { consensus: '共识', divergence: '分歧', emotion_shift: '情绪转折', key_quote: '关键引述' };
            return (
              <div key={ae.id} className="card flex items-start gap-3">
                <span className={`badge ${typeColors[ae.type] || 'bg-gray-100'}`}>{typeLabels[ae.type] || ae.type}</span>
                <div className="flex-1">
                  <p className="text-sm text-gray-800">{ae.summary}</p>
                  <p className="text-xs text-gray-500 mt-1">严重程度: {(ae.severity * 100).toFixed(0)}%</p>
                </div>
              </div>
            );
          })}

          {wsEvents.length > 0 && (
            <div className="card">
              <h3 className="font-semibold mb-2">实时事件流</h3>
              <div className="space-y-1 max-h-40 overflow-y-auto text-xs font-mono text-gray-600">
                {wsEvents.slice(-20).map((e, i) => (
                  <div key={i}>[{e.type}] {JSON.stringify(e.data || {}).slice(0, 80)}</div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
