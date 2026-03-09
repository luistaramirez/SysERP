/* ─── State ─── */
const state = {
  baseUrl: "http://127.0.0.1:5000",
  lastPayrollRunId: "",
  lastReceiptId: "",
  currentUserId: "",
  currentCompanyId: "",
  currentBranchId: "",
};

/* ─── Utils ─── */
function formatJson(data) {
  return JSON.stringify(data, null, 2);
}

function parseDownloadName(contentDisposition, fallback) {
  if (!contentDisposition) return fallback;
  var starMatch = /filename\*=UTF-8''([^;]+)/i.exec(contentDisposition);
  if (starMatch) return decodeURIComponent(starMatch[1]);
  var simpleMatch = /filename="?([^";]+)"?/i.exec(contentDisposition);
  return simpleMatch ? simpleMatch[1] : fallback;
}

/* ─── API ─── */
function mergeHeaders(options) {
  var headers = new Headers(options.headers || {});
  if (state.currentUserId) headers.set("X-User-Id", state.currentUserId);
  if (state.currentCompanyId) headers.set("X-Company-Id", state.currentCompanyId);
  if (state.currentBranchId) headers.set("X-Branch-Id", state.currentBranchId);
  return headers;
}

function requestJson(path, options) {
  options = options || {};
  var url = state.baseUrl + path;
  return fetch(url, Object.assign({}, options, { headers: mergeHeaders(options) }))
    .then(function (response) {
      var contentType = response.headers.get("content-type") || "";
      var payloadPromise = contentType.indexOf("application/json") !== -1
        ? response.json()
        : response.text();
      return payloadPromise.then(function (payload) {
        if (!response.ok) {
          throw new Error(typeof payload === "string" ? payload : formatJson(payload));
        }
        return payload;
      });
    });
}

/* ══════════════════════════════════════
   Toast Notifications
══════════════════════════════════════ */
function showToast(message, type) {
  type = type || "info";
  var container = document.getElementById("toast-container");
  if (!container) return;

  var icons = {
    success: '<path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><path d="M22 4L12 14.01l-3-3"/>',
    error: '<circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6M9 9l6 6"/>',
    warning: '<path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><path d="M12 9v4M12 17h.01"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  };
  var colorMap = { success: "var(--success)", error: "var(--danger)", warning: "var(--warning)", info: "var(--info)" };
  var iconColor = colorMap[type] || colorMap.info;

  var toast = document.createElement("div");
  toast.className = "toast " + type;
  toast.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:' + iconColor + '">' +
    (icons[type] || icons.info) + '</svg><span>' + message + "</span>";

  container.appendChild(toast);

  var SHOW_MS = 3800;
  setTimeout(function () {
    toast.classList.add("toast-out");
    var onEnd = function () { if (toast.parentNode) toast.parentNode.removeChild(toast); };
    toast.addEventListener("animationend", onEnd);
    // Fallback for browsers without animationend
    setTimeout(onEnd, 350);
  }, SHOW_MS);
}

/* ══════════════════════════════════════
   Button Loading State
══════════════════════════════════════ */
function setButtonLoading(btn, loading) {
  if (!btn) return;
  if (loading) {
    btn.classList.add("loading");
    btn.dataset.originalText = btn.textContent;
    btn.textContent = "";
  } else {
    btn.classList.remove("loading");
    btn.textContent = btn.dataset.originalText || btn.textContent;
  }
}

/* ══════════════════════════════════════
   Login Screen
══════════════════════════════════════ */
function initLogin() {
  var screen = document.getElementById("login-screen");
  var form = document.getElementById("login-form");
  var btn = document.getElementById("login-submit-btn");
  if (!screen || !form) return;

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var userEl = document.getElementById("login-user");
    var passEl = document.getElementById("login-pass");
    var user = userEl ? userEl.value.trim() : "";
    var pass = passEl ? passEl.value : "";

    setButtonLoading(btn, true);

    setTimeout(function () {
      if (user && pass) {
        var displayName = user.charAt(0).toUpperCase() + user.slice(1);
        var avatarEl = document.getElementById("user-avatar");
        var nameEl = document.getElementById("user-display-name");
        if (avatarEl) avatarEl.textContent = user.charAt(0).toUpperCase();
        if (nameEl) nameEl.textContent = displayName;

        screen.style.transition = "opacity 0.4s ease";
        screen.style.opacity = "0";
        setTimeout(function () { screen.style.display = "none"; }, 400);

        showToast("Bienvenido, " + displayName, "success");
        initDashboard();
      } else {
        setButtonLoading(btn, false);
        showToast("Ingresa usuario y contraseña", "error");
      }
    }, 800);
  });
}

