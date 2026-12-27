import http from "node:http";
import crypto from "node:crypto";

const PORT = Number(process.env.PORT || 10000);
const API_KEY = process.env.PADDLE_API_KEY;
const BASE = process.env.PADDLE_API_BASE_URL || "https://api.paddle.com";
const ENVIRONMENT = BASE.includes("sandbox-api.paddle.com") ? "sandbox" : "live";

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
  const generatedPriceIds = {};
  const existingProducts = await paddle("/products?per_page=100");
  const productRows = Array.isArray(existingProducts) ? existingProducts : [];
  for (const plan of plans) {
    const productName = `SOW IA ${plan.name}`;
    let product = productRows.find(item => item.name === productName);
    if (!product) {
      product = await paddle("/products", "POST", {
        name: productName,
        description: `SOW IA subscription plan — ${plan.name}`,
        tax_category: "saas"
      }, `sowia-${ENVIRONMENT}-product-${plan.name.toLowerCase()}-v1`);
      productRows.push(product);
    }

    const existingPricesResponse = await paddle("/prices?product_id=" + encodeURIComponent(product.id) + "&per_page=100");
    const existingPrices = Array.isArray(existingPricesResponse) ? existingPricesResponse : [];
    const prices = [];
    generatedPriceIds[plan.name.toLowerCase()] = {};
    for (const cycle of ["Monthly", "Yearly"]) {
      const monthly = cycle === "Monthly";
      const priceName = `${cycle} — ${plan.name}`;
      let price = existingPrices.find(item => item.name === priceName);
      const expectedAmount = monthly ? plan.usdMonthly : plan.usdYearly;
      const expectedInterval = monthly ? "month" : "year";
      if (price && (
        String(price.unit_price?.amount) !== expectedAmount ||
        price.unit_price?.currency_code !== "USD" ||
        price.billing_cycle?.interval !== expectedInterval ||
        Number(price.billing_cycle?.frequency) !== 1 ||
        price.trial_period?.interval !== "day" ||
        Number(price.trial_period?.frequency) !== 7
      )) {
        throw new Error(`Existing Live price configuration mismatch for ${priceName}; refusing to enable checkout.`);
      }
      if (!price) {
        const overrides = [
          { country_codes: ["GB"], unit_price: { amount: monthly ? plan.gbpMonthly : plan.gbpYearly, currency_code: "GBP" } },
          { country_codes: ["IE"], unit_price: { amount: monthly ? plan.eurMonthly : plan.eurYearly, currency_code: "EUR" } },
          { country_codes: ["AU"], unit_price: { amount: monthly ? plan.audMonthly : plan.audYearly, currency_code: "AUD" } }
        ];
        price = await paddle("/prices", "POST", {
          product_id: product.id,
          description: `${plan.name} — ${cycle.toLowerCase()} subscription; 7-day free trial`,
          name: priceName,
          billing_cycle: { interval: monthly ? "month" : "year", frequency: 1 },
          trial_period: { interval: "day", frequency: 7, requires_payment_method: true },
          unit_price: { amount: monthly ? plan.usdMonthly : plan.usdYearly, currency_code: "USD" },
          unit_price_overrides: overrides,
          tax_mode: "account_setting"
        }, `sowia-${ENVIRONMENT}-price-${plan.name.toLowerCase()}-${cycle.toLowerCase()}-v1`);
        existingPrices.push(price);
      }
      generatedPriceIds[plan.name.toLowerCase()][cycle.toLowerCase()] = price.id;
      prices.push({ cycle, id: price.id, currency: price.unit_price?.currency_code, amount: price.unit_price?.amount });
    }
    output.push({ plan: plan.name, product_id: product.id, prices });
  }
  priceIds = generatedPriceIds;
  return output;
}



