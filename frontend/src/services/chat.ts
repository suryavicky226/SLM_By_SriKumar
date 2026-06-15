import api from './api';
import { ChatCompletionRequest, ChatCompletionResponse, Conversation, Message } from '@/types';

export const chatService = {
  async sendMessage(request: ChatCompletionRequest): Promise<ChatCompletionResponse> {
    const response = await api.post<ChatCompletionResponse>('/api/v1/chat/completions', request);
    return response.data;
  },

  async getConversations(skip = 0, limit = 100): Promise<Conversation[]> {
    const response = await api.get<Conversation[]>('/api/v1/chat/conversations', {
      params: { skip, limit },
    });
    return response.data;
  },

  async getConversation(conversationId: string): Promise<Conversation> {
    const response = await api.get<Conversation>(`/api/v1/chat/conversations/${conversationId}`);
    return response.data;
  },

  async getConversationMessages(conversationId: string): Promise<Message[]> {
    const response = await api.get<Message[]>(`/api/v1/chat/conversations/${conversationId}/messages`);
    return response.data;
  },

  async deleteConversation(conversationId: string): Promise<void> {
    await api.delete(`/api/v1/chat/conversations/${conversationId}`);
  },
};
