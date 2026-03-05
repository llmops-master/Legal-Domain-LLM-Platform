/**
 * Chat interface for querying uploaded documents.
 * Supports streaming responses and displays citations.
 */

import { useState, useRef, useEffect } from 'react';
import { apiClient } from '@/lib/api';
import { CitationHighlighter } from './CitationHighlighter';
import { FeedbackForm } from './FeedbackForm';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  citations?: number[];
  sources?: any[];
  timestamp: Date;
}

export const ChatInterface = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedJurisdiction, setSelectedJurisdiction] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendQuery = async () => {
    if (!query.trim()) return;

    // Add user message
    const userMessage: Message = {
      id: `msg_${Date.now()}`,
      type: 'user',
      content: query,
      timestamp: new Date(),
    };
    setMessages([...messages, userMessage]);
    setQuery('');
    setLoading(true);

    try {
      const response = await apiClient.answerQuery(query, selectedJurisdiction, false);

      const assistantMessage: Message = {
        id: `msg_${Date.now()}_assistant`,
        type: 'assistant',
        content: response.answer,
        citations: response.citations,
        sources: response.cited_sources,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error: any) {
      const errorMessage: Message = {
        id: `msg_${Date.now()}_error`,
        type: 'assistant',
        content: `Error: ${error.message}`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-lg shadow">
      {/* Header */}
      <div className="border-b p-4">
        <h2 className="text-xl font-semibold mb-3">Legal Assistant Chat</h2>
        <div>
          <label className="block text-sm font-medium mb-1">Jurisdiction Filter (optional)</label>
          <select
            value={selectedJurisdiction}
            onChange={(e) => setSelectedJurisdiction(e.target.value)}
            className="w-full border rounded px-3 py-2 text-sm"
          >
            <option value="">All Jurisdictions</option>
            <option value="NY">New York</option>
            <option value="CA">California</option>
            <option value="TX">Texas</option>
          </select>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-8">
            <p>No messages yet. Upload a document and start asking questions!</p>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-md lg:max-w-2xl p-4 rounded-lg ${
                msg.type === 'user'
                  ? 'bg-blue-100 text-gray-900'
                  : 'bg-gray-100 text-gray-900'
              }`}
            >
              {msg.type === 'assistant' && msg.citations && msg.citations.length > 0 ? (
                <CitationHighlighter content={msg.content} citations={msg.citations} />
              ) : (
                <p className="text-sm">{msg.content}</p>
              )}

              {msg.type === 'assistant' && msg.sources && msg.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-300">
                  <p className="text-xs font-semibold text-gray-700 mb-2">Sources:</p>
                  {msg.sources.map((source, idx) => (
                    <div key={idx} className="text-xs text-gray-600 mb-2 p-2 bg-white rounded">
                      <p className="font-semibold">Chunk {idx + 1}</p>
                      <p className="line-clamp-2">{source.text}</p>
                      <p className="text-gray-500">Score: {source.score?.toFixed(2)}</p>
                    </div>
                  ))}
                </div>
              )}

              {msg.type === 'assistant' && (
                <FeedbackForm
                  messageId={msg.id}
                  onFeedbackSubmit={(rating, correction) => {
                    console.log(`Feedback for ${msg.id}: rating=${rating}, correction=${correction}`);
                  }}
                />
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t p-4">
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && !loading && handleSendQuery()}
            placeholder="Ask a question about your documents..."
            className="flex-1 border rounded px-3 py-2"
            disabled={loading}
          />
          <button
            onClick={handleSendQuery}
            disabled={loading || !query.trim()}
            className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 disabled:bg-gray-400"
          >
            {loading ? 'Thinking...' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  );
};
