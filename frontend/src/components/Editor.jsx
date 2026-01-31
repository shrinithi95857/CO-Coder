import React, { useEffect, useRef, useState } from 'react';
import MonacoEditor from '@monaco-editor/react';

const Editor = ({ 
  content, 
  onChange, 
  onCursorChange, 
  language, 
  remoteCursors,
  readOnly 
}) => {
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);
  const [isEditorReady, setIsEditorReady] = useState(false);

  const handleEditorDidMount = (editor, monaco) => {
    editorRef.current = editor;
    setIsEditorReady(true);

    // Listen for cursor position changes
    editor.onDidChangeCursorPosition((e) => {
      if (onCursorChange) {
        onCursorChange({
          line: e.position.lineNumber,
          column: e.position.column
        });
      }
    });

    // Listen for content changes
    editor.onDidChangeModelContent(() => {
      if (onChange) {
        onChange(editor.getValue());
      }
    });
  };

  // Update remote cursor decorations
  useEffect(() => {
    if (!isEditorReady || !editorRef.current || !remoteCursors) return;

    const editor = editorRef.current;
    const monaco = window.monaco;

    // Remove old decorations
    decorationsRef.current = editor.deltaDecorations(decorationsRef.current, []);

    // Create new decorations for each remote cursor
    const newDecorations = Object.entries(remoteCursors).map(([userId, cursor]) => {
      if (!cursor.position) return null;

      return {
        range: new monaco.Range(
          cursor.position.line,
          cursor.position.column,
          cursor.position.line,
          cursor.position.column
        ),
        options: {
          className: 'remote-cursor',
          beforeContentClassName: 'remote-cursor-label',
          before: {
            content: cursor.username,
            inlineClassName: 'remote-cursor-label-text',
            inlineClassNameAffectsLetterSpacing: true,
          },
          glyphMarginClassName: 'remote-cursor-glyph',
          stickiness: monaco.editor.TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,
          zIndex: 100,
          hoverMessage: { value: `${cursor.username}'s cursor` }
        }
      };
    }).filter(Boolean);

    decorationsRef.current = editor.deltaDecorations([], newDecorations);

    // Add CSS for cursor colors dynamically
    const styleId = 'remote-cursor-styles';
    let styleElement = document.getElementById(styleId);
    
    if (!styleElement) {
      styleElement = document.createElement('style');
      styleElement.id = styleId;
      document.head.appendChild(styleElement);
    }

    const cursorStyles = Object.entries(remoteCursors).map(([userId, cursor]) => `
      .remote-cursor-${userId} {
        background-color: ${cursor.color};
        border-left: 2px solid ${cursor.color};
      }
      .remote-cursor-label-${userId}::before {
        content: "${cursor.username}";
        background-color: ${cursor.color};
        color: white;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 11px;
        position: absolute;
        top: -20px;
        white-space: nowrap;
      }
    `).join('\n');

    styleElement.textContent = cursorStyles;
  }, [remoteCursors, isEditorReady]);

  return (
    <div style={{ height: '100%', width: '100%' }}>
      <MonacoEditor
        height="100%"
        language={language}
        value={content}
        theme="vs-dark"
        onMount={handleEditorDidMount}
        options={{
          fontSize: 14,
          minimap: { enabled: true },
          scrollBeyondLastLine: false,
          wordWrap: 'on',
          automaticLayout: true,
          readOnly: readOnly || false,
          cursorStyle: 'line',
          cursorBlinking: 'smooth',
          renderWhitespace: 'selection',
          folding: true,
          lineNumbers: 'on',
          glyphMargin: true
        }}
      />
    </div>
  );
};

export default Editor;
