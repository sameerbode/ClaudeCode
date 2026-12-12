export default async function handler(req, res) {
  if (req.method !== "POST") {
    return res.status(405).json({ error: "Method not allowed" });
  }

  try {
    const response = await fetch(process.env.TURSO_URL + "/v2/pipeline", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + process.env.TURSO_TOKEN,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(req.body)
    });
    const data = await response.json();
    res.status(response.status).json(data);
  } catch (err) {
    console.error("Turso proxy error:", err);
    res.status(500).json({ error: "Database request failed" });
  }
}
