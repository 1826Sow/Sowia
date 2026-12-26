import http from "node:http";
import crypto from "node:crypto";

const PORT = Number(process.env.PORT || 10000);
const API_KEY = process.env.PADDLE_API_KEY;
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

async function inspectPermissions() {
  const response = await fetch(BASE, { headers: { Authorization: `Bearer ${API_KEY}` } });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    return { ok: false, http_status: response.status, error: payload?.error?.detail || "Paddle API root request failed", request_id: payload?.meta?.request_id || null };
  }
  const candidates = [payload?.data?.caller, payload?.caller, payload?.meta?.caller, payload?.data];
  const caller = candidates.find(value => value && Array.isArray(value.permissions)) || null;
  return {
    ok: true,
    environment: payload?.data?.api?.environment || null,
    auth_method: caller?.auth_type || null,
    account_id: caller?.account?.id || null,
    permissions: caller?.permissions || null,
    response_keys: Object.keys(payload || {}),
    data_keys: Object.keys(payload?.data || {}),
    caller_keys: Object.keys(caller || {}),
    request_id: payload?.meta?.request_id || null
  };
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
  const rawPath = new URL(req.url, "http://localhost").pathname;
  const pathname = rawPath.length > 1 && rawPath.endsWith("/") ? rawPath.slice(0, -1) : rawPath;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  if (req.method === "GET" && (pathname === "/" || pathname === "/index.html")) {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(`<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SOW IA · Paddle Sandbox</title><body style="font:16px system-ui;max-width:620px;margin:50px auto;padding:20px"><h1>SOW IA · Catalogue Sandbox</h1><p>Cette page déclenche uniquement la création des 3 produits et de leurs 6 tarifs dans Paddle Sandbox.</p><label>Colle ici la même clé API Sandbox que tu as enregistrée dans Render :</label><p><input id="key" type="password" autocomplete="off" style="box-sizing:border-box;width:100%;padding:12px;margin:10px 0"></p><button id="go" style="padding:12px 18px">Créer le catalogue Sandbox</button><pre id="out" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><script>document.getElementById("go").onclick=async()=>{const key=document.getElementById("key").value;if(!key)return;const b=document.getElementById("go"),o=document.getElementById("out");b.disabled=true;o.textContent="Création en cours…";try{const r=await fetch("/provision",{method:"POST",headers:{"x-setup-token":key}});const t=await r.text();o.textContent=t; if(!r.ok)b.disabled=false;else document.getElementById("key").value=""}catch(e){o.textContent=String(e);b.disabled=false}};</script></body></html>`);
  }
  if (req.method === "GET" && pathname === "/healthz") {
    res.writeHead(200); return res.end(JSON.stringify({ ok: true, service: "sowia-paddle-sandbox-catalog" }));
  }
  if (req.method === "GET" && pathname === "/diagnose") {
    if (!API_KEY) { res.writeHead(503); return res.end(JSON.stringify({ ok: false, error: "PADDLE_API_KEY is not configured." })); }
    try {
      const result = await inspectPermissions();
      res.writeHead(result.ok ? 200 : 502);
      return res.end(JSON.stringify(result, null, 2));
    } catch (error) {
      res.writeHead(502); return res.end(JSON.stringify({ ok: false, error: "Unable to contact Paddle API root." }));
    }
  }
  if (req.method === "POST" && pathname === "/provision") {
    if (!API_KEY) { res.writeHead(503); return res.end(JSON.stringify({ error: "PADDLE_API_KEY is not configured." })); }
    const supplied = req.headers["x-setup-token"] || "";
    const a = Buffer.from(String(supplied));
    const b = Buffer.from(String(API_KEY));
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

server.listen(PORT, "0.0.0.0", () => {\n  console.log(`SOW IA Paddle Sandbox service listening on ${PORT}`);\n  if (API_KEY) inspectPermissions().then(result => {\n    const safe = { ok: result.ok, http_status: result.http_status || null, environment: result.environment || null, auth_method: result.auth_method || null, account_id: result.account_id || null, permissions: result.permissions || null, request_id: result.request_id || null, error: result.error || null };\n    console.log("PADDLE_SANDBOX_PERMISSION_DIAGNOSTIC " + JSON.stringify(safe));\n  }).catch(() => console.log("PADDLE_SANDBOX_PERMISSION_DIAGNOSTIC failed"));\n});
