import { NextResponse } from 'next/server';

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const response = await fetch('http://127.0.0.1:8000/api/lats/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        thread_id: body.thread_id || `lats_ui_${Date.now()}`,
        available_mw: parseFloat(body.available_mw) || 35.0,
        failed_substations: body.failed_substations || ["Substation_Beta"]
      }),
    });

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}