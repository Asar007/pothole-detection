import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, CheckCircle, Cpu, FileText, Mail } from 'lucide-react';
import VideoUpload from '../components/VideoUpload';
import StatusTracker from '../components/StatusTracker';
import { useUpload } from '../hooks/useUpload';
import { useAuth } from '../hooks/useAuth';

/**
 * Home page with upload functionality
 */
export default function Home() {
  const navigate = useNavigate();
  const { isAuthenticated, isDemoMode } = useAuth();
  const {
    uploadVideo,
    isUploading,
    uploadProgress,
    currentUpload,
    startPolling,
    stopPolling,
    error,
    clearError,
  } = useUpload();

  const [uploadState, setUploadState] = useState('idle'); // idle, uploading, processing, complete, error

  // Start polling when upload completes
  useEffect(() => {
    if (currentUpload?.upload_id && uploadState === 'uploading') {
      setUploadState('processing');

      const cleanup = startPolling(currentUpload.upload_id, (data) => {
        if (data.status === 'COMPLETED' || data.status === 'FAILED' || data.status === 'PENDING_GPS') {
          setUploadState('complete');
        }
      });

      return cleanup;
    }
  }, [currentUpload?.upload_id, uploadState, startPolling]);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => stopPolling();
  }, [stopPolling]);

  const handleUpload = async (file) => {
    clearError();
    setUploadState('uploading');

    try {
      await uploadVideo(file);
      // State will transition to 'processing' when currentUpload is set
    } catch (err) {
      setUploadState('error');
    }
  };

  const handleViewResults = () => {
    if (currentUpload?.upload_id) {
      navigate(`/uploads/${currentUpload.upload_id}`);
    }
  };

  const handleUploadAnother = () => {
    setUploadState('idle');
    clearError();
  };

  const features = [
    {
      icon: Cpu,
      title: 'AI-Powered Detection',
      description: 'YOLOv8 model detects potholes with high accuracy',
    },
    {
      icon: FileText,
      title: 'Auto-Generated Complaints',
      description: 'Bilingual PDF complaints for Indian authorities',
    },
    {
      icon: Mail,
      title: 'Direct Submission',
      description: 'Complaints sent to PWD/Municipal authorities',
    },
  ];

  return (
    <div className="space-y-12">
      {/* Hero section */}
      <div className="text-center max-w-3xl mx-auto">
        <h1 className="text-4xl font-bold text-gray-900 sm:text-5xl">
          Report Potholes with{' '}
          <span className="text-primary-600">AI</span>
        </h1>
        <p className="mt-4 text-lg text-gray-600">
          Upload your dashcam footage and let our AI detect potholes, assess severity,
          and automatically generate complaints for Indian road authorities.
        </p>

        {/* Demo mode notice */}
        {isDemoMode && (
          <div className="mt-4 inline-flex items-center px-4 py-2 bg-yellow-50 border border-yellow-200 rounded-lg text-sm text-yellow-800">
            Running in demo mode - no authentication required
          </div>
        )}
      </div>

      {/* Upload section */}
      <div className="max-w-2xl mx-auto">
        {uploadState === 'idle' && (
          <VideoUpload
            onUpload={handleUpload}
            isUploading={isUploading}
            progress={uploadProgress}
          />
        )}

        {uploadState === 'uploading' && (
          <div className="card p-8">
            <VideoUpload
              isUploading={true}
              progress={uploadProgress}
            />
          </div>
        )}

        {(uploadState === 'processing' || uploadState === 'complete') && currentUpload && (
          <div className="card p-8 space-y-8">
            <div className="text-center">
              <h2 className="text-xl font-semibold text-gray-900">
                {uploadState === 'processing' ? 'Processing Video' : 'Processing Complete'}
              </h2>
              <p className="text-sm text-gray-500 mt-1">
                {currentUpload.filename}
              </p>
            </div>

            <StatusTracker
              status={currentUpload.status}
              error={currentUpload.error_message}
            />

            {uploadState === 'complete' && (
              <div className="flex flex-col sm:flex-row gap-3 justify-center">
                <button onClick={handleViewResults} className="btn-primary">
                  View Results
                  <ArrowRight className="w-4 h-4 ml-2" />
                </button>
                <button onClick={handleUploadAnother} className="btn-secondary">
                  Upload Another
                </button>
              </div>
            )}
          </div>
        )}

        {uploadState === 'error' && (
          <div className="card p-8 text-center">
            <div className="w-16 h-16 mx-auto bg-red-100 rounded-full flex items-center justify-center mb-4">
              <span className="text-red-600 text-2xl">!</span>
            </div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">Upload Failed</h2>
            <p className="text-sm text-gray-600 mb-6">
              {error || 'An error occurred during upload. Please try again.'}
            </p>
            <button onClick={handleUploadAnother} className="btn-primary">
              Try Again
            </button>
          </div>
        )}
      </div>

      {/* Features section */}
      <div className="max-w-4xl mx-auto">
        <h2 className="text-2xl font-bold text-gray-900 text-center mb-8">
          How It Works
        </h2>
        <div className="grid md:grid-cols-3 gap-6">
          {features.map((feature, index) => (
            <div key={index} className="card p-6 text-center">
              <div className="w-12 h-12 mx-auto bg-primary-100 rounded-xl flex items-center justify-center mb-4">
                <feature.icon className="w-6 h-6 text-primary-600" />
              </div>
              <h3 className="font-semibold text-gray-900 mb-2">{feature.title}</h3>
              <p className="text-sm text-gray-600">{feature.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Process steps */}
      <div className="max-w-3xl mx-auto bg-gray-50 rounded-2xl p-8">
        <h2 className="text-xl font-bold text-gray-900 text-center mb-6">
          The Process
        </h2>
        <div className="space-y-4">
          {[
            { step: 1, title: 'Upload Video', description: '10-second dashcam clip (MP4, max 50MB)' },
            { step: 2, title: 'AI Analysis', description: 'YOLOv8 detects & classifies pothole severity' },
            { step: 3, title: 'Generate Complaint', description: 'Bilingual PDF with GPS location' },
            { step: 4, title: 'Auto-Dispatch', description: 'Email sent to PWD/Municipal authority' },
          ].map((item, index) => (
            <div key={index} className="flex items-center space-x-4">
              <div className="w-10 h-10 bg-primary-600 rounded-full flex items-center justify-center text-white font-bold flex-shrink-0">
                {item.step}
              </div>
              <div>
                <h3 className="font-medium text-gray-900">{item.title}</h3>
                <p className="text-sm text-gray-500">{item.description}</p>
              </div>
              {index < 3 && (
                <ArrowRight className="w-5 h-5 text-gray-300 hidden sm:block ml-auto" />
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
