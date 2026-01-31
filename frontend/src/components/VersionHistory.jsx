import React from 'react';

const VersionHistory = ({ versions, onRestoreVersion, currentVersionId }) => {
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="version-history">
      <h3>Version History</h3>
      {versions.length === 0 ? (
        <p className="no-versions">No versions captured yet</p>
      ) : (
        <div className="version-list">
          {versions.map((version, index) => (
            <div 
              key={version._id} 
              className={`version-item ${currentVersionId === version._id ? 'active' : ''}`}
            >
              <div className="version-info">
                <span className="version-number">v{versions.length - index}</span>
                <span className="version-date">{formatDate(version.timestamp)}</span>
              </div>
              {version.message && (
                <p className="version-message">{version.message}</p>
              )}
              <div className="version-meta">
                <span className="version-author">by {version.captured_by}</span>
              </div>
              <button 
                className="restore-btn"
                onClick={() => onRestoreVersion(version)}
                title="Restore this version"
              >
                Restore
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default VersionHistory;
