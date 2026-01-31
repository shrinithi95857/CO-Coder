import React, { useState } from 'react';

const LANGUAGES = [
  { id: 'javascript', name: 'JavaScript' },
  { id: 'typescript', name: 'TypeScript' },
  { id: 'python', name: 'Python' },
  { id: 'java', name: 'Java' },
  { id: 'cpp', name: 'C++' },
  { id: 'c', name: 'C' },
  { id: 'csharp', name: 'C#' },
  { id: 'go', name: 'Go' },
  { id: 'rust', name: 'Rust' },
  { id: 'ruby', name: 'Ruby' },
  { id: 'php', name: 'PHP' },
  { id: 'html', name: 'HTML' },
  { id: 'css', name: 'CSS' },
  { id: 'json', name: 'JSON' },
  { id: 'sql', name: 'SQL' },
  { id: 'markdown', name: 'Markdown' }
];

const Toolbar = ({ 
  projectName,
  language,
  onLanguageChange,
  isLocalMode,
  onToggleMode,
  onCapture,
  onPullGlobal,
  hasLocalChanges,
  onRunCode,
  isRunning
}) => {
  const [captureMessage, setCaptureMessage] = useState('');
  const [showCaptureModal, setShowCaptureModal] = useState(false);

  const handleCapture = () => {
    setShowCaptureModal(true);
  };

  const confirmCapture = () => {
    onCapture(captureMessage);
    setCaptureMessage('');
    setShowCaptureModal(false);
  };

  return (
    <div className="toolbar">
      <div className="toolbar-left">
        <h2 className="project-name">{projectName}</h2>
        <select 
          className="language-select"
          value={language} 
          onChange={(e) => onLanguageChange(e.target.value)}
        >
          {LANGUAGES.map(lang => (
            <option key={lang.id} value={lang.id}>
              {lang.name}
            </option>
          ))}
        </select>
      </div>

      <div className="toolbar-center">
        <div className="mode-toggle">
          <button 
            className={`mode-btn ${!isLocalMode ? 'active' : ''}`}
            onClick={() => onToggleMode(false)}
          >
            🌐 Global
          </button>
          <button 
            className={`mode-btn ${isLocalMode ? 'active' : ''}`}
            onClick={() => onToggleMode(true)}
          >
            💻 Local
          </button>
        </div>
        {isLocalMode && hasLocalChanges && (
          <span className="unsaved-badge">Unsaved local changes</span>
        )}
      </div>

      <div className="toolbar-right">
        <button 
          className={`run-btn ${isRunning ? 'running' : ''}`}
          onClick={onRunCode}
          title="Run code"
          disabled={isRunning}
        >
          {isRunning ? '⏹️ Stop' : '▶️ Run'}
        </button>
        {isLocalMode && (
          <button 
            className="pull-btn"
            onClick={onPullGlobal}
            title="Pull latest global version"
          >
            ⬇️ Pull Global
          </button>
        )}
        <button 
          className="capture-btn"
          onClick={handleCapture}
          title="Capture current code as a new version"
        >
          📸 Capture
        </button>
      </div>

      {/* Capture Modal */}
      {showCaptureModal && (
        <div className="modal-overlay">
          <div className="modal">
            <h3>Capture Version</h3>
            <p>Save the current code as a new global version</p>
            <input
              type="text"
              placeholder="Version message (optional)"
              value={captureMessage}
              onChange={(e) => setCaptureMessage(e.target.value)}
              autoFocus
            />
            <div className="modal-buttons">
              <button 
                className="cancel-btn"
                onClick={() => setShowCaptureModal(false)}
              >
                Cancel
              </button>
              <button 
                className="confirm-btn"
                onClick={confirmCapture}
              >
                Capture
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Toolbar;
