import React, { useState } from 'react';

// Simple markdown formatter to support ### Headers, **bold**, and linebreaks
const renderMarkdown = (text) => {
  if (!text) return '';
  
  // Replace newlines with breaks
  let html = text.replace(/\n/g, '<br />');
  
  // Headers: ### Title -> <h3>Title</h3> (only if at start of string or after a <br />)
  html = html.replace(/(^|<br\s*\/?>)###\s*(.*?)(?=<br\s*\/?>|$)/g, '$1<h3>$2</h3>');
  html = html.replace(/(^|<br\s*\/?>)##\s*(.*?)(?=<br\s*\/?>|$)/g, '$1<h2>$2</h2>');
  
  // Bold: **text** -> <strong>text</strong>
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  
  // Italic: *text* -> <em>text</em>
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
  
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
};

export const A2UIRenderer = ({
  surfaceId,
  components,
  dataModel,
  getValue,
  setValue,
  onAction,
  validationErrors = {}
}) => {
  // Find root component (usually id="root" or the first component)
  const rootComponent = components.find(c => c.id === 'root') || components[0];

  // Store local active tab indices for each Tabs component
  const [activeTabs, setActiveTabs] = useState({});

  if (!rootComponent) {
    return <div className="a2ui-empty">No components in surface</div>;
  }

  // Recursive renderer for child nodes
  const renderComponent = (id) => {
    const c = components.find(comp => comp.id === id);
    if (!c) return null;

    const childIds = c.children || [];

    switch (c.component) {
      /* LAYOUT & CONTAINERS */
      case 'Column':
        return (
          <div key={c.id} id={c.id} className="a2ui-column">
            {childIds.map(renderComponent)}
          </div>
        );

      case 'Row':
        return (
          <div key={c.id} id={c.id} className="a2ui-row">
            {childIds.map(renderComponent)}
          </div>
        );

      case 'Card':
        return (
          <div key={c.id} id={c.id} className="a2ui-card">
            {childIds.map(renderComponent)}
          </div>
        );

      case 'List':
        return (
          <div key={c.id} id={c.id} className="a2ui-list-container">
            {childIds.map(renderComponent)}
          </div>
        );

      case 'Tabs': {
        const tabs = c.tabs || [];
        const activeIdx = activeTabs[c.id] !== undefined ? activeTabs[c.id] : 0;
        const activeTab = tabs[activeIdx];
        return (
          <div key={c.id} id={c.id} className="a2ui-tabs">
            <div className="a2ui-tabs-header">
              {tabs.map((tab, idx) => (
                <button
                  key={idx}
                  className={`a2ui-tab-btn ${activeIdx === idx ? 'active' : ''}`}
                  onClick={() => setActiveTabs(prev => ({ ...prev, [c.id]: idx }))}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <div className="a2ui-tabs-content">
              {activeTab && (activeTab.children || []).map(renderComponent)}
            </div>
          </div>
        );
      }

      case 'Modal': {
        const isOpen = c.isOpen ? !!getValue(c.isOpen?.path || c.isOpen) : true;
        if (!isOpen) return null;
        return (
          <div key={c.id} id={c.id} className="a2ui-modal-overlay">
            <div className="a2ui-modal">
              <div className="a2ui-modal-header">
                <h4>{c.title || 'Dialog'}</h4>
                <button 
                  className="a2ui-modal-close" 
                  onClick={() => setValue(c.isOpen?.path || c.isOpen, false)}
                >
                  ×
                </button>
              </div>
              <div className="a2ui-modal-body">
                {childIds.map(renderComponent)}
              </div>
            </div>
          </div>
        );
      }

      case 'Divider':
        return (
          <hr key={c.id} id={c.id} className="a2ui-divider" />
        );

      /* DISPLAY / CONTENT */
      case 'Text':
        return (
          <div key={c.id} id={c.id} className="a2ui-text">
            {renderMarkdown(c.text)}
          </div>
        );

      case 'Image': {
        const url = c.url?.path ? getValue(c.url.path) : c.url;
        return (
          <img
            key={c.id}
            id={c.id}
            src={url || 'https://placehold.co/400x200'}
            alt={c.alt || 'Generated A2UI Visual'}
            className="a2ui-image"
          />
        );
      }

      case 'Icon': {
        const icons = {
          info: 'ℹ️',
          warning: '⚠️',
          success: '✅',
          error: '❌',
          calendar: '📅',
          task: '📝',
          pizza: '🍕',
          star: '⭐',
          heart: '❤️',
          user: '👤',
          clock: '⏰',
          settings: '⚙️'
        };
        const emoji = icons[c.name] || '📌';
        return (
          <span key={c.id} id={c.id} className="a2ui-icon" title={c.name}>
            {emoji}
          </span>
        );
      }

      case 'Video': {
        const url = c.url?.path ? getValue(c.url.path) : c.url;
        return (
          <video
            key={c.id}
            id={c.id}
            src={url}
            controls
            className="a2ui-video"
          />
        );
      }

      case 'AudioPlayer': {
        const url = c.url?.path ? getValue(c.url.path) : c.url;
        return (
          <audio
            key={c.id}
            id={c.id}
            src={url}
            controls
            className="a2ui-audio"
          />
        );
      }

      /* INTERACTIVE & INPUTS */
      case 'Button':
        return (
          <button
            key={c.id}
            id={c.id}
            className="a2ui-button"
            onClick={() => onAction(c.action?.payload?.name, c.id, c.action?.payload)}
          >
            {c.label || c.text || 'Button'}
          </button>
        );

      case 'TextField': {
        const path = c.value?.path || c.value;
        const val = getValue(path);
        const error = validationErrors[c.id];
        return (
          <div key={c.id} id={c.id} className={`a2ui-field ${error ? 'has-error' : ''}`}>
            {c.label && <label className="a2ui-label">{c.label}</label>}
            <input
              type="text"
              className="a2ui-input"
              placeholder={c.placeholder || ''}
              value={val || ''}
              onChange={(e) => setValue(pointerFromPath(path), e.target.value)}
            />
            {error && <span className="a2ui-error-text">{error}</span>}
          </div>
        );
      }

      case 'CheckBox': {
        const path = c.value?.path || c.value;
        const checked = !!getValue(path);
        return (
          <div key={c.id} id={c.id} className="a2ui-checkbox-container">
            <label className="a2ui-checkbox-label">
              <input
                type="checkbox"
                className="a2ui-checkbox"
                checked={checked}
                onChange={(e) => setValue(pointerFromPath(path), e.target.checked)}
              />
              <span className="checkbox-custom-label">{c.label}</span>
            </label>
          </div>
        );
      }

      case 'DateTimeInput': {
        const path = c.value?.path || c.value;
        const val = getValue(path);
        const error = validationErrors[c.id];
        return (
          <div key={c.id} id={c.id} className={`a2ui-field ${error ? 'has-error' : ''}`}>
            {c.label && <label className="a2ui-label">{c.label}</label>}
            <input
              type="datetime-local"
              className="a2ui-input"
              value={val || ''}
              onChange={(e) => setValue(pointerFromPath(path), e.target.value)}
            />
            {error && <span className="a2ui-error-text">{error}</span>}
          </div>
        );
      }

      case 'ChoicePicker': {
        const path = c.value?.path || c.value;
        const val = getValue(path) || '';
        return (
          <div key={c.id} id={c.id} className="a2ui-field">
            {c.label && <label className="a2ui-label">{c.label}</label>}
            <select
              className="a2ui-select"
              value={val}
              onChange={(e) => setValue(pointerFromPath(path), e.target.value)}
            >
              {c.options?.map((opt, idx) => (
                <option key={idx} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        );
      }

      case 'Slider': {
        const path = c.value?.path || c.value;
        const val = getValue(path) || c.min || 0;
        return (
          <div key={c.id} id={c.id} className="a2ui-field">
            <div className="a2ui-slider-header">
              {c.label && <label className="a2ui-label">{c.label}</label>}
              <span className="a2ui-slider-val">{val}</span>
            </div>
            <input
              type="range"
              className="a2ui-slider"
              min={c.min !== undefined ? c.min : 0}
              max={c.max !== undefined ? c.max : 100}
              step={c.step !== undefined ? c.step : 1}
              value={val}
              onChange={(e) => setValue(pointerFromPath(path), Number(e.target.value))}
            />
          </div>
        );
      }

      default:
        return (
          <div key={c.id} className="a2ui-unknown">
            Unknown Component: {c.component}
          </div>
        );
    }
  };

  // Helper to ensure path starts with '/' (JSON Pointer standard)
  const pointerFromPath = (path) => {
    if (!path) return '';
    return path.startsWith('/') ? path : `/${path}`;
  };

  return (
    <div className="a2ui-surface" data-surface-id={surfaceId}>
      {renderComponent(rootComponent.id)}
    </div>
  );
};
