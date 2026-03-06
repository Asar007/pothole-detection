import { useState } from 'react';
import { FileText, Download, Mail, Building2, CheckCircle, Clock, AlertCircle, Loader2 } from 'lucide-react';

/**
 * Complaint information card with PDF download
 */
export default function ComplaintCard({ complaint, onDownloadPdf }) {
  const [isDownloading, setIsDownloading] = useState(false);

  if (!complaint) {
    return null;
  }

  const getStatusInfo = (status) => {
    const info = {
      DRAFT: {
        label: 'Draft',
        icon: FileText,
        color: 'text-gray-600',
        bgColor: 'bg-gray-100',
      },
      PENDING: {
        label: 'Pending',
        icon: Clock,
        color: 'text-yellow-600',
        bgColor: 'bg-yellow-100',
      },
      DISPATCHED: {
        label: 'Dispatched',
        icon: Mail,
        color: 'text-blue-600',
        bgColor: 'bg-blue-100',
      },
      ACKNOWLEDGED: {
        label: 'Acknowledged',
        icon: CheckCircle,
        color: 'text-green-600',
        bgColor: 'bg-green-100',
      },
      RESOLVED: {
        label: 'Resolved',
        icon: CheckCircle,
        color: 'text-green-600',
        bgColor: 'bg-green-100',
      },
      REJECTED: {
        label: 'Rejected',
        icon: AlertCircle,
        color: 'text-red-600',
        bgColor: 'bg-red-100',
      },
    };
    return info[status] || info.PENDING;
  };

  const getAuthorityInfo = (type) => {
    const info = {
      NHAI: {
        label: 'National Highways Authority of India',
        shortLabel: 'NHAI',
        description: 'National Highway maintenance',
      },
      PWD: {
        label: 'Public Works Department',
        shortLabel: 'PWD',
        description: 'State Highway maintenance',
      },
      Municipal: {
        label: 'Municipal Corporation',
        shortLabel: 'Municipal',
        description: 'City road maintenance',
      },
    };
    return info[type] || { label: type, shortLabel: type, description: '' };
  };

  const statusInfo = getStatusInfo(complaint.status);
  const authorityInfo = getAuthorityInfo(complaint.authority_type);
  const StatusIcon = statusInfo.icon;

  const handleDownload = async () => {
    if (!onDownloadPdf || isDownloading) return;

    setIsDownloading(true);
    try {
      const url = await onDownloadPdf(complaint.complaint_id);
      if (url) {
        // Open download URL in new tab
        window.open(url, '_blank');
      }
    } catch (error) {
      console.error('Download failed:', error);
    } finally {
      setIsDownloading(false);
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

  return (
    <div className="card">
      <div className="p-4 border-b border-gray-200 bg-gray-50">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
              <FileText className="w-5 h-5 text-primary-600" />
            </div>
            <div>
              <h3 className="font-medium text-gray-900">Complaint Generated</h3>
              <p className="text-sm text-gray-500">
                Reference: <span className="font-mono">{complaint.reference_number}</span>
              </p>
            </div>
          </div>

          <span className={`badge ${statusInfo.bgColor} ${statusInfo.color}`}>
            <StatusIcon className="w-3 h-3 mr-1" />
            {statusInfo.label}
          </span>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* Authority */}
        <div className="flex items-start space-x-3">
          <Building2 className="w-5 h-5 text-gray-400 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-gray-900">{authorityInfo.label}</p>
            <p className="text-xs text-gray-500 mt-0.5">{authorityInfo.description}</p>
            {complaint.authority_email && (
              <p className="text-xs text-gray-400 mt-1 font-mono">
                {complaint.authority_email}
              </p>
            )}
          </div>
        </div>

        {/* Submission status */}
        {complaint.status === 'DISPATCHED' && (
          <div className="flex items-start space-x-3">
            <Mail className="w-5 h-5 text-blue-500 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-gray-900">Email Sent</p>
              <p className="text-xs text-gray-500 mt-0.5">
                Complaint has been dispatched to the authority
              </p>
            </div>
          </div>
        )}

        {/* Created date */}
        {complaint.created_at && (
          <div className="text-xs text-gray-500">
            Created: {formatDate(complaint.created_at)}
          </div>
        )}

        {/* Download button */}
        <button
          onClick={handleDownload}
          disabled={isDownloading}
          className="w-full btn-primary flex items-center justify-center"
        >
          {isDownloading ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Preparing Download...
            </>
          ) : (
            <>
              <Download className="w-4 h-4 mr-2" />
              Download Complaint PDF
            </>
          )}
        </button>

        {/* Hindi note */}
        <p className="text-xs text-center text-gray-400">
          PDF includes bilingual content (Hindi &amp; English)
        </p>
      </div>
    </div>
  );
}
