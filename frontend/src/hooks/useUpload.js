import { useState, useCallback, useRef } from 'react';
import { apiConfig } from '../config/aws-config';
import { useAuth } from './useAuth';

/**
 * Custom hook for managing video uploads and status polling
 */
export function useUpload() {
  const [uploads, setUploads] = useState([]);
  const [currentUpload, setCurrentUpload] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const pollingRef = useRef(null);
  const { getAuthToken, isDemoMode } = useAuth();

  // Helper to make API requests
  const apiRequest = useCallback(async (path, options = {}) => {
    const token = await getAuthToken();
    const headers = {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    };

    // In demo mode or without token, add user_id to query
    let url = `${apiConfig.endpoint}${path}`;
    if (isDemoMode || !token) {
      const separator = url.includes('?') ? '&' : '?';
      url += `${separator}user_id=demo-user`;
    }

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `HTTP error ${response.status}`);
    }

    return response.json();
  }, [getAuthToken, isDemoMode]);

  // Upload a single chunk
  const uploadChunk = async (url, chunk, partNumber) => {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();

      xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          const etag = xhr.getResponseHeader('ETag');
          resolve({ part_number: partNumber, etag: etag?.replace(/"/g, '') || '' });
        } else {
          reject(new Error(`Chunk ${partNumber} failed with status ${xhr.status}`));
        }
      });

      xhr.addEventListener('error', () => reject(new Error(`Chunk ${partNumber} failed`)));
      xhr.open('PUT', url);
      xhr.send(chunk);
    });
  };

  // Get presigned URL and upload file (with multipart support)
  const uploadVideo = useCallback(async (file) => {
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      // Step 1: Get presigned URL(s)
      const presignResponse = await apiRequest('/uploads/presign', {
        method: 'POST',
        body: JSON.stringify({
          filename: file.name,
          content_type: file.type || 'video/mp4',
          file_size: file.size,
        }),
      });

      const { upload_id, multipart, presigned_url, part_urls, chunk_size } = presignResponse;

      if (multipart && part_urls) {
        // Multipart upload - upload chunks in parallel
        const totalParts = part_urls.length;
        let completedParts = 0;
        const parts = [];

        // Upload chunks in parallel (max 4 concurrent)
        const concurrency = 4;
        const chunks = [];

        for (let i = 0; i < totalParts; i++) {
          const start = i * chunk_size;
          const end = Math.min(start + chunk_size, file.size);
          chunks.push({
            partUrl: part_urls[i],
            blob: file.slice(start, end),
          });
        }

        // Process chunks in batches
        for (let i = 0; i < chunks.length; i += concurrency) {
          const batch = chunks.slice(i, i + concurrency);
          const results = await Promise.all(
            batch.map(({ partUrl, blob }) =>
              uploadChunk(partUrl.url, blob, partUrl.part_number)
            )
          );

          parts.push(...results);
          completedParts += batch.length;
          setUploadProgress(Math.round((completedParts / totalParts) * 95)); // Reserve 5% for completion
        }

        // Complete multipart upload
        await apiRequest(`/uploads/${upload_id}/complete`, {
          method: 'POST',
          body: JSON.stringify({ parts }),
        });

        setUploadProgress(100);
      } else {
        // Simple single-part upload
        const xhr = new XMLHttpRequest();

        await new Promise((resolve, reject) => {
          xhr.upload.addEventListener('progress', (event) => {
            if (event.lengthComputable) {
              const progress = Math.round((event.loaded / event.total) * 100);
              setUploadProgress(progress);
            }
          });

          xhr.addEventListener('load', () => {
            if (xhr.status >= 200 && xhr.status < 300) {
              resolve();
            } else {
              reject(new Error(`Upload failed with status ${xhr.status}`));
            }
          });

          xhr.addEventListener('error', () => reject(new Error('Upload failed')));

          xhr.open('PUT', presigned_url);
          xhr.setRequestHeader('Content-Type', file.type || 'video/mp4');
          xhr.send(file);
        });
      }

      // Return the upload ID for status polling
      setCurrentUpload({ upload_id, filename: file.name, status: 'UPLOADING' });
      return upload_id;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsUploading(false);
    }
  }, [apiRequest]);

  // Fetch upload status
  const fetchUploadStatus = useCallback(async (uploadId) => {
    try {
      const data = await apiRequest(`/uploads/${uploadId}`);
      setCurrentUpload(data);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [apiRequest]);

  // Poll for status updates
  const startPolling = useCallback((uploadId, onComplete, interval = 3000) => {
    // Clear any existing polling
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
    }

    const poll = async () => {
      try {
        const data = await fetchUploadStatus(uploadId);

        // Check for completion or failure states
        const terminalStates = ['COMPLETED', 'FAILED', 'PENDING_GPS'];
        if (terminalStates.includes(data.status)) {
          clearInterval(pollingRef.current);
          pollingRef.current = null;
          if (onComplete) {
            onComplete(data);
          }
        }
      } catch (err) {
        console.error('Polling error:', err);
        // Don't stop polling on transient errors
      }
    };

    // Initial fetch
    poll();

    // Set up interval
    pollingRef.current = setInterval(poll, interval);

    // Return cleanup function
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
        pollingRef.current = null;
      }
    };
  }, [fetchUploadStatus]);

  // Stop polling
  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  }, []);

  // List all uploads
  const fetchUploads = useCallback(async (options = {}) => {
    try {
      const params = new URLSearchParams();
      if (options.limit) params.append('limit', options.limit);
      if (options.status) params.append('status', options.status);

      const queryString = params.toString();
      const path = queryString ? `/uploads?${queryString}` : '/uploads';
      const data = await apiRequest(path);

      setUploads(data.uploads || []);
      return data.uploads;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [apiRequest]);

  // Submit manual GPS coordinates
  const submitGps = useCallback(async (uploadId, latitude, longitude) => {
    try {
      const data = await apiRequest(`/uploads/${uploadId}/gps`, {
        method: 'POST',
        body: JSON.stringify({ latitude, longitude }),
      });
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [apiRequest]);

  // Get PDF download URL
  const getPdfUrl = useCallback(async (complaintId) => {
    try {
      const data = await apiRequest(`/complaints/${complaintId}/pdf`);
      return data.download_url;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [apiRequest]);

  return {
    uploads,
    currentUpload,
    uploadProgress,
    isUploading,
    error,
    uploadVideo,
    fetchUploadStatus,
    startPolling,
    stopPolling,
    fetchUploads,
    submitGps,
    getPdfUrl,
    clearError: () => setError(null),
  };
}

export default useUpload;
