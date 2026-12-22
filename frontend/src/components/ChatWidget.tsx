import React, { useState } from 'react';
import { MessageSquare, Send, X, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import type { Language } from '../utils/i18n';

interface ChatWidgetProps {
  language: Language;
}

interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  source?: string;
}

export const ChatWidget: React.FC<ChatWidgetProps> = ({ language }) => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      text:
        language === 'ja'
          ? 'CostGuard-X アシスタントでございます。コスト急増の原因や削減案についてご質問ください。'
          : 'Ask CostGuard-X anything about your AWS spend, anomalies, or savings (e.g., "Why did cost increase last week?").',
      source: 'Grounded FinOps Engine'
    }
  ]);

  const handleSend = async (textOverride?: string) => {
    const question = (textOverride ?? input).trim();
    if (!question || loading) return;
    if (!textOverride) setInput('');

    setMessages((prev) => [...prev, { role: 'user', text: question }]);
    setLoading(true);
    try {
      const res = await api.sendChat(question, language);
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: res.answer, source: res.source }
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: 'Unable to reach FinOps chat engine right now.' }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-40">
      {!open ? (
        <button
          onClick={() => setOpen(true)}
          className="flex items-center space-x-2 bg-[#0A66C2] hover:bg-[#084e96] text-white px-4 py-3 rounded-full shadow-lg text-xs font-bold transition"
        >
          <MessageSquare className="h-4 w-4" />
          <span>{language === 'ja' ? 'CostGuard-X に質問' : 'Ask CostGuard-X'}</span>
        </button>
      ) : (
        <div className="w-80 sm:w-96 bg-white border border-slate-200 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[480px]">
          <div className="bg-[#0A66C2] text-white px-4 py-3 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Sparkles className="h-4 w-4" />
              <div>
                <div className="text-xs font-bold">CostGuard-X AI Assistant</div>
                <div className="text-[10px] text-blue-100">Grounded JSON • EN / 日本語</div>
              </div>
            </div>
            <button onClick={() => setOpen(false)} className="text-blue-100 hover:text-white">
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="p-3 space-y-2.5 overflow-y-auto flex-1 bg-slate-50 min-h-[220px]">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-[85%] rounded-xl px-3 py-2 text-xs leading-relaxed ${
                    m.role === 'user'
                      ? 'bg-[#0A66C2] text-white'
                      : 'bg-white border border-slate-200 text-slate-800 shadow-2xs'
                  }`}
                >
                  <p>{m.text}</p>
                  {m.source && <p className="text-[9px] text-slate-400 mt-1">{m.source}</p>}
                </div>
              </div>
            ))}
            {loading && <div className="text-[11px] text-slate-500 animate-pulse">Analyzing grounded FinOps data...</div>}
          </div>

          <div className="px-3 py-1.5 bg-white border-t border-slate-100 flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => handleSend('Why did cost increase last week?')}
              className="text-[10px] bg-blue-50 text-[#0A66C2] px-2 py-1 rounded-md hover:bg-blue-100 font-semibold"
            >
              Why did cost increase last week?
            </button>
            <button
              type="button"
              onClick={() => handleSend('先週コストが増えた理由は？')}
              className="text-[10px] bg-emerald-50 text-emerald-700 px-2 py-1 rounded-md hover:bg-emerald-100 font-semibold"
            >
              先週コストが増えた理由は？
            </button>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="p-2.5 bg-white border-t border-slate-200 flex items-center space-x-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={language === 'ja' ? '質問を入力...' : 'Ask about costs, savings...'}
              className="flex-1 text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:border-[#0A66C2]"
            />
            <button
              type="submit"
              disabled={loading}
              className="bg-[#0A66C2] hover:bg-[#084e96] text-white p-2 rounded-lg disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
