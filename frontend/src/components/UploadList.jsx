import { Link } from 'react-router-dom';
import { FileVideo, ChevronRight, AlertTriangle, CheckCircle, Loader2, MapPin } from 'lucide-react';

/**
 * List of user's video uploads
 */
export default function UploadList({ uploads, isLoading }) {
  const getStatusBadge = (status) => {
    const badges = {
      PENDING_UPLOAD: { label: 'Uploading', class: 'badge-info', icon: Loader2 },
      PENDING: { label: 'Processing', class: 'badge-info', icon: Loader2 },
      EXTRACTING_FRAMES: { label: 'Extracting', class: 'badge-info', icon: Loader2 },
      DETECTING_POTHOLES: { label: 'Detecting', class: 'badge-info', icon: Loader2 },
      GENERATING_COMPLAINT: { label: 'Generating', class: 'badge-info', icon: Loader2 },
      DISPATCHING: { label: 'Dispatching', class: 'badge-info', icon: Loader2 },
      COMPLETED: { label: 'Completed', class: 'badge-success', icon: CheckCircle },
      FAILED: { label: 'Failed', class: 'badge-danger', icon: AlertTriangle },
      PENDING_GPS: { label: 'GPS Required', class: 'badge-warning', icon: MapPin },
    };

    return badges[status] || { label: status, class: 'badge-gray', icon: null };
  };

  const getSeverityBadge = (severity) => {
    if (!severity || severity === 'none') return null;

    const normalizedSeverity = severity.toUpperCase();
    const badges = {
      STAGE_1_MINOR: { label: 'Minor', class: 'severity-minor' },
      STAGE_2_MODERATE: { label: 'Moderate', class: 'severity-moderate' },
      STAGE_3_SEVERE: { label: 'Severe', class: 'severity-severe' },
    };

    return badges[normalizedSeverity] || null;
  };

  const formatDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[...Array(3)].map((_, i) => (
          <div key={i} className="card p-4 animate-pulse">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-gray-200 rounded-lg" />
              <div className="flex-1 space-y-2">
                <div className="h-4 bg-gray-200 rounded w-1/3" />
                <div className="h-3 bg-gray-200 rounded w-1/4" />
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (!uploads || uploads.length === 0) {
    return (
      <div className="card p-8 text-center">
        <FileVideo className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">No uploads yet</h3>
        <p className="text-sm text-gray-500 mb-4">
          Upload your first dashcam video to detect potholes and generate complaints.
        </p>
        <Link to="/" className="btn-primary inline-flex">
          Upload Video
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {uploads.map((upload) => {
        const statusBadge = getStatusBadge(upload.status);
        const severityBadge = upload.max_severity ? getSeverityBadge(upload.max_severity) : null;
        const StatusIcon = statusBadge.icon;

        return (
          <Link
            key={upload.upload_id}
            to={`/uploads/${upload.upload_id}`}
            className="card p-4 block hover:shadow-md transition-shadow"
          >
            <div className="flex items-center space-x-4">
              {/* Video icon */}
              <div className="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
                <FileVideo className="w-6 h-6 text-gray-500" />
              </div>

              {/* Upload info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center space-x-2 mb-1">
                  <h3 className="text-sm font-medium text-gray-900 truncate">
                    {upload.filename}
                  </h3>
                </div>

                <div className="flex items-center flex-wrap gap-2 text-xs text-gray-500">
                  {/* Status badge */}
                  <span className={statusBadge.class}>
                    {StatusIcon && (
                      <StatusIcon
                        className={`w-3 h-3 mr-1 ${
                          statusBadge.class === 'badge-info' ? 'animate-spin' : ''
                        }`}
                      />
                    )}
                    {statusBadge.label}
                  </span>

                  {/* Severity badge */}
                  {severityBadge && (
                    <span className={`badge ${severityBadge.class}`}>
                      {severityBadge.label}
                    </span>
                  )}

                  {/* Detection count */}
                  {upload.detection_count > 0 && (
                    <span className="text-gray-500">
                      {upload.detection_count} pothole{upload.detection_count !== 1 ? 's' : ''}
                    </span>
                  )}

                  {/* Date */}
                  <span className="hidden sm:inline text-gray-400">
                    {formatDate(upload.created_at)}
                  </span>
                </div>
              </div>

              {/* Arrow */}
              <ChevronRight className="w-5 h-5 text-gray-400 flex-shrink-0" />
            </div>
          </Link>
        );
      })}
    </div>
  );
}
