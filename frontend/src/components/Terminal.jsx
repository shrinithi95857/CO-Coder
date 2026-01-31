import React, { useState, useEffect, useRef, useImperativeHandle, forwardRef } from 'react';
import './Terminal.css';

const Terminal = forwardRef(({ 
  projectId, 
  currentUser, 
  socket, 
  isVisible, 
  onClose 
}, ref) => {
  const [output, setOutput] = useState([]);
  const [command, setCommand] = useState('');
  const [history, setHistory] = useState([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  const terminalEndRef = useRef(null);
  const inputRef = useRef(null);

  // Expose appendOutput so parent (Run button) can inject execution results
  useImperativeHandle(ref, () => ({
    appendOutput: (lines) => {
      setOutput(prev => [...prev, ...lines.map(l => ({ ...l, timestamp: new Date() }))]);
    }
  }));

  useEffect(() => {
    if (socket && projectId) {
      // Listen for terminal output from server (typed commands)
      const onTerminalOutput = (data) => {
        if (data.project_id === projectId) {
          setOutput(prev => [...prev, {
            type: data.type || 'stdout',
            content: data.output,
            timestamp: new Date()
          }]);
        }
      };

      const onTerminalClear = (data) => {
        if (data.project_id === projectId) {
          setOutput([]);
        }
      };

      socket.on('terminal_output', onTerminalOutput);
      socket.on('terminal_clear', onTerminalClear);

      return () => {
        socket.off('terminal_output', onTerminalOutput);
        socket.off('terminal_clear', onTerminalClear);
      };
    }
  }, [socket, projectId]);

  useEffect(() => {
    // Auto-scroll to bottom
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [output]);

  useEffect(() => {
    // Focus input when terminal becomes visible
    if (isVisible && inputRef.current) {
      inputRef.current.focus();
    }
  }, [isVisible]);

  const handleCommandSubmit = (e) => {
    e.preventDefault();
    if (!command.trim()) return;

    // Add command to output
    setOutput(prev => [...prev, {
      type: 'command',
      content: `$ ${command}`,
      timestamp: new Date()
    }]);

    // Add to history
    setHistory(prev => [...prev, command]);
    setHistoryIndex(-1);

    // Send command to server
    if (socket) {
      socket.emit('terminal_command', {
        project_id: projectId,
        user_id: currentUser?._id,
        command: command,
        terminal_id: 'default'
      });
    }

    setCommand('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (history.length > 0) {
        const newIndex = historyIndex < history.length - 1 ? historyIndex + 1 : historyIndex;
        setHistoryIndex(newIndex);
        setCommand(history[history.length - 1 - newIndex]);
      }
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (historyIndex > 0) {
        const newIndex = historyIndex - 1;
        setHistoryIndex(newIndex);
        setCommand(history[history.length - 1 - newIndex]);
      } else if (historyIndex === 0) {
        setHistoryIndex(-1);
        setCommand('');
      }
    }
  };

  const getOutputClass = (type) => {
    switch (type) {
      case 'command': return 'terminal-command';
      case 'error': return 'terminal-error';
      case 'stderr': return 'terminal-error';
      case 'success': return 'terminal-success';
      case 'info': return 'terminal-info';
      default: return 'terminal-output';
    }
  };

  if (!isVisible) return null;

  return (
    <div className="terminal-container">
      <div className="terminal-header">
        <div className="terminal-title">
          <span className="terminal-icon">💻</span>
          Terminal
        </div>
        <button className="terminal-close" onClick={onClose}>
          ✕
        </button>
      </div>
      
      <div className="terminal-body">
        <div className="terminal-output">
          {output.length === 0 && (
            <div className="terminal-welcome">
              Collaborative editor terminal. Type &apos;help&apos; for available commands, or use Run to execute code.
            </div>
          )}
          
          {output.map((line, index) => (
            <div key={index} className={getOutputClass(line.type)}>
              {line.content}
            </div>
          ))}
          
          <div ref={terminalEndRef} />
        </div>
        
        <form onSubmit={handleCommandSubmit} className="terminal-input-container">
          <span className="terminal-prompt">$</span>
          <input
            ref={inputRef}
            type="text"
            value={command}
            onChange={(e) => setCommand(e.target.value)}
            onKeyDown={handleKeyDown}
            className="terminal-input"
            placeholder="Enter command..."
            autoFocus
          />
        </form>
      </div>
    </div>
  );
});

Terminal.displayName = 'Terminal';

export default Terminal;
