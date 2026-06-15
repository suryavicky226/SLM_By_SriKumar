export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  citations?: Citation[];
}

export interface Citation {
  title: string;
  year: number;
  case_id: string;
  score: number;
}

export interface Conversation {
  id: string;
  user_id: string;
  title?: string;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  user_id: string;
  title: string;
  filename: string;
  file_path: string;
  file_size?: number;
  mime_type?: string;
  document_type?: string;
  page_count?: number;
  status: string;
  indexed_at?: string;
  created_at: string;
  updated_at: string;
}

export interface SearchResult {
  chunk_id: string;
  document_id: string;
  content: string;
  score: number;
  metadata?: Record<string, any>;
}

export interface ChatCompletionRequest {
  conversation_id?: string;
  message: string;
  context_documents?: string[];
  stream?: boolean;
}

export interface ChatCompletionResponse {
  choices: any;
  message_id: string;
  conversation_id: string;
  content: string;
  citations?: Citation[];
  model_used: string;
}