const SUPABASE_URL = String(process.env.SUPABASE_URL || "").replace(/\/+$/, "");
const SUPABASE_ANON_KEY = process.env.SUPABASE_ANON_KEY || "";
const SUPABASE_SERVICE_ROLE_KEY = process.env.SUPABASE_SERVICE_ROLE_KEY || "";
const PADDLE_WEBHOOK_SECRET = process.env.PADDLE_WEBHOOK_SECRET || "";
let priceIds = null;
try { priceIds = process.env.PADDLE_PRICE_IDS_JSON ? JSON.parse(process.env.PADDLE_PRICE_IDS_JSON) : null; } catch { priceIds = null; }
function readRequestBody(req, maxBytes = 32768) {
  return new Promise((resolve, reject) => {
    const chunks = []; let size = 0;
    req.on("data", chunk => { size += chunk.length; if (size > maxBytes) { reject(new Error("Request body too large.")); req.destroy(); return; } chunks.push(chunk); });
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}
function sendJson(res, status, payload) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" });
  res.end(JSON.stringify(payload));
}
async function authenticatedSupabaseUser(req) {
  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) throw new Error("Supabase authentication is not configured.");
  const match = String(req.headers.authorization || "").match(/^Bearer\s+([A-Za-z0-9._~-]+)$/i);
  if (!match) return null;
  const response = await fetch(SUPABASE_URL + "/auth/v1/user", { headers: { apikey: SUPABASE_ANON_KEY, Authorization: "Bearer " + match[1] } });
  if (!response.ok) return null;
  const user = await response.json().catch(() => null);
  return user && typeof user.id === "string" ? user : null;
}
function verifyPaddleSignature(rawBody, signatureHeader) {
  if (!PADDLE_WEBHOOK_SECRET || !signatureHeader) return false;
  const parts = {};
  for (const part of String(signatureHeader).split(";")) {
    const index = part.indexOf("=");
    if (index > 0) parts[part.slice(0, index).trim()] = part.slice(index + 1).trim();
  }
  const timestamp = Number(parts.ts);
  if (!Number.isFinite(timestamp) || Math.abs(Date.now() / 1000 - timestamp) > 300) return false;
  const expected = crypto.createHmac("sha256", PADDLE_WEBHOOK_SECRET).update(parts.ts + ":" + rawBody, "utf8").digest("hex");
  return String(parts.h1 || "").split(",").some(candidate => {
    const left = Buffer.from(expected, "hex"), right = Buffer.from(candidate.trim(), "hex");
    return left.length === right.length && crypto.timingSafeEqual(left, right);
  });
}
async function supabaseAdmin(path, method = "GET", body, prefer) {
  if (!SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) throw new Error("Supabase server storage is not configured.");
  const headers = { apikey: SUPABASE_SERVICE_ROLE_KEY, "Content-Type": "application/json" };
  // Supabase sb_secret_* keys are API keys, not JWTs: send them only as apikey.
  // Keep the Authorization bearer header for legacy service_role JWT keys.
  if (!SUPABASE_SERVICE_ROLE_KEY.startsWith("sb_secret_")) {
    headers.Authorization = "Bearer " + SUPABASE_SERVICE_ROLE_KEY;
  }
  if (prefer) headers.Prefer = prefer;
  const response = await fetch(SUPABASE_URL + "/rest/v1/" + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const content = await response.text();
  if (!response.ok) throw new Error("Supabase storage HTTP " + response.status);
  return content ? JSON.parse(content) : null;
}
async function processPaddleWebhook(event) {
  const eventId = String(event?.event_id || ""), eventType = String(event?.event_type || "");
  const occurredAt = Date.parse(event?.occurred_at);
  if (!/^evt_[a-z0-9]{26}$/.test(eventId) || !eventType || !Number.isFinite(occurredAt)) throw new Error("Invalid Paddle event.");
  const inserted = await supabaseAdmin("sowia_paddle_webhook_events", "POST",
    { event_id: eventId, event_type: eventType, occurred_at: new Date(occurredAt).toISOString(), processing_status: "received" },
    "resolution=ignore-duplicates,return=representation");
  if (!Array.isArray(inserted) || inserted.length === 0) {
    const prior = await supabaseAdmin("sowia_paddle_webhook_events?select=processing_status&event_id=eq." + encodeURIComponent(eventId) + "&limit=1");
    const priorStatus = prior?.[0]?.processing_status;
    if (priorStatus === "processed" || priorStatus === "ignored") return { duplicate: true };
    await supabaseAdmin("sowia_paddle_webhook_events?event_id=eq." + encodeURIComponent(eventId), "PATCH",
      { processing_status: "received", processed_at: null }, "return=minimal");
  }
  try {
    if (eventType.startsWith("subscription.")) {
      const data = event.data || {}, subscriptionId = String(data.id || "");
      if (!/^sub_[a-z0-9]{26}$/.test(subscriptionId)) throw new Error("Invalid subscription identifier.");
      const existing = await supabaseAdmin("sowia_paddle_subscriptions?select=user_id,last_event_occurred_at&paddle_subscription_id=eq." + encodeURIComponent(subscriptionId) + "&limit=1");
      let userId = data.custom_data?.sowia_user_id || existing?.[0]?.user_id;
      if (existing?.[0]?.last_event_occurred_at && Date.parse(existing[0].last_event_occurred_at) >= occurredAt) {
        await supabaseAdmin("sowia_paddle_webhook_events?event_id=eq." + encodeURIComponent(eventId), "PATCH",
          { processing_status: "processed", processed_at: new Date().toISOString() }, "return=minimal");
        return { duplicate: false, stale: true };
      }
      if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(String(userId || ""))) throw new Error("Subscription has no SOW IA account mapping.");
      const item = Array.isArray(data.items) ? data.items[0] : null, price = item?.price || {}, custom = data.custom_data || {};
      const rawAmount = price?.unit_price?.amount ?? null;
      const payload = {
        user_id: userId, paddle_subscription_id: subscriptionId, paddle_customer_id: data.customer_id || null,
        paddle_product_id: price.product_id || null, paddle_price_id: price.id || null,
        plan: String(custom.plan || "").toLowerCase() || null, billing_cycle: String(custom.billing_cycle || "").toLowerCase() || null,
        status: String(data.status || (eventType === "subscription.canceled" ? "canceled" : "")).toLowerCase(),
        currency: price?.unit_price?.currency_code || null,
        amount: rawAmount === null ? null : (Number(rawAmount) / 100).toFixed(2),
        next_billed_at: data.next_billed_at || null,
        current_period_ends_at: data.current_billing_period?.ends_at || null,
        last_event_occurred_at: new Date(occurredAt).toISOString(),
        updated_at: new Date().toISOString()
      };
      await supabaseAdmin("sowia_paddle_subscriptions?on_conflict=paddle_subscription_id", "POST", payload, "resolution=merge-duplicates,return=minimal");
    }
    const status = eventType.startsWith("subscription.") ? "processed" : "ignored";
    await supabaseAdmin("sowia_paddle_webhook_events?event_id=eq." + encodeURIComponent(eventId), "PATCH",
      { processing_status: status, processed_at: new Date().toISOString() }, "return=minimal");
    return { duplicate: false };
  } catch (error) {
    await supabaseAdmin("sowia_paddle_webhook_events?event_id=eq." + encodeURIComponent(eventId), "PATCH", { processing_status: "failed" }, "return=minimal").catch(() => {});
    throw error;
  }
}