/* ══════════════════════════════════════
   Sidebar Toggle
══════════════════════════════════════ */
function initSidebar() {
  var sidebar = document.getElementById("sidebar");
  var mainContent = document.getElementById("main-content");
  var toggleBtn = document.getElementById("sidebar-toggle");
  if (!sidebar || !toggleBtn) return;

  toggleBtn.addEventListener("click", function () {
    sidebar.classList.toggle("collapsed");
    if (mainContent) mainContent.classList.toggle("expanded");
  });

  var userInfoBtn = document.getElementById("user-info-btn");
  if (userInfoBtn) {
    userInfoBtn.addEventListener("click", function () {
      var screen = document.getElementById("login-screen");
      if (screen) {
        screen.style.display = "flex";
        screen.style.opacity = "0";
        requestAnimationFrame(function () {
          screen.style.transition = "opacity 0.3s ease";
          screen.style.opacity = "1";
        });
        showToast("Sesión cerrada", "info");
      }
    });
  }
}

/* ══════════════════════════════════════
   Navigation
══════════════════════════════════════ */
function initNavigation() {
  var navItems = document.querySelectorAll(".nav-item");
  var sections = document.querySelectorAll(".section");
  var breadcrumb = document.getElementById("current-section");

  var sectionNames = {
    dashboard: "Dashboard",
    billing: "Facturación",
    ar: "Cobrar (AR)",
    ap: "Pagar (AP)",
    isupply: "Inventario",
    fa: "Activos Fijos",
    hr: "Nómina",
    fiscal: "Fiscal",
    reports: "Reportes",
    settings: "Configuración",
  };

  function navigateTo(sectionId) {
    navItems.forEach(function (n) { n.classList.remove("active"); });
    var activeNav = document.querySelector('.nav-item[data-section="' + sectionId + '"]');
    if (activeNav) activeNav.classList.add("active");

    sections.forEach(function (s) { s.classList.remove("active"); });
    var activeSection = document.getElementById(sectionId);
    if (activeSection) activeSection.classList.add("active");

    if (breadcrumb) breadcrumb.textContent = sectionNames[sectionId] || sectionId;
  }

  document.querySelectorAll(".quick-action").forEach(function (qa) {
    qa.addEventListener("click", function (e) {
      e.preventDefault();
      navigateTo(qa.dataset.section);
    });
  });

  navItems.forEach(function (item) {
    item.addEventListener("click", function (e) {
      e.preventDefault();
      navigateTo(item.dataset.section);
    });
  });

  var healthLink = document.getElementById("health-link");
  if (healthLink) {
    healthLink.addEventListener("click", function (e) {
      e.preventDefault();
      navigateTo("settings");
    });
  }
}

/* ══════════════════════════════════════
   Topbar Date
══════════════════════════════════════ */
function initTopbarDate() {
  var el = document.getElementById("topbar-date");
  var sub = document.getElementById("dashboard-date-sub");
  var now = new Date();
  var fmt = now.toLocaleDateString("es-DO", { weekday: "short", day: "numeric", month: "short" });
  if (el) el.textContent = fmt;
  if (sub) sub.textContent = "Resumen del " + fmt;
}

