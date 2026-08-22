'use client';

import React, { useState } from 'react';
import Link from 'next/link';

export default function PlannerPage() {
  const [availableMw, setAvailableMw] = useState<number>(35.0);
  const [substation, setSubstation] = useState<string>('Substation_Beta');
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<any>(null);

  const runPlanner = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setResult(null);

    const facilityMap: Record<string, { id: string; name: string; priority: number }> = {
      Substation_Beta: { id: 'HOSP_01', name: 'General Hospital', priority: 1 },
      Substation_Gamma: { id: 'IND_01', name: 'Industrial Water Plant', priority: 2 },
      Substation_Alpha: { id: 'COMM_01', name: 'Commercial Center', priority: 3 },
    };

    const targetFacility = facilityMap[substation] || { id: 'HOSP_01', name: 'General Hospital', priority: 1 };

    try {
      const res = await fetch('http://127.0.0.1:8000/api/lats/plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          thread_id: `planner_ui_${Date.now()}`,
          available_mw: Number(availableMw),
          failed_substations: [substation],
          facility_id: targetFacility.id,
          facility_name: targetFacility.name,
          priority_level: targetFacility.priority,
        }),
      });

      const data = await res.json();
      setResult(data);
    } catch (err: any) {
      setResult({ error: err.message || 'Failed to connect to FastAPI backend' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 flex flex-col items-center">
      <div className="max-w-4xl w-full">
        <Link
          href="/"
          className="text-sm font-semibold text-blue-400 hover:underline mb-6 inline-block"
        >
          &larr; Back to Hub
        </Link>

        <header className="mb-8">
          <h1 className="text-3xl font-extrabold text-purple-400">
            Priority Power Restoration (LATS Planner)
          </h1>
          <p className="mt-2 text-sm text-slate-400">
            Language Agent Tree Search (LATS) optimization over grid topology to restore critical facilities.
          </p>
        </header>

        <form
          onSubmit={runPlanner}
          className="bg-slate-900 border border-slate-800 rounded-xl p-6 mb-8 shadow-lg"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-400 mb-2">
                Available Grid Capacity (MW)
              </label>
              <input
                type="number"
                step="0.1"
                value={availableMw}
                onChange={(e) => setAvailableMw(parseFloat(e.target.value))}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase text-slate-400 mb-2">
                Simulated Failed Substation
              </label>
              <select
                value={substation}
                onChange={(e) => setSubstation(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-purple-500"
              >
                <option value="Substation_Beta">Substation_Beta (General Hospital - Tier 1)</option>
                <option value="Substation_Gamma">Substation_Gamma (Industrial Water Plant - Tier 2)</option>
                <option value="Substation_Alpha">Substation_Alpha (Commercial Center - Tier 3)</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="mt-6 w-full py-3 bg-purple-600 hover:bg-purple-500 disabled:bg-purple-900/50 text-white font-bold rounded-lg transition-colors shadow-md"
          >
            {loading ? 'Executing Tree Search...' : 'Generate Optimal Rerouting Plan'}
          </button>
        </form>

        {result && (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">
            <h2 className="text-xl font-bold text-slate-100 mb-4 flex items-center gap-2">
              <span>⚡</span> Optimal Restoration Plan Result
            </h2>
            <pre className="bg-slate-950 p-4 rounded-lg text-xs text-purple-300 overflow-x-auto border border-slate-800">
              {JSON.stringify(result, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}