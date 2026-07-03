import { Outlet, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { MessageCircle, User, Shield, LogOut, Plus } from 'lucide-react';

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 text-xl font-bold text-primary-700">
            <MessageCircle className="w-6 h-6" />
            AI 圆桌会谈
          </Link>
          <div className="flex items-center gap-4">
            <Link to="/discussions" className="text-gray-600 hover:text-gray-900 text-sm">讨论列表</Link>
            <Link to="/expert/apply" className="text-gray-600 hover:text-gray-900 text-sm">专家申请</Link>
            {user?.role === 'admin' && (
              <Link to="/admin" className="text-accent-600 hover:text-accent-700 text-sm flex items-center gap-1">
                <Shield className="w-4 h-4" />管理后台
              </Link>
            )}
            {user ? (
              <div className="flex items-center gap-3">
                <Link to="/discussions/new" className="btn-primary text-sm flex items-center gap-1">
                  <Plus className="w-4 h-4" />创建讨论
                </Link>
                <button onClick={handleLogout} className="text-gray-500 hover:text-red-600 flex items-center gap-1 text-sm">
                  <LogOut className="w-4 h-4" />退出
                </button>
              </div>
            ) : (
              <Link to="/login" className="btn-primary text-sm">登录</Link>
            )}
          </div>
        </div>
      </nav>
      <main className="max-w-6xl mx-auto px-4 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-gray-200 py-6 text-center text-sm text-gray-500">
        AI 圆桌会谈 Demo &mdash; DDD + FastAPI + React + SQLite
      </footer>
    </div>
  );
}