/* ══════════════════════════════════════
   KPI Counter Animation
══════════════════════════════════════ */
function animateCounter(el, target, prefix, duration) {
  prefix = prefix || "";
  duration = duration || 900;
  var startTime = null;
  var isFloat = String(target).indexOf(".") !== -1;
  var formatter;
  try { formatter = new Intl.NumberFormat("es-DO"); }
  catch (e) { formatter = { format: function (v) { return v.toString(); } }; }

  function frame(timestamp) {
    if (!startTime) startTime = timestamp;
    var elapsed = timestamp - startTime;
    var progress = Math.min(elapsed / duration, 1);
    // ease-out cubic
    var eased = 1 - Math.pow(1 - progress, 3);
    var value = eased * target;
    el.textContent = prefix + formatter.format(isFloat ? value.toFixed(2) : Math.floor(value));
    if (progress < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

/* ══════════════════════════════════════
   Sparkline Chart (Canvas API)
══════════════════════════════════════ */
function drawSparkline(canvasId, data, color) {
  var canvas = document.getElementById(canvasId);
  if (!canvas || !canvas.getContext) return;

  // Force layout flush to get real dimensions
  canvas.width = canvas.offsetWidth || 120;
  canvas.height = canvas.offsetHeight || 36;

  var ctx = canvas.getContext("2d");
  var w = canvas.width;
  var h = canvas.height;
  var min = Math.min.apply(null, data);
  var max = Math.max.apply(null, data);
  var range = max - min || 1;
  var pad = 4;
  var step = (w - pad * 2) / (data.length - 1);

  var points = data.map(function (v, i) {
    return {
      x: pad + i * step,
      y: h - pad - ((v - min) / range) * (h - pad * 2),
    };
  });

  // Fill gradient
  var grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, color + "30");
  grad.addColorStop(1, color + "00");

  ctx.beginPath();
  ctx.moveTo(points[0].x, h);
  ctx.lineTo(points[0].x, points[0].y);
  for (var i = 1; i < points.length; i++) ctx.lineTo(points[i].x, points[i].y);
  ctx.lineTo(points[points.length - 1].x, h);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  // Line stroke
  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);
  for (var j = 1; j < points.length; j++) ctx.lineTo(points[j].x, points[j].y);
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.stroke();
}

/* ══════════════════════════════════════
   Dashboard Init
══════════════════════════════════════ */
function initDashboard() {
  var kpis = [
    { id: "kpi-billing", target: 24, prefix: "" },
    { id: "kpi-ar", target: 45230, prefix: "$" },
    { id: "kpi-ap", target: 12450, prefix: "$" },
    { id: "kpi-inv", target: 1247, prefix: "" },
  ];

  kpis.forEach(function (kpi) {
    var el = document.getElementById(kpi.id);
    if (el) animateCounter(el, kpi.target, kpi.prefix);
  });

  // Draw sparklines after layout
  setTimeout(function () {
    drawSparkline("spark-billing", [8, 14, 11, 18, 20, 16, 24], "#00c47a");
    drawSparkline("spark-ar", [48000, 42000, 50000, 38000, 45000, 41000, 45230], "#3b82f6");
    drawSparkline("spark-ap", [12000, 11800, 12500, 12100, 11900, 12600, 12450], "#f59e0b");
    drawSparkline("spark-inv", [1200, 1215, 1208, 1230, 1225, 1240, 1247], "#10b981");
  }, 50);
}

/* ══════════════════════════════════════
   Forms Helper
══════════════════════════════════════ */
function getFormData(form) {
  var fd = new FormData(form);
  var obj = {};
  fd.forEach(function (value, key) { obj[key] = value; });
  return obj;
}

function bindForm(formId, endpoint, buildPayload, outputId, successMsg) {
  var form = document.getElementById(formId);
  if (!form) return;

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var btn = form.querySelector('button[type="submit"]');
    var output = document.getElementById(outputId);
    setButtonLoading(btn, true);

    var payload = buildPayload(getFormData(form));

    requestJson(endpoint, {
      method: "POST",
      body: JSON.stringify(payload),
      headers: { "Content-Type": "application/json" },
    })
      .then(function (data) {
        if (output) output.textContent = formatJson(data);
        showToast(successMsg, "success");
      })
      .catch(function (err) {
        if (output) output.textContent = "Error: " + err.message;
        showToast("Error: " + err.message, "error");
      })
      .finally(function () {
        setButtonLoading(btn, false);
      });
  });
}

