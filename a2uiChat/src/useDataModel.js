import { useState, useCallback } from 'react';

// Decodes JSON Pointer path segments
const decodeSegment = (segment) => {
  return segment.replace(/~1/g, '/').replace(/~0/g, '~');
};

// Gets nested value from object using JSON Pointer
export const getByPointer = (obj, pointer) => {
  if (!pointer || pointer === '/') return obj;
  if (!pointer.startsWith('/')) return undefined;
  
  const segments = pointer.split('/').slice(1);
  let current = obj;
  
  for (const seg of segments) {
    const key = decodeSegment(seg);
    if (current === undefined || current === null) return undefined;
    current = current[key];
  }
  return current;
};

// Sets nested value in object using JSON Pointer and returns a new object
export const setByPointer = (obj, pointer, value) => {
  if (!pointer || pointer === '/') return value;
  if (!pointer.startsWith('/')) return obj;
  
  const segments = pointer.split('/').slice(1);
  const newObj = JSON.parse(JSON.stringify(obj)); // Deep clone to avoid mutation
  let current = newObj;
  
  for (let i = 0; i < segments.length; i++) {
    const key = decodeSegment(segments[i]);
    
    if (i === segments.length - 1) {
      current[key] = value;
    } else {
      if (current[key] === undefined || current[key] === null) {
        const nextSegment = segments[i + 1];
        current[key] = /^\d+$/.test(nextSegment) ? [] : {};
      }
      current = current[key];
    }
  }
  return newObj;
};

export const useDataModel = (initialData = {}) => {
  const [dataModel, setDataModel] = useState(initialData);

  const getValue = useCallback((pointer) => {
    return getByPointer(dataModel, pointer);
  }, [dataModel]);

  const setValue = useCallback((pointer, value) => {
    setDataModel((prev) => setByPointer(prev, pointer, value));
  }, []);

  const updateBulk = useCallback((newData) => {
    setDataModel(newData);
  }, []);

  return {
    dataModel,
    setDataModel,
    getValue,
    setValue,
    updateBulk,
  };
};
