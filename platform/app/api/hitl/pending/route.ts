import { NextResponse } from "next/server";

export async function GET() {
  try {
    // Attempt real connection to FastAPI backend
    const res = await fetch("http://localhost:8000/api/hitl/pending", { cache: "no-store" });
    if (res.ok) {
      return NextResponse.json(await res.json());
    }
  } catch (error) {
    // Fallback to mock data when Python backend is offline
  }

  return NextResponse.json({
    tasks: [
      {
        thread_id: "thread_abc123_billing",
        dispute_id: "DSP-1001",
        customer_name: "Sarah Jenkins",
        requested_credit: 50000.0,
        calculated_estimate: 35000.0,
        status: "PAUSED_HITL",
        created_at: "2026-08-21T14:30:00Z"
      },
      {
        thread_id: "thread_xyz789_meter",
        dispute_id: "DSP-1002",
        customer_name: "Alex Rivera",
        requested_credit: 1200.0,
        calculated_estimate: 850.0,
        status: "PAUSED_HITL",
        created_at: "2026-08-21T15:10:00Z"
      }
    ]
  });
}