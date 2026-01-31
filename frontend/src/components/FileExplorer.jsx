import React, { useState, useEffect } from 'react';
import './FileExplorer.css';

const MAIN_DOC = '__main__';

const FileExplorer = ({ projectId, apiUrl, onFileSelect, selectedPath }) => {
  const [fileTree, setFileTree] = useState(null);
  const [expandedFolders, setExpandedFolders] = useState(new Set(['root', 'src']));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (projectId) {
      loadFileTree();
    } else {
      setFileTree(null);
      setLoading(false);
    }
  }, [projectId, apiUrl]);

  const loadFileTree = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(`${apiUrl}/api/projects/${projectId}/files`);
      if (!response.ok) throw new Error('Failed to load file tree');
      const tree = await response.json();
      setFileTree(tree);
    } catch (err) {
      setError(err.message);
      setFileTree(null);
    } finally {
      setLoading(false);
    }
  };

  const toggleFolder = (path) => {
    setExpandedFolders(prev => {
      const next = new Set(prev);
      if (next.has(path)) {
        next.delete(path);
      } else {
        next.add(path);
      }
      return next;
    });
  };

  const renderTree = (node, path = '') => {
    if (!node || typeof node !== 'object') return null;

    const isFolder = node.type === 'folder';
    const nodePath = path ? `${path}/${node.name}` : node.name;
    const nodeKey = path ? `${path}/${node.name}` : node.name;
    const isExpanded = expandedFolders.has(nodeKey);
    const isSelected = selectedPath === nodePath;

    if (isFolder) {
      const children = node.children || {};
      const childNodes = Object.values(children);
      
      return (
        <div key={nodeKey} className="file-explorer-node">
          <div
            className={`file-explorer-item folder ${isExpanded ? 'expanded' : ''}`}
            onClick={() => toggleFolder(nodeKey)}
          >
            <span className="file-explorer-icon">
              {isExpanded ? '📂' : '📁'}
            </span>
            <span className="file-explorer-name">{node.name}</span>
          </div>
          {isExpanded && childNodes.length > 0 && (
            <div className="file-explorer-children">
              {childNodes.map(child => renderTree(child, nodePath))}
            </div>
          )}
        </div>
      );
    } else {
      const ext = (node.name || '').split('.').pop()?.toLowerCase();
      const icons = {
        js: '🟨', py: '🐍', java: '☕', cpp: '🔧', c: '⚙️',
        html: '🌐', css: '🎨', json: '📋', md: '📝', txt: '📄'
      };
      const icon = icons[ext] || '📄';

      return (
        <div
          key={nodeKey}
          className={`file-explorer-item file ${isSelected ? 'selected' : ''}`}
          onClick={() => onFileSelect && onFileSelect(nodePath, node)}
        >
          <span className="file-explorer-icon">{icon}</span>
          <span className="file-explorer-name">{node.name}</span>
        </div>
      );
    }
  };

  if (loading) {
    return (
      <div className="file-explorer">
        <h3 className="file-explorer-title">Explorer</h3>
        <div className="file-explorer-loading">Loading...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="file-explorer">
        <h3 className="file-explorer-title">Explorer</h3>
        <div className="file-explorer-error">{error}</div>
      </div>
    );
  }

  const root = fileTree || {};
  const rootChildren = root?.children ? Object.values(root.children) : [];
  const basePath = root?.name === 'root' ? '' : (root?.name || '');

  return (
    <div className="file-explorer">
      <h3 className="file-explorer-title">Explorer</h3>
      <div className="file-explorer-tree">
        <div
          className={`file-explorer-item file ${!selectedPath || selectedPath === MAIN_DOC ? 'selected' : ''}`}
          onClick={() => onFileSelect && onFileSelect(MAIN_DOC, null)}
        >
          <span className="file-explorer-icon">📄</span>
          <span className="file-explorer-name">Main</span>
        </div>
        {rootChildren.map(child => renderTree(child, basePath))}
      </div>
    </div>
  );
};

export { MAIN_DOC };

export default FileExplorer;
