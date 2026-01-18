import { useState, useCallback } from 'react';
import { chatApi } from '../lib/api';
import type { ChatResponse, ChatAction } from '../types';

export interface ChatMessageItem {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  sectionContent?: string;
  sectionType?: string;
  reviewResults?: unknown[];
  actions?: ChatAction[];
  metadata?: Record<string, unknown>;
}

export function useChat(projectId: string | undefined) {
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [loading, setLoading] = useState(false);

  const addMessage = useCallback((message: Omit<ChatMessageItem, 'id' | 'timestamp'>) => {
    const newMessage: ChatMessageItem = {
      ...message,
      id: crypto.randomUUID(),
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, newMessage]);
    return newMessage;
  }, []);

  const sendMessage = async (content: string) => {
    if (!projectId) throw new Error('No project ID');

    // Add user message
    addMessage({
      role: 'user',
      content,
    });

    setLoading(true);
    try {
      const response: ChatResponse = await chatApi.send(projectId, { content });

      // Add assistant response
      addMessage({
        role: response.message_type === 'error' ? 'system' : 'assistant',
        content: response.message,
        sectionContent: response.section_content,
        sectionType: response.section_type,
        reviewResults: response.review_results,
        actions: response.actions,
        metadata: response.metadata,
      });

      return response;
    } catch (err) {
      addMessage({
        role: 'system',
        content: `Error: ${err instanceof Error ? err.message : 'Unknown error'}`,
      });
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  return {
    messages,
    loading,
    sendMessage,
    addMessage,
    clearMessages,
  };
}
