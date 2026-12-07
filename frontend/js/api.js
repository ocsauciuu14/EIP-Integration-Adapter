async function checkServiceHealth(url, badgeId, label) {
  const el = document.getElementById(badgeId);
  if (!el) return false;
  try {
    const res = await fetch(`${url}/health`);
    const data = await res.json();
    if (res.ok && data.status === "ok") {
      el.className = "pill ok";
      el.innerHTML = `<span class="dot"></span>${label}: Online`;
      return true;
    }
  } catch (e) {}
  el.className = "pill err";
  el.innerHTML = `<span class="dot"></span>${label}: Offline`;
  return false;
}

function refreshAllHealth() {
  checkServiceHealth(EIP_CONFIG.adapterUrl, "adapter-health", "Adapter (:8000)");
  checkServiceHealth(EIP_CONFIG.financeUrl, "finance-health", "Finance (:8001)");
}

async function sendAdapterMessage(source, contentType, rawBody) {
  const start = performance.now();
  const res = await fetch(`${EIP_CONFIG.adapterUrl}/api/messages/${source}`, {
    method: "POST",
    headers: { "Content-Type": contentType },
    body: rawBody
  });
  const durationMs = Math.round(performance.now() - start);
  let data = null;
  const text = await res.text();
  try {
    data = JSON.parse(text);
  } catch (e) {
    data = { raw_response: text };
  }
  return { httpStatus: res.status, durationMs, data };
}

async function fetchFinanceTransactions() {
  const res = await fetch(`${EIP_CONFIG.financeUrl}/api/finance/transactions`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return await res.json();
}

async function postFinanceTransaction(financePayload) {
  const res = await fetch(`${EIP_CONFIG.financeUrl}/api/finance/transactions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(financePayload)
  });
  const data = await res.json();
  return { httpStatus: res.status, data };
}

function formatVND(amount) {
  return Number(amount || 0).toLocaleString("vi-VN") + " VND";
}

document.addEventListener("DOMContentLoaded", refreshAllHealth);
