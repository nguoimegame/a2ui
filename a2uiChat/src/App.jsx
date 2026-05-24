import React, { useState, useEffect, useRef } from 'react';
import { useDataModel, getByPointer } from './useDataModel';
import { A2UIRenderer } from './A2UIRenderer';
import './App.css';

const API_BASE = 'http://127.0.0.1:5000/api';

function App() {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      sender: 'agent',
      text: "Hello! I am your A2UI Agent. Ask me to 'Book a table', 'Create a TODO list', or 'Order a pizza' to see Generative UI in action!",
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [inputText, setInputText] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);

  // Active A2UI Surface state
  const [activeSurface, setActiveSurface] = useState(null); // { surfaceId, components }
  const [validationErrors, setValidationErrors] = useState({});
  const [workspaceTab, setWorkspaceTab] = useState('ui'); // 'ui' | 'datamodel' | 'components'

  // Data model management hook
  const { dataModel, getValue, setValue, updateBulk } = useDataModel({});

  const chatEndRef = useRef(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Processes incoming A2UI protocol messages
  const processA2uiMessages = (a2uiList) => {
    let currentSurface = activeSurface;
    
    a2uiList.forEach((msg) => {
      if (msg.createSurface) {
        currentSurface = {
          surfaceId: msg.createSurface.surfaceId,
          components: []
        };
        setActiveSurface(currentSurface);
        setValidationErrors({});
      }
      
      if (msg.updateComponents) {
        const { surfaceId, components } = msg.updateComponents;
        if (currentSurface && currentSurface.surfaceId === surfaceId) {
          currentSurface = {
            ...currentSurface,
            components: components
          };
          setActiveSurface(currentSurface);
        }
      }
      
      if (msg.updateDataModel) {
        const { surfaceId, path, value } = msg.updateDataModel;
        if (currentSurface && currentSurface.surfaceId === surfaceId) {
          // If updating root, overwrite bulk. Otherwise set value.
          if (path === '/') {
            updateBulk(value);
          } else {
            setValue(path, value);
          }
        }
      }

      if (msg.deleteSurface) {
        const { surfaceId } = msg.deleteSurface;
        if (currentSurface && currentSurface.surfaceId === surfaceId) {
          setActiveSurface(null);
          updateBulk({});
          setValidationErrors({});
        }
      }
    });
  };

  // Sends chat message to agent
  const sendMessage = async (text) => {
    if (!text.trim()) return;

    // Add user message to UI
    const userMsg = {
      id: Math.random().toString(),
      sender: 'user',
      text: text,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages((prev) => [...prev, userMsg]);
    setInputText('');
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          sessionId: sessionId
        })
      });

      if (!response.ok) throw new Error('Network error');
      
      const data = await response.json();
      
      if (data.sessionId) setSessionId(data.sessionId);

      // Add agent text response
      if (data.text) {
        setMessages((prev) => [
          ...prev,
          {
            id: Math.random().toString(),
            sender: 'agent',
            text: data.text,
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          }
        ]);
      }

      // Process A2UI elements
      if (data.a2ui && data.a2ui.length > 0) {
        processA2uiMessages(data.a2ui);
      }
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        {
          id: Math.random().toString(),
          sender: 'agent',
          text: 'Sorry, I encountered an error connecting to the agent backend.',
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Client-side validations for v0.9 (runs constraints checks before actions)
  const validateInputs = () => {
    if (!activeSurface || !activeSurface.components) return true;
    
    const errors = {};
    let isValid = true;

    activeSurface.components.forEach((c) => {
      if (c.checks && c.checks.length > 0) {
        const path = c.value?.path || c.value;
        const val = getValue(path);

        for (const check of c.checks) {
          if (check.type === 'required') {
            if (!val || (typeof val === 'string' && !val.trim())) {
              errors[c.id] = `${c.label || 'Field'} is required.`;
              isValid = false;
              break;
            }
          }
          if (check.type === 'email') {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (val && !emailRegex.test(val)) {
              errors[c.id] = 'Please enter a valid email address.';
              isValid = false;
              break;
            }
          }
          if (check.type === 'length' && val) {
            if (check.min && val.length < check.min) {
              errors[c.id] = `${c.label || 'Field'} must be at least ${check.min} characters.`;
              isValid = false;
              break;
            }
          }
        }
      }
    });

    setValidationErrors(errors);
    return isValid;
  };

  // Dispatches component actions to backend
  const handleAction = async (actionName, componentId, payload) => {
    // Run validation checks on client before submitting
    if (!validateInputs()) {
      return;
    }

    try {
      const response = await fetch(`${API_BASE}/action`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: actionName,
          surfaceId: activeSurface.surfaceId,
          sourceComponentId: componentId,
          payload: payload,
          dataModel: dataModel
        })
      });

      if (!response.ok) throw new Error('Action failed');

      const data = await response.json();
      if (data.a2ui && data.a2ui.length > 0) {
        processA2uiMessages(data.a2ui);
      }
    } catch (err) {
      console.error('Error executing action:', err);
    }
  };

  return (
    <div className="app-container">
      {/* Background blobs */}
      <div className="bg-blob blob-1"></div>
      <div className="bg-blob blob-2"></div>

      {/* Main layout */}
      <div className="main-layout">
        
        {/* Left Panel: Chatbox */}
        <div className="panel chat-panel">
          <header className="panel-header">
            <div className="agent-avatar">🤖</div>
            <div>
              <h2>A2UI Assistant</h2>
              <span className="status-tag">ADK Connected</span>
            </div>
          </header>

          <div className="chat-messages">
            {messages.map((m) => (
              <div key={m.id} className={`message-bubble ${m.sender}`}>
                <div className="bubble-content">
                  <p>{m.text}</p>
                  <span className="message-time">{m.time}</span>
                </div>
              </div>
            ))}
            {loading && (
              <div className="message-bubble agent">
                <div className="bubble-content loading-bubble">
                  <div className="bounce-dot"></div>
                  <div className="bounce-dot"></div>
                  <div className="bounce-dot"></div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Quick recommendations */}
          <div className="recommendations">
            <button onClick={() => sendMessage('Book a table')}>📅 Book Table</button>
            <button onClick={() => sendMessage('Create a TODO list')}>📝 Task List</button>
            <button onClick={() => sendMessage('Order a pizza')}>🍕 Pizza Builder</button>
            <button onClick={() => sendMessage('Component Showcase')}>🎨 Catalog Showcase</button>
          </div>

          <form className="chat-input-area" onSubmit={(e) => { e.preventDefault(); sendMessage(inputText); }}>
            <input
              type="text"
              placeholder="Ask me to build something..."
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              disabled={loading}
            />
            <button type="submit" disabled={loading || !inputText.trim()}>
              Send
            </button>
          </form>
        </div>

        {/* Right Panel: Surface Workspace */}
        <div className="panel workspace-panel">
          <header className="panel-header tab-header">
            <h2>Generative Workspace</h2>
            <div className="workspace-tabs">
              <button 
                className={workspaceTab === 'ui' ? 'active' : ''} 
                onClick={() => setWorkspaceTab('ui')}
              >
                Rendered UI
              </button>
              <button 
                className={workspaceTab === 'datamodel' ? 'active' : ''} 
                onClick={() => setWorkspaceTab('datamodel')}
                disabled={!activeSurface}
              >
                Data Model
              </button>
              <button 
                className={workspaceTab === 'components' ? 'active' : ''} 
                onClick={() => setWorkspaceTab('components')}
                disabled={!activeSurface}
              >
                Components Specs
              </button>
            </div>
          </header>

          <div className="workspace-content">
            {!activeSurface ? (
              <div className="workspace-placeholder">
                <div className="placeholder-icon">🎛️</div>
                <h3>No Active UI Surface</h3>
                <p>Type a prompt or click a quick suggestion to generate an interactive surface.</p>
              </div>
            ) : (
              <>
                {workspaceTab === 'ui' && (
                  <div className="ui-rendering-container">
                    <A2UIRenderer
                      surfaceId={activeSurface.surfaceId}
                      components={activeSurface.components}
                      dataModel={dataModel}
                      getValue={getValue}
                      setValue={setValue}
                      onAction={handleAction}
                      validationErrors={validationErrors}
                    />
                  </div>
                )}

                {workspaceTab === 'datamodel' && (
                  <div className="code-viewer">
                    <div className="code-header">
                      <span>Reactive State (Data Model JSON)</span>
                    </div>
                    <pre>
                      <code>{JSON.stringify(dataModel, null, 2)}</code>
                    </pre>
                  </div>
                )}

                {workspaceTab === 'components' && (
                  <div className="code-viewer">
                    <div className="code-header">
                      <span>A2UI Adjacency List Component Tree Specs</span>
                    </div>
                    <pre>
                      <code>{JSON.stringify(activeSurface.components, null, 2)}</code>
                    </pre>
                  </div>
                )}
              </>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}

export default App;
