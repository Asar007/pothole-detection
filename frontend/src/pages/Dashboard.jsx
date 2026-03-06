import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw, Plus, Filter } from 'lucide-react';
import UploadList from '../components/UploadList';
import { useUpload } from '../hooks/useUpload';

/**
 * Dashboard page showing user's upload history
 */
export default function Dashboard() {
  const { uploads, fetchUploads, error } = useUpload();
  const [isLoading, setIsLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');

  const loadUploads = async () => {
    setIsLoading(true);
    try {
      await fetchUploads({
        limit: 50,
        status: statusFilter === 'all' ? null : statusFilter,
      });
    } catch (err) {
      console.error('Failed to load uploads:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadUploads();
  }, [statusFilter]);

  // Auto-refresh every 30 seconds if there are processing uploads
  useEffect(() => {
    const hasProcessing = uploads.some((u) =>
      ['PENDING', 'EXTRACTING_FRAMES', 'DETECTING_POTHOLES', 'GENERATING_COMPLAINT', 'DISPATCHING'].includes(u.status)
    );

    if (hasProcessing) {
      const interval = setInterval(loadUploads, 30000);
      return () => clearInterval(interval);
    }
  }, [uploads]);

  const statusOptions = [
    { value: 'all', label: 'All Uploads' },
    { value: 'COMPLETED', label: 'Completed' },
    { value: 'PENDING_GPS', label: 'GPS Required' },
    { value: 'FAILED', label: 'Failed' },
  ];

  const stats = {
    total: uploads.length,
    completed: uploads.filter((u) => u.status === 'COMPLETED').length,
    processing: uploads.filter((u) =>
      ['PENDING', 'EXTRACTING_FRAMES', 'DETECTING_POTHOLES', 'GENERATING_COMPLAINT', 'DISPATCHING'].includes(u.status)
    ).length,
    potholes: uploads.reduce((sum, u) => sum + (u.detection_count || 0), 0),
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">My Uploads</h1>
          <p className="text-sm text-gray-500 mt-1">
            View and manage your pothole detection history
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={loadUploads}
            disabled={isLoading}
            className="btn-secondary"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <Link to="/" className="btn-primary">
            <Plus className="w-4 h-4 mr-2" />
            New Upload
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card p-4">
          <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
          <p className="text-xs text-gray-500 mt-1">Total Uploads</p>
        </div>
        <div className="card p-4">
          <p className="text-2xl font-bold text-green-600">{stats.completed}</p>
          <p className="text-xs text-gray-500 mt-1">Completed</p>
        </div>
        <div className="card p-4">
          <p className="text-2xl font-bold text-blue-600">{stats.processing}</p>
          <p className="text-xs text-gray-500 mt-1">Processing</p>
        </div>
        <div className="card p-4">
          <p className="text-2xl font-bold text-primary-600">{stats.potholes}</p>
          <p className="text-xs text-gray-500 mt-1">Potholes Found</p>
        </div>
      </div>

      {/* Filter */}
      <div className="flex items-center space-x-2">
        <Filter className="w-4 h-4 text-gray-400" />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="input max-w-xs"
        >
          {statusOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      {/* Error message */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600">
          Failed to load uploads: {error}
        </div>
      )}

      {/* Upload list */}
      <UploadList uploads={uploads} isLoading={isLoading} />
    </div>
  );
}
