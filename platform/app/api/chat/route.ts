import { NextResponse } from "next/server";

export async function POST(request: Request) {
  let agentType = "billing_dispute";

  try {
    const body = await request.json();
    agentType = body.agent_type || "billing_dispute";

    // Attempt live connection to backend server
    const res = await fetch("http://localhost:8000/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (res.ok) {
      const data = await res.json();
      return NextResponse.json(data);
    }
  } catch (error) {
    // Fallback to offline mock response
  }

  if (agentType === "billing_dispute") {
    return NextResponse.json({
      reply: "I have retrieved your tariff policy document (Rule 402) and initialized Tree of Thoughts estimation for unrecorded usage. A proposed credit of $35,000.00 has been calculated and sent for admin review."
    });
  }

  return NextResponse.json({
    reply: "Smart Grid Anomaly Agent active. Diagnostic parameters indicate healthy phase balance on factory sub-meter FAC-88."
  });
}