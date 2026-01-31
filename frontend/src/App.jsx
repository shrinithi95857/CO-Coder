import React, { useState, useEffect, useRef } from 'react';
import { io } from 'socket.io-client';
import axios from 'axios';
import Editor from './components/Editor';
import Toolbar from './components/Toolbar';
import UserList from './components/UserList';
import VersionHistory from './components/VersionHistory';
import Terminal from './components/Terminal';
import FileExplorer, { MAIN_DOC } from './components/FileExplorer';
import './App.css';

const API_URL = 'http://localhost:5000';
const SOCKET_URL = 'http://localhost:5000';

function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [project, setProject] = useState(null);
  const [content, setContent] = useState('');
  const [localContent, setLocalContent] = useState('');
  const [isLocalMode, setIsLocalMode] = useState(false);
  const [activeUsers, setActiveUsers] = useState({});
  const [versions, setVersions] = useState([]);
  const [hasLocalChanges, setHasLocalChanges] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);
  const [isTerminalVisible, setIsTerminalVisible] = useState(false);
  const [socket, setSocket] = useState(null);
  const [selectedFilePath, setSelectedFilePath] = useState(MAIN_DOC);
  const [fileContent, setFileContent] = useState(null);
  
  const socketRef = useRef(null);
  const debounceTimer = useRef(null);
  const terminalRef = useRef(null);

  // Initialize app
  useEffect(() => {
    initializeApp();
    return () => {
      if (socketRef.current) {
        socketRef.current.disconnect();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const initializeApp = async () => {
    try {
      // For demo, use a simple username prompt
      const username = prompt('Enter your username:') || 'Anonymous';
      
      // Create/get user
      const userResponse = await axios.post(`${API_URL}/api/users`, { username });
      const user = userResponse.data;
      setCurrentUser(user);

      // Get or create default project
      let projectData;
      try {
        const projectsResponse = await axios.get(`${API_URL}/api/projects`);
        if (projectsResponse.data.length > 0) {
          projectData = projectsResponse.data[0];
        }
      } catch (error) {
        console.log('No projects found, creating default project');
      }

      if (!projectData) {
        const createProjectResponse = await axios.post(`${API_URL}/api/projects`, {
          name: 'Default Project',
          owner_id: user._id,
          language: 'javascript'
        });
        projectData = createProjectResponse.data;
      }

      setProject(projectData);
      setContent(projectData.global_content);
      setLocalContent(projectData.global_content);
      setSelectedFilePath(MAIN_DOC);
      setFileContent(null);

      // Load versions
      loadVersions(projectData._id);

      // Initialize socket connection
      const newSocket = io(SOCKET_URL);
      socketRef.current = newSocket;

      newSocket.on('connect', () => {
        console.log('Connected to server');
        setSocket(newSocket);
        
        // Join project room
        newSocket.emit('join_project', {
          project_id: projectData._id,
          user_id: user._id,
          username: user.username,
          color: user.color
        });
      });

      newSocket.on('active_users', (data) => {
        setActiveUsers(data.users);
      });

      newSocket.on('user_joined', (data) => {
        setActiveUsers(prev => ({
          ...prev,
          [data.user_id]: {
            username: data.username,
            color: data.color,
            cursor_position: null
          }
        }));
      });

      newSocket.on('user_left', (data) => {
        setActiveUsers(prev => {
          const newUsers = { ...prev };
          delete newUsers[data.user_id];
          return newUsers;
        });
      });

      newSocket.on('code_update', (data) => {
        if (!data.is_local) {
          setContent(data.content);
        }
      });

      newSocket.on('cursor_update', (data) => {
        setActiveUsers(prev => ({
          ...prev,
          [data.user_id]: {
            ...prev[data.user_id],
            cursor_position: data.position
          }
        }));
      });

      newSocket.on('global_content_updated', (data) => {
        setContent(data.content);
        if (!isLocalMode) {
          setLocalContent(data.content);
        }
      });

      newSocket.on('new_version', (data) => {
        loadVersions(data.project_id);
      });

      setIsLoading(false);
    } catch (error) {
      console.error('Error initializing app:', error);
      alert('Error connecting to server. Please make sure the backend is running.');
    }
  };

  const loadVersions = async (projectId) => {
    try {
      const response = await axios.get(`${API_URL}/api/versions/project/${projectId}`);
      setVersions(response.data);
    } catch (error) {
      console.error('Error loading versions:', error);
    }
  };

  const handleCodeChange = (newContent) => {
    // Editing a file from the explorer
    if (selectedFilePath && selectedFilePath !== MAIN_DOC) {
      setFileContent(newContent);
      clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => {
        axios.put(`${API_URL}/api/projects/${project._id}/files/content`, {
          path: selectedFilePath,
          content: newContent
        }).catch(err => console.error('Error saving file:', err));
      }, 1000);
      return;
    }

    if (isLocalMode) {
      setLocalContent(newContent);
      setHasLocalChanges(newContent !== content);
      
      clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => {
        saveLocalDraft(newContent);
      }, 1000);
    } else {
      setContent(newContent);
      
      if (socketRef.current) {
        socketRef.current.emit('code_change', {
          project_id: project._id,
          user_id: currentUser._id,
          content: newContent,
          is_local: false
        });
      }

      clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => {
        saveGlobalContent(newContent);
      }, 1000);
    }
  };

  const saveGlobalContent = async (newContent) => {
    try {
      await axios.put(`${API_URL}/api/projects/${project._id}/global`, {
        content: newContent
      });
    } catch (error) {
      console.error('Error saving global content:', error);
    }
  };

  const saveLocalDraft = async (newContent) => {
    try {
      await axios.put(`${API_URL}/api/projects/${project._id}/local/${currentUser._id}`, {
        content: newContent
      });
    } catch (error) {
      console.error('Error saving local draft:', error);
    }
  };

  const handleCursorChange = (position) => {
    if (socketRef.current && project && currentUser) {
      socketRef.current.emit('cursor_move', {
        project_id: project._id,
        user_id: currentUser._id,
        position
      });
    }
  };

  const handleToggleMode = async (localMode) => {
    if (localMode) {
      // Switching to local mode
      try {
        const response = await axios.get(
          `${API_URL}/api/projects/${project._id}/local/${currentUser._id}`
        );
        if (response.data.content) {
          setLocalContent(response.data.content);
        } else {
          setLocalContent(content);
        }
      } catch (error) {
        setLocalContent(content);
      }
    } else {
      // Switching to global mode
      setLocalContent(content);
      setHasLocalChanges(false);
    }
    setIsLocalMode(localMode);
  };

  const handleCapture = async (message) => {
    try {
      const contentToCapture = isLocalMode ? localContent : content;
      
      // Create version
      const response = await axios.post(`${API_URL}/api/versions`, {
        project_id: project._id,
        content: contentToCapture,
        captured_by: currentUser.username,
        message
      });

      // Update global content
      await saveGlobalContent(contentToCapture);
      setContent(contentToCapture);

      // Clear local draft if in local mode
      if (isLocalMode) {
        await axios.delete(
          `${API_URL}/api/projects/${project._id}/local/${currentUser._id}`
        );
        setHasLocalChanges(false);
      }

      // Notify other users via socket
      if (socketRef.current) {
        socketRef.current.emit('version_captured', {
          project_id: project._id,
          version: response.data
        });
        socketRef.current.emit('global_update', {
          project_id: project._id,
          content: contentToCapture,
          user_id: currentUser._id
        });
      }

      alert('Version captured successfully!');
    } catch (error) {
      console.error('Error capturing version:', error);
      alert('Error capturing version');
    }
  };

  const handlePullGlobal = () => {
    setLocalContent(content);
    setHasLocalChanges(false);
  };

  const handleRestoreVersion = async (version) => {
    if (window.confirm('Restore this version? This will replace the current global content.')) {
      try {
        await saveGlobalContent(version.content);
        setContent(version.content);
        
        if (socketRef.current) {
          socketRef.current.emit('global_update', {
            project_id: project._id,
            content: version.content,
            user_id: currentUser._id
          });
        }

        alert('Version restored successfully!');
      } catch (error) {
        console.error('Error restoring version:', error);
        alert('Error restoring version');
      }
    }
  };

  const handleFileSelect = async (path, node) => {
    setSelectedFilePath(path);
    if (path === MAIN_DOC || !path) {
      setFileContent(null);
      return;
    }
    try {
      const response = await axios.get(`${API_URL}/api/projects/${project._id}/files/content`, {
        params: { path }
      });
      setFileContent(response.data.content || '');
    } catch (error) {
      console.error('Error loading file:', error);
      setFileContent('');
    }
  };

  const handleLanguageChange = async (newLanguage) => {
    try {
      await axios.put(`${API_URL}/api/projects/${project._id}/language`, {
        language: newLanguage
      });
      setProject(prev => ({ ...prev, language: newLanguage }));
    } catch (error) {
      console.error('Error updating language:', error);
    }
  };

  const handleRunCode = async () => {
    if (isRunning) {
      setIsRunning(false);
      return;
    }

    const currentContent = (selectedFilePath === MAIN_DOC)
      ? (isLocalMode ? localContent : content)
      : (fileContent ?? content);
    
    if (!currentContent.trim()) {
      alert('No code to run!');
      return;
    }

    setIsRunning(true);
    setIsTerminalVisible(true);

    try {
      const response = await axios.post(`${API_URL}/api/execute`, {
        code: currentContent,
        language: project.language,
        input: '',
        timeout: 30
      });

      // Show execution result in terminal via ref
      const outputLines = [];
      if (response.data.success) {
        if (response.data.output) {
          outputLines.push({ type: 'stdout', content: response.data.output });
        }
        if (response.data.error) {
          outputLines.push({ type: 'stderr', content: response.data.error });
        }
        outputLines.push({ type: 'success', content: 'Process finished with exit code 0\n' });
      } else {
        outputLines.push({ type: 'error', content: `Execution Error: ${response.data.error}\n` });
      }
      terminalRef.current?.appendOutput(outputLines);
    } catch (error) {
      console.error('Error executing code:', error);
      terminalRef.current?.appendOutput([{
        type: 'error',
        content: `Connection Error: Failed to connect to execution server: ${error.message}\n`
      }]);
    } finally {
      setIsRunning(false);
    }
  };

  if (isLoading || !currentUser || !project) {
    return (
      <div className="loading-screen">
        <h2>Loading Collaborative Editor...</h2>
      </div>
    );
  }

  return (
    <div className="app">
      <Toolbar
        projectName={project.name}
        language={project.language}
        onLanguageChange={handleLanguageChange}
        isLocalMode={isLocalMode}
        onToggleMode={handleToggleMode}
        onCapture={handleCapture}
        onPullGlobal={handlePullGlobal}
        hasLocalChanges={hasLocalChanges}
        onRunCode={handleRunCode}
        isRunning={isRunning}
      />
      
      <div className="main-content">
        <div className="explorer-panel">
          <FileExplorer
            projectId={project._id}
            apiUrl={API_URL}
            onFileSelect={handleFileSelect}
            selectedPath={selectedFilePath}
          />
        </div>
        <div className="editor-container">
          <Editor
            content={selectedFilePath === MAIN_DOC
              ? (isLocalMode ? localContent : content)
              : (fileContent ?? '')}
            onChange={handleCodeChange}
            onCursorChange={handleCursorChange}
            language={project.language}
            remoteCursors={activeUsers}
            readOnly={false}
          />
        </div>

        <div className="sidebar">
          <UserList
            currentUser={currentUser}
            activeUsers={activeUsers}
          />
          <VersionHistory
            versions={versions}
            onRestoreVersion={handleRestoreVersion}
          />
          
          <div className="terminal-toggle-container">
            <button 
              className={`terminal-toggle ${isTerminalVisible ? 'active' : ''}`}
              onClick={() => setIsTerminalVisible(!isTerminalVisible)}
            >
              {isTerminalVisible ? '📱 Hide Terminal' : '💻 Show Terminal'}
            </button>
          </div>
        </div>
      </div>

      <Terminal
        ref={terminalRef}
        projectId={project._id}
        currentUser={currentUser}
        socket={socket}
        isVisible={isTerminalVisible}
        onClose={() => setIsTerminalVisible(false)}
      />
    </div>
  );
}

export default App;
