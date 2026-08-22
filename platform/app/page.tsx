import Link from 'next/link';

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-8 flex flex-col items-center">
      <header className="max-w-6xl w-full text-center my-10">
        <h1 className="text-4xl font-extrabold tracking-tight text-blue-400 sm:text-5xl">
          Utility Company Multi-Agent Hub
        </h1>
        <p className="mt-4 text-lg text-slate-400">
          Autonomous Grid Management, Fault Recovery, Tree-Search Optimization & HITL Disputes
        </p>
      </header>

      <div className="max-w-6xl w-full grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mt-6">
        {/* Card 1: Customer Chat Agent */}
        <Link
          href="/chat"
          className="p-6 bg-slate-900 border border-slate-800 rounded-xl hover:border-blue-500 transition-all flex flex-col justify-between group shadow-lg"
        >
          <div>
            <div className="w-10 h-10 rounded-lg bg-blue-500/20 text-blue-400 flex items-center justify-center font-bold text-xl mb-4">
              💬
            </div>
            <h2 className="text-xl font-bold text-slate-100 group-hover:text-blue-400 transition-colors">
              Customer Chat Agent
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Interactive billing dispute evaluation using LangGraph Tree-of-Thoughts to audit meter anomalies.
            </p>
          </div>
          <span className="mt-6 text-sm font-semibold text-blue-400 group-hover:translate-x-1 transition-transform inline-block">
            Launch Chat &rarr;
          </span>
        </Link>

        {/* Card 2: HITL Admin Dashboard */}
        <Link
          href="/admin/hitl"
          className="p-6 bg-slate-900 border border-slate-800 rounded-xl hover:border-amber-500 transition-all flex flex-col justify-between group shadow-lg"
        >
          <div>
            <div className="w-10 h-10 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center font-bold text-xl mb-4">
              🛡️
            </div>
            <h2 className="text-xl font-bold text-slate-100 group-hover:text-amber-400 transition-colors">
              Admin HITL Approvals
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Human-in-the-loop review portal for paused workflow states, high-value credits, and operator sign-offs.
            </p>
          </div>
          <span className="mt-6 text-sm font-semibold text-amber-400 group-hover:translate-x-1 transition-transform inline-block">
            View Pending Tasks &rarr;
          </span>
        </Link>

        {/* Card 3: Failure Tickets Ledger */}
        <Link
          href="/admin/tickets"
          className="p-6 bg-slate-900 border border-slate-800 rounded-xl hover:border-emerald-500 transition-all flex flex-col justify-between group shadow-lg"
        >
          <div>
            <div className="w-10 h-10 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-xl mb-4">
              🎫
            </div>
            <h2 className="text-xl font-bold text-slate-100 group-hover:text-emerald-400 transition-colors">
              Failure & Incident Tickets
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Real-time audit log of intercepted graph errors, checkpoint snapshots, and field crew escalations.
            </p>
          </div>
          <span className="mt-6 text-sm font-semibold text-emerald-400 group-hover:translate-x-1 transition-transform inline-block">
            Inspect Tickets &rarr;
          </span>
        </Link>

        {/* Card 4: Priority Power LATS Planner */}
        <Link
          href="/planner"
          className="p-6 bg-slate-900 border border-slate-800 rounded-xl hover:border-purple-500 transition-all flex flex-col justify-between group shadow-lg"
        >
          <div>
            <div className="w-10 h-10 rounded-lg bg-purple-500/20 text-purple-400 flex items-center justify-center font-bold text-xl mb-4">
              ⚡
            </div>
            <h2 className="text-xl font-bold text-slate-100 group-hover:text-purple-400 transition-colors">
              Priority Power Planner
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Language Agent Tree Search (LATS) dynamic load-shedding and critical facility rerouting.
            </p>
          </div>
          <span className="mt-6 text-sm font-semibold text-purple-400 group-hover:translate-x-1 transition-transform inline-block">
            Run Planner &rarr;
          </span>
        </Link>
      </div>

      <footer className="mt-16 text-center text-xs text-slate-500">
        MCP Utility Operations • Powered by LangGraph, FastAPI & Next.js
      </footer>
    </main>
  );
}