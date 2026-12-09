import { useCallback, useEffect, useState } from 'react';

const STORAGE_KEY = 'mathgenius_conversations_v1';

function createEmptyConversation(title = 'New Chat') {
  const now = new Date().toISOString();
  return {
    id: `conv_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
    title,
    createdAt: now,
    updatedAt: now,
    messages: [],
  };
}

function getStorageKey(userId) {
  return userId ? `mathgenius_conversations_v1_${userId}` : 'mathgenius_conversations_v1_guest';
}

function loadInitialConversations(storageKey) {
  try {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return [createEmptyConversation()];
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed) && parsed.length > 0) {
      return parsed;
    }
  } catch {
    // ignore corrupted localStorage
  }
  return [createEmptyConversation()];
}

export function useConversations(userId = null) {
  const storageKey = getStorageKey(userId);
  const [conversations, setConversations] = useState(() => loadInitialConversations(storageKey));
  const [activeId, setActiveId] = useState(() => conversations[0]?.id || null);

  useEffect(() => {
    const loaded = loadInitialConversations(storageKey);
    setConversations(loaded);
    setActiveId(loaded[0]?.id || null);
  }, [storageKey]);

  useEffect(() => {
    try {
      localStorage.setItem(storageKey, JSON.stringify(conversations));
    } catch {
      // ignore storage quota exceeded
    }
  }, [conversations, storageKey]);

  const activeConversation =
    conversations.find((c) => c.id === activeId) || conversations[0] || null;

  const createConversation = useCallback((initialTitle = 'New Chat') => {
    const fresh = createEmptyConversation(initialTitle);
    setConversations((prev) => [fresh, ...prev]);
    setActiveId(fresh.id);
    return fresh.id;
  }, []);

  const selectConversation = useCallback((id) => {
    setActiveId(id);
  }, []);

  const renameConversation = useCallback((id, newTitle) => {
    const cleaned = newTitle.trim();
    if (!cleaned) return;
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, title: cleaned, updatedAt: new Date().toISOString() } : c))
    );
  }, []);

  const deleteConversation = useCallback(
    (id) => {
      setConversations((prev) => {
        const remaining = prev.filter((c) => c.id !== id);
        if (remaining.length === 0) {
          const fresh = createEmptyConversation();
          setActiveId(fresh.id);
          return [fresh];
        }
        if (id === activeId) {
          setActiveId(remaining[0].id);
        }
        return remaining;
      });
    },
    [activeId]
  );

  const addMessage = useCallback((convId, message) => {
    setConversations((prev) =>
      prev.map((c) => {
        if (c.id !== convId) return c;
        const shouldAutoTitle =
          c.messages.length === 0 && c.title === 'New Chat' && message.role === 'user' && message.content;
        const autoTitle = shouldAutoTitle
          ? message.content.slice(0, 42) + (message.content.length > 42 ? '...' : '')
          : c.title;
        return {
          ...c,
          title: autoTitle,
          updatedAt: new Date().toISOString(),
          messages: [...c.messages, message],
        };
      })
    );
  }, []);

  const updateMessage = useCallback((convId, msgId, patch) => {
    setConversations((prev) =>
      prev.map((c) => {
        if (c.id !== convId) return c;
        return {
          ...c,
          updatedAt: new Date().toISOString(),
          messages: c.messages.map((m) => (m.id === msgId ? { ...m, ...patch } : m)),
        };
      })
    );
  }, []);

  const clearAllConversations = useCallback(() => {
    const fresh = createEmptyConversation();
    setConversations([fresh]);
    setActiveId(fresh.id);
  }, []);

  return {
    conversations,
    activeConversation,
    activeId: activeConversation?.id || null,
    createConversation,
    selectConversation,
    renameConversation,
    deleteConversation,
    addMessage,
    updateMessage,
    clearAllConversations,
  };
}
