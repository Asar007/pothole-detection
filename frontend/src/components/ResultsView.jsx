import { useState } from 'react';
import { MapPin, AlertTriangle, ChevronLeft, ChevronRight, ZoomIn, X } from 'lucide-react';

/**
 * Detection results display with annotated frames
 */
export default function ResultsView({ detections = [], annotatedFrames = [], gpsLocation, maxSeverity }) {
  const [currentFrameIndex, setCurrentFrameIndex] = useState(0);
  const [isLightboxOpen, setIsLightboxOpen] = useState(false);

  const getSeverityInfo = (severity) => {
    const info = {
      STAGE_1_MINOR: {
        label: 'Minor',
        description: 'Small pothole, low risk',
        color: 'text-green-600',
        bgColor: 'bg-green-100',
        borderColor: 'border-green-500',
      },
      STAGE_2_MODERATE: {
        label: 'Moderate',
        description: 'Medium pothole, moderate risk',
        color: 'text-yellow-600',
        bgColor: 'bg-yellow-100',
        borderColor: 'border-yellow-500',
      },
      STAGE_3_SEVERE: {
        label: 'Severe',
        description: 'Large pothole, high risk',
        color: 'text-red-600',
        bgColor: 'bg-red-100',
        borderColor: 'border-red-500',
      },
    };
    return info[severity] || info.STAGE_1_MINOR;
  };

  const severityInfo = maxSeverity ? getSeverityInfo(maxSeverity) : null;

  const nextFrame = () => {
    setCurrentFrameIndex((prev) =>
      prev < annotatedFrames.length - 1 ? prev + 1 : 0
    );
  };

  const prevFrame = () => {
    setCurrentFrameIndex((prev) =>
      prev > 0 ? prev - 1 : annotatedFrames.length - 1
    );
  };

  if (!detections.length && !annotatedFrames.length) {
    return (
      <div className="card p-8 text-center">
        <AlertTriangle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">No potholes detected</h3>
        <p className="text-sm text-gray-500">
          The video was analyzed but no potholes were found. Try uploading a video with clearer visibility of road conditions.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Summary stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card p-4 text-center">
          <p className="text-2xl font-bold text-primary-600">{detections.length}</p>
          <p className="text-xs text-gray-500 mt-1">Potholes Detected</p>
        </div>

        <div className="card p-4 text-center">
          <p className="text-2xl font-bold text-gray-900">{annotatedFrames.length}</p>
          <p className="text-xs text-gray-500 mt-1">Frames Analyzed</p>
        </div>

        {severityInfo && (
          <div className={`card p-4 text-center ${severityInfo.bgColor}`}>
            <p className={`text-2xl font-bold ${severityInfo.color}`}>
              {severityInfo.label}
            </p>
            <p className="text-xs text-gray-600 mt-1">Max Severity</p>
          </div>
        )}

        {gpsLocation && (
          <div className="card p-4 text-center">
            <div className="flex items-center justify-center text-primary-600 mb-1">
              <MapPin className="w-5 h-5" />
            </div>
            <p className="text-xs text-gray-500 truncate">
              {gpsLocation.latitude?.toFixed(4)}, {gpsLocation.longitude?.toFixed(4)}
            </p>
          </div>
        )}
      </div>

      {/* Annotated frames gallery */}
      {annotatedFrames.length > 0 && (
        <div className="card overflow-hidden">
          <div className="p-4 border-b border-gray-200">
            <h3 className="font-medium text-gray-900">Detection Results</h3>
            <p className="text-sm text-gray-500 mt-1">
              Frames with detected potholes highlighted
            </p>
          </div>

          {/* Main image viewer */}
          <div className="relative bg-gray-900">
            <div className="aspect-video relative">
              <img
                src={annotatedFrames[currentFrameIndex]?.url}
                alt={`Detection frame ${currentFrameIndex + 1}`}
                className="w-full h-full object-contain cursor-zoom-in"
                onClick={() => setIsLightboxOpen(true)}
              />

              {/* Zoom hint */}
              <button
                onClick={() => setIsLightboxOpen(true)}
                className="absolute top-4 right-4 p-2 bg-black/50 rounded-lg text-white hover:bg-black/70 transition-colors"
              >
                <ZoomIn className="w-5 h-5" />
              </button>

              {/* Navigation arrows */}
              {annotatedFrames.length > 1 && (
                <>
                  <button
                    onClick={prevFrame}
                    className="absolute left-4 top-1/2 -translate-y-1/2 p-2 bg-black/50 rounded-full text-white hover:bg-black/70 transition-colors"
                  >
                    <ChevronLeft className="w-6 h-6" />
                  </button>
                  <button
                    onClick={nextFrame}
                    className="absolute right-4 top-1/2 -translate-y-1/2 p-2 bg-black/50 rounded-full text-white hover:bg-black/70 transition-colors"
                  >
                    <ChevronRight className="w-6 h-6" />
                  </button>
                </>
              )}

              {/* Frame counter */}
              <div className="absolute bottom-4 left-1/2 -translate-x-1/2 px-3 py-1 bg-black/50 rounded-full text-white text-sm">
                {currentFrameIndex + 1} / {annotatedFrames.length}
              </div>
            </div>
          </div>

          {/* Thumbnail strip */}
          {annotatedFrames.length > 1 && (
            <div className="p-4 bg-gray-50 border-t border-gray-200">
              <div className="flex space-x-2 overflow-x-auto pb-2">
                {annotatedFrames.map((frame, index) => (
                  <button
                    key={index}
                    onClick={() => setCurrentFrameIndex(index)}
                    className={`flex-shrink-0 w-20 h-14 rounded-lg overflow-hidden border-2 transition-colors ${
                      index === currentFrameIndex
                        ? 'border-primary-500'
                        : 'border-transparent hover:border-gray-300'
                    }`}
                  >
                    <img
                      src={frame.url}
                      alt={`Thumbnail ${index + 1}`}
                      className="w-full h-full object-cover"
                    />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Detection details */}
      {detections.length > 0 && (
        <div className="card">
          <div className="p-4 border-b border-gray-200">
            <h3 className="font-medium text-gray-900">Detection Details</h3>
          </div>
          <div className="divide-y divide-gray-200">
            {detections.slice(0, 10).map((detection, index) => {
              const detectSeverity = getSeverityInfo(detection.severity_level);
              return (
                <div key={detection.detection_id || index} className="p-4 flex items-center space-x-4">
                  <div className="w-8 h-8 bg-gray-100 rounded-full flex items-center justify-center text-sm font-medium text-gray-600">
                    {index + 1}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2">
                      <span className={`badge ${detectSeverity.bgColor} ${detectSeverity.color}`}>
                        {detectSeverity.label}
                      </span>
                      <span className="text-sm text-gray-500">
                        Frame {detection.frame_number + 1}
                      </span>
                    </div>
                    <p className="text-xs text-gray-400 mt-1">
                      Confidence: {(detection.confidence * 100).toFixed(1)}% |
                      Score: {(detection.severity_score * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
          {detections.length > 10 && (
            <div className="p-4 bg-gray-50 border-t border-gray-200 text-center text-sm text-gray-500">
              Showing 10 of {detections.length} detections
            </div>
          )}
        </div>
      )}

      {/* Lightbox */}
      {isLightboxOpen && annotatedFrames[currentFrameIndex] && (
        <div
          className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center p-4"
          onClick={() => setIsLightboxOpen(false)}
        >
          <button
            onClick={() => setIsLightboxOpen(false)}
            className="absolute top-4 right-4 p-2 text-white hover:bg-white/20 rounded-lg transition-colors"
          >
            <X className="w-6 h-6" />
          </button>

          <img
            src={annotatedFrames[currentFrameIndex].url}
            alt="Full size detection"
            className="max-w-full max-h-full object-contain"
            onClick={(e) => e.stopPropagation()}
          />

          {annotatedFrames.length > 1 && (
            <>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  prevFrame();
                }}
                className="absolute left-4 top-1/2 -translate-y-1/2 p-3 bg-white/10 rounded-full text-white hover:bg-white/20 transition-colors"
              >
                <ChevronLeft className="w-8 h-8" />
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  nextFrame();
                }}
                className="absolute right-4 top-1/2 -translate-y-1/2 p-3 bg-white/10 rounded-full text-white hover:bg-white/20 transition-colors"
              >
                <ChevronRight className="w-8 h-8" />
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