/* ══════════════════════════════════════
   All Forms
══════════════════════════════════════ */
function initForms() {
  // API Config form
  var apiForm = document.getElementById("api-config-form");
  if (apiForm) {
    apiForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var urlEl = document.getElementById("settings-api-url");
      var uidEl = document.getElementById("active-user-id");
      var coEl = document.getElementById("active-company-id");
      var brEl = document.getElementById("active-branch-id");
      if (urlEl) state.baseUrl = urlEl.value || state.baseUrl;
      if (uidEl) state.currentUserId = uidEl.value || "";
      if (coEl) state.currentCompanyId = coEl.value || "";
      if (brEl) state.currentBranchId = brEl.value || "";
      var statusEl = document.getElementById("api-config-status");
      if (statusEl) { statusEl.textContent = "✓ Configuración guardada"; statusEl.className = "status-message success"; }
      showToast("Configuración guardada", "success");
    });
  }

  // Test API button
  var testApiBtn = document.getElementById("test-api-btn");
  if (testApiBtn) {
    testApiBtn.addEventListener("click", function () {
      var result = document.getElementById("api-status-result");
      setButtonLoading(testApiBtn, true);
      if (result) { result.textContent = "Probando conexión…"; result.className = "status-message"; }

      requestJson("/health")
        .then(function (data) {
          if (result) { result.textContent = "✓ Conectada — " + data.status; result.className = "status-message success"; }
          var badge = document.getElementById("system-badge");
          if (badge) badge.className = "badge success";
          showToast("API conectada correctamente", "success");
        })
        .catch(function (err) {
          if (result) { result.textContent = "✗ Error: " + err.message; result.className = "status-message error"; }
          showToast("Error de conexión: " + err.message, "error");
        })
        .finally(function () { setButtonLoading(testApiBtn, false); });
    });
  }

  // Health Check
  var healthBtn = document.getElementById("health-btn");
  if (healthBtn) {
    healthBtn.addEventListener("click", function () {
      var output = document.getElementById("health-output");
      setButtonLoading(healthBtn, true);
      if (output) output.textContent = "Consultando…";

      requestJson("/health")
        .then(function (data) {
          if (output) output.textContent = formatJson(data);
          showToast("Health check exitoso", "success");
        })
        .catch(function (err) {
          if (output) output.textContent = "Error: " + err.message;
          showToast("Error: " + err.message, "error");
        })
        .finally(function () { setButtonLoading(healthBtn, false); });
    });
  }

  // Module forms
  bindForm("billing-doc-form", "/billing/documents",
    function (d) { d.lines = []; return d; },
    "billing-output", "Documento de facturación creado");

  bindForm("ar-doc-form", "/ar/documents",
    function (d) { d.issue_date = new Date().toISOString().split("T")[0]; return d; },
    "ar-output", "Documento AR creado");

  bindForm("ap-supplier-form", "/ap/suppliers",
    function (d) { return d; },
    "ap-output", "Proveedor creado exitosamente");

  bindForm("isupply-product-form", "/is/products",
    function (d) { d.packages = []; d.combo_items = []; return d; },
    "isupply-output", "Producto creado en inventario");

  bindForm("fa-asset-form", "/fa/assets",
    function (d) {
      d.residual_value = "0";
      d.depreciation_method = "category";
      d.category = "general";
      d.accounting_type = "general";
      return d;
    },
    "fa-output", "Activo fijo registrado");

  bindForm("hr-payroll-form", "/hr/payroll/calculate",
    function (d) {
      d.employee_id = "EMP-001";
      d.worked_hours = 160;
      d.extras = [];
      d.bonuses = [];
      d.deductions = [];
      return d;
    },
    "hr-output", "Nómina calculada");

  bindForm("fiscal-form", "/fiscal/compute",
    function (d) { d.subtotal = parseFloat(d.subtotal); d.is_exempt = false; return d; },
    "fiscal-output", "Impuesto calculado");

  // Reports (special)
  var reportsForm = document.getElementById("reports-form");
  if (reportsForm) {
    reportsForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var btn = reportsForm.querySelector('button[type="submit"]');
      var output = document.getElementById("reports-output");
      setButtonLoading(btn, true);

      var fd = getFormData(reportsForm);
      var reportType = fd.report_type;
      var format = fd.format || "excel";
      var endpoint = "/billing/dgii/" + reportType;
      if (reportType === "606") endpoint = "/ap/dgii/606";
      var params = "company_id=" + (fd.company_id || "EMP-01") +
        "&branch_id=" + (fd.branch_id || "SUC-01") +
        "&format=" + format;

      if (output) output.textContent = "GET " + endpoint + "?" + params + "\n\n— Conecta la API para descargar el reporte.";
      showToast("Reporte generado", "success");
      setButtonLoading(btn, false);
    });
  }

  // Tabs (AR section)
  document.querySelectorAll(".tab").forEach(function (tab) {
    tab.addEventListener("click", function () {
      var parent = tab.closest(".card-body");
      if (!parent) return;
      parent.querySelectorAll(".tab").forEach(function (t) { t.classList.remove("active"); });
      parent.querySelectorAll(".tab-content").forEach(function (c) { c.classList.remove("active"); });
      tab.classList.add("active");
      var target = parent.querySelector("#ar-" + tab.dataset.tab);
      if (target) target.classList.add("active");
    });
  });
}

/* ══════════════════════════════════════
   Bootstrap
══════════════════════════════════════ */
(function () {
  function init() {
    initTopbarDate();
    initLogin();
    initSidebar();
    initNavigation();
    initForms();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