const server = http.createServer(async (req, res) => {
  const rawPath = new URL(req.url, "http://localhost").pathname;
  const pathname = rawPath.length > 1 && rawPath.endsWith("/") ? rawPath.slice(0, -1) : rawPath;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  if (req.method === "GET" && (pathname === "/" || pathname === "/index.html")) {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(`<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SOW IA · Paddle Live</title><body style="font:16px system-ui;max-width:620px;margin:50px auto;padding:20px"><h1>SOW IA · Catalogue Paddle</h1><p>Cette page déclenche la création des 3 produits et de leurs 6 tarifs dans l’environnement configuré.</p><label>Colle ici la même clé API Sandbox que tu as enregistrée dans Render :</label><p><input id="key" type="password" autocomplete="off" style="box-sizing:border-box;width:100%;padding:12px;margin:10px 0"></p><button id="go" style="padding:12px 18px">Créer le catalogue Sandbox</button><pre id="out" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><script>document.getElementById("go").onclick=async()=>{const key=document.getElementById("key").value;if(!key)return;const b=document.getElementById("go"),o=document.getElementById("out");b.disabled=true;o.textContent="Création en cours…";try{const r=await fetch("/provision",{method:"POST",headers:{"x-setup-token":key}});const t=await r.text();o.textContent=t; if(!r.ok)b.disabled=false;else document.getElementById("key").value=""}catch(e){o.textContent=String(e);b.disabled=false}};</script></body></html>`);
  }

  if (req.method === "GET" && pathname === "/healthz") {
    res.writeHead(200); return res.end(JSON.stringify({
      ok: true, service: "sowia-paddle-" + ENVIRONMENT,
      checkout_ready: Boolean(API_KEY && SUPABASE_URL && SUPABASE_ANON_KEY && SUPABASE_SERVICE_ROLE_KEY && priceIds),
      webhook_ready: Boolean(PADDLE_WEBHOOK_SECRET && SUPABASE_URL && SUPABASE_SERVICE_ROLE_KEY),
      environment: ENVIRONMENT
    }));
  }
  if (req.method === "POST" && pathname === "/checkout") {
    if (!API_KEY || !SUPABASE_URL || !SUPABASE_ANON_KEY || !SUPABASE_SERVICE_ROLE_KEY) return sendJson(res, 503, { ok: false, error: "Sandbox checkout is not configured." });
    try {
      const user = await authenticatedSupabaseUser(req);
      if (!user) return sendJson(res, 401, { ok: false, error: "Authentication required." });
      const raw = await readRequestBody(req, 8192), input = JSON.parse(raw || "{}");
      const plan = String(input.plan || "").toLowerCase(), cycle = String(input.billing_cycle || "").toLowerCase();
      if (!priceIds || !Object.hasOwn(priceIds, plan) || !["monthly", "yearly"].includes(cycle) || !priceIds[plan]?.[cycle]) return sendJson(res, 400, { ok: false, error: "Invalid plan or billing cycle." });
      const userFilter = encodeURIComponent(user.id);
      const [oneTimeEntitlements, paypalSubscriptions, paddleSubscriptions] = await Promise.all([
        supabaseAdmin("sowia_entitlements?select=user_id&user_id=eq." + userFilter + "&plan=eq.premium&provider=eq.paypal&status=eq.active&paypal_access_blocked=eq.false&limit=1"),
        supabaseAdmin("sowia_subscriptions?select=user_id&user_id=eq." + userFilter + "&provider=eq.paypal&status=eq.active&limit=1"),
        supabaseAdmin("sowia_paddle_subscriptions?select=user_id&user_id=eq." + userFilter + "&status=in.(active,trialing)&limit=1")
      ]);
      if ([oneTimeEntitlements, paypalSubscriptions, paddleSubscriptions].some(rows => Array.isArray(rows) && rows.length > 0)) {
        return sendJson(res, 409, { ok: false, error: "An active SOW IA Premium entitlement or subscription already exists." });
      }
      const transaction = await paddle("/transactions", "POST", {
        items: [{ price_id: priceIds[plan][cycle], quantity: 1 }],
        collection_mode: "automatic",
        custom_data: { sowia_user_id: user.id, plan, billing_cycle: cycle, integration: "sowia-paddle-" + ENVIRONMENT }
      }, "sowia-" + user.id + "-" + plan + "-" + cycle + "-" + crypto.randomUUID());
      const checkoutUrl = transaction?.checkout?.url;
      if (typeof checkoutUrl !== "string" || !checkoutUrl.startsWith("https://")) return sendJson(res, 502, { ok: false, error: "Paddle did not return a secure checkout URL." });
      return sendJson(res, 200, { ok: true, environment: "sandbox", transaction_id: transaction.id, checkout_url: checkoutUrl });
    } catch (error) {
      console.error("PADDLE_SANDBOX_CHECKOUT_ERROR", error?.message || "unknown");
      return sendJson(res, 502, { ok: false, error: "Unable to prepare Sandbox checkout." });
    }
  }
  if (req.method === "POST" && pathname === "/webhooks/paddle") {
    if (!PADDLE_WEBHOOK_SECRET || !SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) return sendJson(res, 503, { ok: false, error: "Webhook processing is not configured." });
    try {
      const raw = await readRequestBody(req, 262144);
      if (!verifyPaddleSignature(raw, req.headers["paddle-signature"])) return sendJson(res, 401, { ok: false, error: "Invalid Paddle signature." });
      const result = await processPaddleWebhook(JSON.parse(raw));
      return sendJson(res, 200, { ok: true, ...result });
    } catch (error) {
      console.error("PADDLE_SANDBOX_WEBHOOK_ERROR", error?.message || "unknown");
      return sendJson(res, 500, { ok: false, error: "Webhook processing failed; Paddle may retry." });
    }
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

server.listen(PORT, "0.0.0.0", () => {
  console.log(`SOW IA Paddle ${ENVIRONMENT} service listening on ${PORT}`);
  if (!priceIds && ENVIRONMENT === "live" && process.env.PADDLE_AUTO_PROVISION_CATALOG === "true" && API_KEY) {
    createCatalog().then(catalog => console.log("PADDLE_LIVE_CATALOG_READY " + JSON.stringify(catalog)))
      .catch(error => console.error("PADDLE_LIVE_CATALOG_PROVISION_FAILED", error?.message || "unknown"));
  }
  if (API_KEY) inspectPermissions().then(result => {
    const safe = { ok: result.ok, http_status: result.http_status || null, environment: result.environment || null, auth_method: result.auth_method || null, account_id: result.account_id || null, permissions: result.permissions || null, request_id: result.request_id || null, error: result.error || null };
    console.log("PADDLE_SANDBOX_PERMISSION_DIAGNOSTIC " + JSON.stringify(safe));
  }).catch(() => console.log("PADDLE_SANDBOX_PERMISSION_DIAGNOSTIC failed"));
});
