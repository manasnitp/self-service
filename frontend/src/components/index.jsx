// ============= Protected Route Component =============
import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

// ============= Admin Route Component =============
export function AdminRoute({ children }) {
  const { user, isAdmin } = useAuth();

  if (!isAdmin()) {
    return <Navigate to="/dashboard" replace />;
  }

  return children || <Outlet />;
}

// ============= Layout Component =============
import { Outlet, Link, useNavigate } from 'react-router-dom';
import {
  HomeIcon,
  CpuChipIcon,
  ArrowDownTrayIcon,
  UserCircleIcon,
  Cog6ToothIcon,
  ArrowRightOnRectangleIcon
} from '@heroicons/react/24/outline';

export function Layout() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navigation = [
    { name: 'Dashboard', href: '/dashboard', icon: HomeIcon },
    { name: 'Software', href: '/software', icon: CpuChipIcon },
    { name: 'My Downloads', href: '/my-downloads', icon: ArrowDownTrayIcon },
  ];

  if (isAdmin()) {
    navigation.push({ name: 'Admin', href: '/admin', icon: Cog6ToothIcon });
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Sidebar */}
      <div className="fixed inset-y-0 left-0 w-64 bg-white shadow-lg">
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-center h-16 px-4 bg-primary-600">
            <h1 className="text-xl font-bold text-white">CDAC Self-Service Portal</h1>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-4 py-6 space-y-1">
            {navigation.map((item) => (
              <Link
                key={item.name}
                to={item.href}
                className="flex items-center px-4 py-3 text-gray-700 rounded-lg hover:bg-primary-50 hover:text-primary-600 transition-colors"
              >
                <item.icon className="w-5 h-5 mr-3" />
                {item.name}
              </Link>
            ))}
          </nav>

          {/* User Profile */}
          <div className="p-4 border-t border-gray-200">
            <div className="flex items-center mb-3">
              <UserCircleIcon className="w-10 h-10 text-gray-400" />
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-900">{user?.full_name}</p>
                <p className="text-xs text-gray-500">{user?.email}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="flex items-center w-full px-4 py-2 text-sm text-red-600 rounded-lg hover:bg-red-50 transition-colors"
            >
              <ArrowRightOnRectangleIcon className="w-5 h-5 mr-2" />
              Logout
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="ml-64 p-8">
        <Outlet />
      </div>
    </div>
  );
}

// ============= Software Card Component =============
export function SoftwareCard({ software, onDownload }) {
  const getOSIcon = (os) => {
    const icons = {
      Windows: '🪟',
      Linux: '🐧',
      macOS: '🍎',
    };
    return icons[os] || '💻';
  };

  return (
    <div className="card hover:shadow-lg transition-shadow">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center">
          <span className="text-3xl mr-3">{getOSIcon(software.os)}</span>
          <div>
            <h3 className="text-lg font-semibold text-gray-900">{software.name}</h3>
            <p className="text-sm text-gray-500">Version {software.version}</p>
          </div>
        </div>
        {software.is_verified && (
          <span className="px-2 py-1 text-xs font-medium text-green-700 bg-green-100 rounded-full">
            Verified
          </span>
        )}
      </div>

      <p className="text-sm text-gray-600 mb-4 line-clamp-2">{software.description}</p>

      <div className="flex items-center justify-between text-sm text-gray-500 mb-4">
        <span className="flex items-center">
          <CpuChipIcon className="w-4 h-4 mr-1" />
          {software.category}
        </span>
        <span>{software.file_size_mb} MB</span>
      </div>

      <button
        onClick={() => onDownload(software.id)}
        className="btn-primary w-full"
      >
        <ArrowDownTrayIcon className="w-5 h-5 mr-2 inline" />
        Download
      </button>

      <div className="mt-3 text-xs text-gray-400 text-center">
        {software.download_count} downloads
      </div>
    </div>
  );
}

// ============= Stats Card Component =============
export function StatsCard({ title, value, icon: Icon, color = 'blue' }) {
  const colorClasses = {
    blue: 'bg-blue-100 text-blue-600',
    green: 'bg-green-100 text-green-600',
    purple: 'bg-purple-100 text-purple-600',
    orange: 'bg-orange-100 text-orange-600',
  };

  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="text-3xl font-bold text-gray-900 mt-2">{value}</p>
        </div>
        <div className={`p-3 rounded-full ${colorClasses[color]}`}>
          <Icon className="w-8 h-8" />
        </div>
      </div>
    </div>
  );
}

// ============= Loading Spinner Component =============
export function LoadingSpinner({ size = 'md' }) {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-8 w-8',
    lg: 'h-12 w-12',
  };

  return (
    <div className="flex items-center justify-center">
      <div className={`animate-spin rounded-full border-b-2 border-primary-600 ${sizeClasses[size]}`}></div>
    </div>
  );
}

// ============= Empty State Component =============
export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="text-center py-12">
      <Icon className="mx-auto h-12 w-12 text-gray-400" />
      <h3 className="mt-2 text-sm font-medium text-gray-900">{title}</h3>
      <p className="mt-1 text-sm text-gray-500">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

// Export all components
export default {
  ProtectedRoute,
  AdminRoute,
  Layout,
  SoftwareCard,
  StatsCard,
  LoadingSpinner,
  EmptyState,
};
