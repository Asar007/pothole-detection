import { CheckCircle, Loader2, AlertCircle, Clock, MapPin } from 'lucide-react';

/**
 * Status tracker component showing pipeline progress
 */
export default function StatusTracker({ status, error }) {
  const stages = [
    { id: 'PENDING_UPLOAD', label: 'Uploading', description: 'Uploading video to server' },
    { id: 'EXTRACTING_FRAMES', label: 'Extracting Frames', description: 'Extracting frames at 1 FPS' },
    { id: 'DETECTING_POTHOLES', label: 'Detecting Potholes', description: 'Running YOLOv8 inference' },
    { id: 'GENERATING_COMPLAINT', label: 'Generating Complaint', description: 'Creating PDF complaint' },
    { id: 'DISPATCHING', label: 'Dispatching', description: 'Sending to authorities' },
    { id: 'COMPLETED', label: 'Complete', description: 'Processing finished' },
  ];

  // Map status to stage index
  const statusToIndex = {
    PENDING_UPLOAD: 0,
    UPLOADING: 0,
    UPLOADED: 1,
    PENDING: 1,
    PROCESSING: 1,
    EXTRACTING_FRAMES: 1,
    DETECTING_POTHOLES: 2,
    GENERATING_COMPLAINT: 3,
    DISPATCHING: 4,
    COMPLETED: 5,
    FAILED: -1,
    PENDING_GPS: 3,  // Detection is complete, waiting for GPS to generate complaint
    GPS_SUBMITTED: 3,
  };

  const currentIndex = statusToIndex[status] ?? 0;
  const isFailed = status === 'FAILED';
  const isPendingGps = status === 'PENDING_GPS';
  const isGpsSubmitted = status === 'GPS_SUBMITTED';

  const getStageStatus = (stageIndex) => {
    if (isFailed) return stageIndex < currentIndex ? 'complete' : 'failed';
    // For PENDING_GPS: stages 0-2 are complete, stage 3 shows GPS required
    if (isPendingGps) {
      if (stageIndex < 3) return 'complete';
      if (stageIndex === 3) return 'pending-gps';
      return 'pending';
    }
    // For GPS_SUBMITTED: stages 0-2 complete, stage 3 is in progress
    if (isGpsSubmitted) {
      if (stageIndex < 3) return 'complete';
      if (stageIndex === 3) return 'current';
      return 'pending';
    }
    if (stageIndex < currentIndex) return 'complete';
    if (stageIndex === currentIndex) return 'current';
    return 'pending';
  };

  const getStageIcon = (stageStatus) => {
    switch (stageStatus) {
      case 'complete':
        return <CheckCircle className="w-6 h-6 text-green-600" />;
      case 'current':
        return <Loader2 className="w-6 h-6 text-primary-600 animate-spin" />;
      case 'failed':
        return <AlertCircle className="w-6 h-6 text-red-600" />;
      case 'pending-gps':
        return <MapPin className="w-6 h-6 text-yellow-600" />;
      default:
        return <Clock className="w-6 h-6 text-gray-300" />;
    }
  };

  return (
    <div className="w-full">
      {/* Error message */}
      {isFailed && error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <h4 className="text-sm font-medium text-red-800">Processing Failed</h4>
              <p className="text-sm text-red-600 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* GPS required message */}
      {isPendingGps && (
        <div className="mb-6 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
          <div className="flex items-start space-x-3">
            <MapPin className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
            <div>
              <h4 className="text-sm font-medium text-yellow-800">GPS Location Required</h4>
              <p className="text-sm text-yellow-600 mt-1">
                No GPS data found in the video. Please provide the pothole location manually to generate a complaint.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Progress steps - horizontal on desktop, vertical on mobile */}
      <div className="hidden sm:block">
        <div className="relative">
          {/* Progress line */}
          <div className="absolute top-5 left-0 right-0 h-0.5 bg-gray-200">
            <div
              className="h-full bg-primary-600 transition-all duration-500"
              style={{
                width: isFailed
                  ? '0%'
                  : `${Math.min((currentIndex / (stages.length - 1)) * 100, 100)}%`,
              }}
            />
          </div>

          {/* Steps */}
          <div className="relative flex justify-between">
            {stages.map((stage, index) => {
              const stageStatus = getStageStatus(index);
              return (
                <div key={stage.id} className="flex flex-col items-center">
                  <div
                    className={`
                      w-10 h-10 rounded-full flex items-center justify-center bg-white border-2 transition-colors
                      ${stageStatus === 'complete' ? 'border-green-600' : ''}
                      ${stageStatus === 'current' ? 'border-primary-600' : ''}
                      ${stageStatus === 'failed' ? 'border-red-600' : ''}
                      ${stageStatus === 'pending-gps' ? 'border-yellow-600' : ''}
                      ${stageStatus === 'pending' ? 'border-gray-200' : ''}
                    `}
                  >
                    {getStageIcon(stageStatus)}
                  </div>
                  <div className="mt-2 text-center">
                    <p
                      className={`text-xs font-medium ${
                        stageStatus === 'current'
                          ? 'text-primary-600'
                          : stageStatus === 'complete'
                          ? 'text-green-600'
                          : stageStatus === 'failed'
                          ? 'text-red-600'
                          : 'text-gray-500'
                      }`}
                    >
                      {stage.label}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Current stage description */}
        {!isFailed && !isPendingGps && currentIndex < stages.length && (
          <div className="mt-6 text-center">
            <p className="text-sm text-gray-600">
              {stages[currentIndex]?.description}
            </p>
          </div>
        )}
      </div>

      {/* Mobile vertical layout */}
      <div className="sm:hidden space-y-4">
        {stages.map((stage, index) => {
          const stageStatus = getStageStatus(index);
          return (
            <div key={stage.id} className="flex items-center space-x-4">
              <div
                className={`
                  w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 border-2
                  ${stageStatus === 'complete' ? 'border-green-600 bg-green-50' : ''}
                  ${stageStatus === 'current' ? 'border-primary-600 bg-primary-50' : ''}
                  ${stageStatus === 'failed' ? 'border-red-600 bg-red-50' : ''}
                  ${stageStatus === 'pending-gps' ? 'border-yellow-600 bg-yellow-50' : ''}
                  ${stageStatus === 'pending' ? 'border-gray-200 bg-gray-50' : ''}
                `}
              >
                {getStageIcon(stageStatus)}
              </div>
              <div className="flex-1 min-w-0">
                <p
                  className={`text-sm font-medium ${
                    stageStatus === 'current'
                      ? 'text-primary-600'
                      : stageStatus === 'complete'
                      ? 'text-green-600'
                      : stageStatus === 'failed'
                      ? 'text-red-600'
                      : 'text-gray-500'
                  }`}
                >
                  {stage.label}
                </p>
                {stageStatus === 'current' && (
                  <p className="text-xs text-gray-500 mt-0.5">{stage.description}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
