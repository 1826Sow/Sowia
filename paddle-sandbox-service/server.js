import http from "node:http";
import crypto from "node:crypto";

const PORT = Number(process.env.PORT || 10000);
const API_KEY = process.env.PADDLE_API_KEY;
const RUN_TOKEN = process.env.PADDLE_SETUP_TOKEN;
const BASE = "https://sandbox-api.paddle.com";

const plans = [
  { name: "Starter", usdMonthly: "1000", usdYearly: "10000", gbpMonthly: "800", gbpYearly: "8000", eurMonthly: "900", eurYearly: "9000", audMonthly: "1500", audYearly: "15000" },
  { name: "Pro", usdMonthly: "4000", usdYearly: "40000", gbpMonthly: "3200", gbpYearly: "32000", eurMonthly: "3600", eurYearly: "36000", audMonthly: "6000", audYearly: "60000" },
  { name: "Advanced", usdMonthly: "12000", usdYearly: "120000", gbpMonthly: "9600", gbpYearly: "96000", eurMonthly: "10800", eurYearly: "108000", audMonthly: "18000", audYearly: "180000" }
];

async function paddle(path, method = "GET", body, key) {
  const headers = { Authorization: `Bearer ${API_KEY}`, "Content-Type": "application/json" };
  if (key) headers["Idempotency-Key"] = key;
  const response = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(`Paddle ${method} ${path}: HTTP ${response.status} ${JSON.stringify(payload)}`);
  return payload.data;
}

async function createCatalog() {
  const output = [];
  for (const plan of plans) {
    const product = await paddle("/products", "POST", {
      name: `SOW IA ${plan.name}`,
      description: `SOW IA subscription plan — ${plan.name}`,
      tax_category: "saas"
    }, `sowia-sandbox-product-${plan.name.toLowerCase()}-v1`);

    const prices = [];
    for (const cycle of ["Monthly", "Yearly"]) {
      const monthly = cycle === "Monthly";
      const amount = monthly ? plan.usdMonthly : plan.usdYearly;
      const overrides = [
        { country_codes: ["GB"], unit_price: { amount: monthly ? plan.gbpMonthly : plan.gbpYearly, currency_code: "GBP" } },
        { country_codes: ["IE"], unit_price: { amount: monthly ? plan.eurMonthly : plan.eurYearly, currency_code: "EUR" } },
        { country_codes: ["AU"], unit_price: { amount: monthly ? plan.audMonthly : plan.audYearly, currency_code: "AUD" } }
      ];
      const price = await paddle("/prices", "POST", {
        product_id: product.id,
        description: `${plan.name} — ${cycle.toLowerCase()} subscription; 7-day free trial`,
        name: `${cycle} — ${plan.name}`,
        billing_cycle: { interval: monthly ? "month" : "year", frequency: 1 },
        trial_period: { interval: "day", frequency: 7, requires_payment_method: true },
        unit_price: { amount, currency_code: "USD" },
        unit_price_overrides: overrides,
        tax_mode: "account_setting"
      }, `sowia-sandbox-price-${plan.name.toLowerCase()}-${cycle.toLowerCase()}-v1`);
      prices.push({ cycle, id: price.id, currency: price.unit_price?.currency_code, amount: price.unit_price?.amount });
    }
    output.push({ plan: plan.name, product_id: product.id, prices });
  }
  return output;
}

const server = http.createServer(async (req, res) => {
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  if (req.method === "GET" && req.url === "/healthz") {
    res.writeHead(200); return res.end(JSON.stringify({ ok: true, service: "sowia-paddle-sandbox-catalog" }));
  }
  if (req.method === "POST" && req.url === "/provision") {
    if (!API_KEY || !RUN_TOKEN) { res.writeHead(503); return res.end(JSON.stringify({ error: "Missing server configuration." })); }
    const supplied = req.headers["x-setup-token"] || "";
    const a = Buffer.from(String(supplied));
    const b = Buffer.from(String(RUN_TOKEN));
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
      res.writeHead(401); return res.end(JSON.stringify({ error: "Unauthorized." }));
    }
    try {
      const result = await createCatalog();
      res.writeHead(200); return res.end(JSON.stringify({ ok: true, environment: "sandbox", products: result }, null, 2));
    } catch (error) {
      res.writeHead(502); return res.end(JSON.stringify({ ok: false, error: error.message }));
    }
  }
  res.writeHead(404); res.end(JSON.stringify({ error: "Not found." }));
});

server.listen(PORT, "0.0.0.0", () => console.log(`SOW IA Paddle Sandbox service listening on ${PORT}`));
