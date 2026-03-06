import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { ArrowLeft, RefreshCw, MapPin, AlertCircle } from 'lucide-react';
import StatusTracker from '../components/StatusTracker';
import ResultsView from '../components/ResultsView';
import ComplaintCard from '../components/ComplaintCard';
import { useUpload } from '../hooks/useUpload';

/**
 * Upload detail page showing processing status and results
 */
export default function UploadDetail() {
  const { uploadId } = useParams();
  const navigate = useNavigate();
  const {
    currentUpload,
    fetchUploadStatus,
    startPolling,
    stopPolling,
    submitGps,
    getPdfUrl,
    error,
  } = useUpload();

  const [isLoading, setIsLoading] = useState(true);
  const [gpsInput, setGpsInput] = useState({ latitude: '', longitude: '' });
  const [gpsError, setGpsError] = useState(null);
  const [isSubmittingGps, setIsSubmittingGps] = useState(false);

  // Initial fetch
  useEffect(() => {
    const loadUpload = async () => {
      setIsLoading(true);
      try {
        await fetchUploadStatus(uploadId);
      } catch (err) {
        console.error('Failed to load upload:', err);
      } finally {
        setIsLoading(false);
      }
    };

    loadUpload();
  }, [uploadId, fetchUploadStatus]);

  // Set up polling for processing uploads
  useEffect(() => {
    if (currentUpload && !['COMPLETED', 'FAILED', 'PENDING_GPS'].includes(currentUpload.status)) {
      const cleanup = startPolling(uploadId, () => {
        // Polling will stop automatically when terminal state is reached
      });
      return cleanup;
    }
  }, [currentUpload?.status, uploadId, startPolling]);

  // Cleanup on unmount
  useEffect(() => {
    return () => stopPolling();
  }, [stopPolling]);

  const handleRefresh = async () => {
    setIsLoading(true);
    try {
      await fetchUploadStatus(uploadId);
    } finally {
      setIsLoading(false);
    }
  };

  const handleGpsSubmit = async (e) => {
    e.preventDefault();
    setGpsError(null);

    const lat = parseFloat(gpsInput.latitude);
    const lng = parseFloat(gpsInput.longitude);

    // Validate
    if (isNaN(lat) || isNaN(lng)) {
      setGpsError('Please enter valid coordinates');
      return;
    }

    if (lat < -90 || lat > 90 || lng < -180 || lng > 180) {
      setGpsError('Coordinates out of valid range');
      return;
    }

    setIsSubmittingGps(true);
    try {
      await submitGps(uploadId, lat, lng);
      // Refresh to get updated status
      await fetchUploadStatus(uploadId);
    } catch (err) {
      setGpsError(err.message || 'Failed to submit GPS coordinates');
    } finally {
      setIsSubmittingGps(false);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading && !currentUpload) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!currentUpload) {
    return (
      <div className="card p-8 text-center">
        <AlertCircle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-gray-900 mb-2">Upload Not Found</h2>
        <p className="text-sm text-gray-500 mb-6">
          The upload you're looking for doesn't exist or has been removed.
        </p>
        <Link to="/dashboard" className="btn-primary inline-flex">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  const isProcessing = !['COMPLETED', 'FAILED', 'PENDING_GPS'].includes(currentUpload.status);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => navigate('/dashboard')}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5 text-gray-600" />
          </button>
          <div>
            <h1 className="text-xl font-bold text-gray-900 truncate max-w-md">
              {currentUpload.filename}
            </h1>
            <p className="text-sm text-gray-500">
              Uploaded {formatDate(currentUpload.created_at)}
            </p>
          </div>
        </div>
        <button
          onClick={handleRefresh}
          disabled={isLoading}
          className="btn-secondary"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Status tracker */}
      <div className="card p-6">
        <h2 className="font-semibold text-gray-900 mb-4">Processing Status</h2>
        <StatusTracker
          status={currentUpload.status}
          error={currentUpload.error_message}
        />
      </div>

      {/* GPS input form (if needed) */}
      {currentUpload.status === 'PENDING_GPS' && (
        <div className="card p-6">
          <div className="flex items-center space-x-3 mb-4">
            <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
              <MapPin className="w-5 h-5 text-yellow-600" />
            </div>
            <div>
              <h2 className="font-semibold text-gray-900">Enter Location</h2>
              <p className="text-sm text-gray-500">
                No GPS found in video. Please provide the pothole location.
              </p>
            </div>
          </div>

          <form onSubmit={handleGpsSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Latitude</label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g., 28.6139"
                  value={gpsInput.latitude}
                  onChange={(e) => setGpsInput({ ...gpsInput, latitude: e.target.value })}
                  className="input"
                  required
                />
              </div>
              <div>
                <label className="label">Longitude</label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g., 77.2090"
                  value={gpsInput.longitude}
                  onChange={(e) => setGpsInput({ ...gpsInput, longitude: e.target.value })}
                  className="input"
                  required
                />
              </div>
            </div>

            {gpsError && (
              <p className="text-sm text-red-600">{gpsError}</p>
            )}

            <div className="flex items-center justify-between">
              <p className="text-xs text-gray-500">
                Tip: Right-click on Google Maps to copy coordinates
              </p>
              <button
                type="submit"
                disabled={isSubmittingGps}
                className="btn-primary"
              >
                {isSubmittingGps ? 'Submitting...' : 'Submit & Continue'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Results (if processing complete with detections) */}
      {currentUpload.status === 'COMPLETED' && (
        <ResultsView
          detections={currentUpload.detections}
          annotatedFrames={currentUpload.annotated_frames}
          gpsLocation={currentUpload.gps_location}
          maxSeverity={currentUpload.max_severity}
        />
      )}

      {/* Complaint card (if available) */}
      {currentUpload.complaint && (
        <ComplaintCard
          complaint={currentUpload.complaint}
          onDownloadPdf={getPdfUrl}
        />
      )}

      {/* Error state */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600">
          {error}
        </div>
      )}
    </div>
  );
}
