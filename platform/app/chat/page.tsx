'use client';

import React, { useState } from 'react';
import Link from 'next/link';

interface Message {
  sender: 'user' | 'agent';
  text: string;
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    { sender: 'agent', text: 'Hello! I am your Utility Account Assistant. How can I help you today?' },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMsg = input.trim();
    setMessages((prev) => [...prev, { sender: 'user', text: userMsg }]);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch('http://127.0.0.1:8000/api/chat/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: userMsg,
          account_id: 'FAC-8842',
          thread_id: `chat_${Date.now()}`,
        }),
      });

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { sender: 'agent', text: data.reply || 'Request processed.' },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { sender: 'agent', text: 'Error connecting to the backend service.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 flex flex-col items-center">
      <div className="max-w-3xl w-full flex flex-col h-[85vh]">
        <Link href="/" className="text-sm font-semibold text-blue-400 hover:underline mb-4 inline-block">
          &larr; Back to Hub
        </Link>
        <header className="mb-4">
          <h1 className="text-3xl font-extrabold text-blue-400">Customer Chat Agent</h1>
          <p className="text-xs text-slate-400">LangGraph Tree-of-Thoughts Billing Dispute Resolver</p>
        </header>

        <div className="flex-1 bg-slate-900 border border-slate-800 rounded-xl p-4 overflow-y-auto space-y-4">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-md p-3 rounded-xl text-sm ${
                  m.sender === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-slate-800 text-slate-200 border border-slate-700'
                }`}
              >
                {m.text}
              </div>
            </div>
          ))}
          {loading && <div className="text-xs text-slate-500 italic">Agent evaluating Tree of Thoughts...</div>}
        </div>

        <form onSubmit={sendMessage} className="mt-4 flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type your billing inquiry or dispute..."
            className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-sm text-white focus:outline-none focus:border-blue-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-500 font-bold text-sm text-white rounded-lg transition"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}