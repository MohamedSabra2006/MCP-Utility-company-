'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';

export default function HITLAdminPage() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  const fetchPending = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/admin/hitl/pending');
      const data = await res.json();
      setTasks(data);
    } catch (err) {
      console.error('Failed to fetch pending HITL tasks', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPending();
  }, []);

  const handleAction = async (threadId: string, action: 'approve' | 'reject') => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/admin/hitl/resume', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          thread_id: threadId,
          action: action,
          notes: `Operator selected ${action.toUpperCase()}`,
        }),
      });

      if (res.ok) {
        // Immediately remove the card from the UI list
        setTasks((prev) => prev.filter((t) => t.thread_id !== threadId));
      }
    } catch (err) {
      console.error('Action failed', err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 flex flex-col items-center">
      <div className="max-w-5xl w-full">
        <Link href="/" className="text-sm font-semibold text-blue-400 hover:underline mb-6 inline-block">
          &larr; Back to Hub
        </Link>
        <header className="mb-8">
          <h1 className="text-3xl font-extrabold text-amber-400">Admin HITL Approvals</h1>
          <p className="mt-2 text-sm text-slate-400">
            Review and sign-off on paused agent decisions for high-value disputes and safety interrupts.
          </p>
        </header>

        {loading ? (
          <p className="text-slate-400">Loading pending requests...</p>
        ) : tasks.length === 0 ? (
          <div className="p-8 bg-slate-900 border border-slate-800 rounded-xl text-center text-slate-400">
            ✅ No pending human-in-the-loop approvals in queue.
          </div>
        ) : (
          <div className="space-y-4">
            {tasks.map((task) => (
              <div key={task.thread_id} className="p-6 bg-slate-900 border border-slate-800 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-1 bg-amber-500/20 text-amber-400 text-xs font-bold rounded">
                      PENDING REVIEW
                    </span>
                    <span className="text-sm text-slate-400 font-mono">Account: {task.account_id}</span>
                  </div>
                  <p className="mt-2 text-slate-200 font-medium">{task.reason}</p>
                  <p className="text-sm text-slate-400 mt-1">
                    Disputed: <span className="text-red-400">${task.dispute_amount}</span> | Proposed Adjustment: <span className="text-emerald-400">${task.proposed_adjustment}</span>
                  </p>
                </div>
                <div className="flex gap-3">
                  <button
                    onClick={() => handleAction(task.thread_id, 'approve')}
                    className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm rounded-lg transition"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => handleAction(task.thread_id, 'reject')}
                    className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white font-bold text-sm rounded-lg transition"
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}