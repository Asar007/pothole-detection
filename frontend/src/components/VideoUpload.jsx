import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Film, AlertCircle, CheckCircle } from 'lucide-react';

/**
 * Drag-and-drop video upload component
 */
export default function VideoUpload({ onUpload, isUploading, progress }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [validationError, setValidationError] = useState(null);

  const validateFile = (file) => {
    // Check file type
    const allowedTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska'];
    const allowedExtensions = ['.mp4', '.mov', '.avi', '.mkv'];
    const ext = file.name.toLowerCase().substring(file.name.lastIndexOf('.'));

    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(ext)) {
      return 'Invalid file type. Please upload MP4, MOV, AVI, or MKV video.';
    }

    // Check file size (500MB max for dashcam videos)
    const maxSize = 500 * 1024 * 1024;
    if (file.size > maxSize) {
      return 'File too large. Maximum size is 500MB.';
    }

    return null;
  };

  const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
    setValidationError(null);

    if (rejectedFiles.length > 0) {
      setValidationError('Invalid file. Please upload a video file under 500MB.');
      return;
    }

    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      const error = validateFile(file);

      if (error) {
        setValidationError(error);
        return;
      }

      setSelectedFile(file);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.mov', '.avi', '.mkv'],
    },
    maxSize: 500 * 1024 * 1024,
    multiple: false,
    disabled: isUploading,
  });

  const handleUpload = () => {
    if (selectedFile && onUpload) {
      onUpload(selectedFile);
    }
  };

  const clearSelection = () => {
    setSelectedFile(null);
    setValidationError(null);
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="w-full">
      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`
          relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200
          ${isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'}
          ${isUploading ? 'pointer-events-none opacity-75' : ''}
          ${validationError ? 'border-red-300 bg-red-50' : ''}
        `}
      >
        <input {...getInputProps()} />

        {isUploading ? (
          // Upload progress
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-primary-100 rounded-full flex items-center justify-center">
              <Upload className="w-8 h-8 text-primary-600 animate-bounce" />
            </div>
            <div>
              <p className="text-lg font-medium text-gray-900">Uploading...</p>
              <p className="text-sm text-gray-500 mt-1">{progress}% complete</p>
            </div>
            <div className="w-full max-w-xs mx-auto bg-gray-200 rounded-full h-2.5">
              <div
                className="bg-primary-600 h-2.5 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        ) : selectedFile ? (
          // Selected file preview
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-green-100 rounded-full flex items-center justify-center">
              <Film className="w-8 h-8 text-green-600" />
            </div>
            <div>
              <p className="text-lg font-medium text-gray-900">{selectedFile.name}</p>
              <p className="text-sm text-gray-500 mt-1">{formatFileSize(selectedFile.size)}</p>
            </div>
            <div className="flex justify-center space-x-3">
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  clearSelection();
                }}
                className="btn-secondary"
              >
                Change
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  handleUpload();
                }}
                className="btn-primary"
              >
                <Upload className="w-4 h-4 mr-2" />
                Upload & Analyze
              </button>
            </div>
          </div>
        ) : validationError ? (
          // Validation error
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-red-100 rounded-full flex items-center justify-center">
              <AlertCircle className="w-8 h-8 text-red-600" />
            </div>
            <div>
              <p className="text-lg font-medium text-red-900">Invalid File</p>
              <p className="text-sm text-red-600 mt-1">{validationError}</p>
            </div>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                clearSelection();
              }}
              className="btn-secondary"
            >
              Try Again
            </button>
          </div>
        ) : (
          // Default state
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-gray-100 rounded-full flex items-center justify-center">
              <Upload className="w-8 h-8 text-gray-400" />
            </div>
            <div>
              <p className="text-lg font-medium text-gray-900">
                {isDragActive ? 'Drop your video here' : 'Upload Dashcam Video'}
              </p>
              <p className="text-sm text-gray-500 mt-1">
                Drag & drop or click to select
              </p>
            </div>
            <div className="text-xs text-gray-400 space-y-1">
              <p>Supported formats: MP4, MOV, AVI, MKV</p>
              <p>Maximum size: 500MB | Recommended: 10-second clips</p>
            </div>
          </div>
        )}
      </div>

      {/* Upload tips */}
      <div className="mt-4 p-4 bg-blue-50 rounded-lg">
        <h4 className="text-sm font-medium text-blue-900 mb-2">Tips for best results:</h4>
        <ul className="text-sm text-blue-700 space-y-1">
          <li>- Use 10-second clips for optimal processing</li>
          <li>- Dashcam videos with embedded GPS work best</li>
          <li>- Ensure potholes are visible in the footage</li>
          <li>- Daylight recordings produce better detections</li>
        </ul>
      </div>
    </div>
  );
}
