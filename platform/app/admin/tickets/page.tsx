'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';

export default function TicketsPage() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  const fetchTickets = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/tickets');
      const data = await res.json();
      setTickets(data);
    } catch (err) {
      console.error('Failed to fetch tickets', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTickets();
  }, []);

  const handleResolve = async (ticketId: string) => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/tickets/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticket_id: ticketId, status: 'RESOLVED' }),
      });

      if (res.ok) {
        // Update state in UI to RESOLVED
        setTickets((prev) =>
          prev.map((t) => (t.ticket_id === ticketId ? { ...t, status: 'RESOLVED' } : t))
        );
      }
    } catch (err) {
      console.error('Resolve failed', err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 flex flex-col items-center">
      <div className="max-w-6xl w-full">
        <Link href="/" className="text-sm font-semibold text-blue-400 hover:underline mb-6 inline-block">
          &larr; Back to Hub
        </Link>
        <header className="mb-8">
          <h1 className="text-3xl font-extrabold text-emerald-400">Incident & Failure Tickets</h1>
          <p className="mt-2 text-sm text-slate-400">
            Real-time audit log of intercepted graph faults, retry milestones, and field crew actions.
          </p>
        </header>

        {loading ? (
          <p className="text-slate-400">Loading tickets...</p>
        ) : tickets.length === 0 ? (
          <div className="p-8 bg-slate-900 border border-slate-800 rounded-xl text-center text-slate-400">
            🎉 No incidents logged in the database.
          </div>
        ) : (
          <div className="overflow-x-auto bg-slate-900 border border-slate-800 rounded-xl shadow-lg">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-950 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-4">Ticket ID</th>
                  <th className="p-4">Substation</th>
                  <th className="p-4">Node Failure</th>
                  <th className="p-4">Retries</th>
                  <th className="p-4">Status</th>
                  <th className="p-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {tickets.map((t) => (
                  <tr key={t.ticket_id} className="hover:bg-slate-800/40">
                    <td className="p-4 font-mono text-xs">{t.ticket_id}</td>
                    <td className="p-4">{t.substation_id}</td>
                    <td className="p-4 font-mono text-xs text-red-400">{t.node_name}</td>
                    <td className="p-4">{t.retry_count}</td>
                    <td className="p-4">
                      <span
                        className={`px-2 py-1 text-xs font-bold rounded ${
                          t.status === 'RESOLVED'
                            ? 'bg-emerald-500/20 text-emerald-400'
                            : 'bg-red-500/20 text-red-400'
                        }`}
                      >
                        {t.status}
                      </span>
                    </td>
                    <td className="p-4 text-right">
                      {t.status !== 'RESOLVED' && (
                        <button
                          onClick={() => handleResolve(t.ticket_id)}
                          className="px-3 py-1 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-xs rounded transition"
                        >
                          Mark Resolved
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}