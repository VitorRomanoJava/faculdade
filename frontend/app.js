const API_BASE = "http://localhost:8000";

async function postJson(path, payload) {
  return httpJson(path, { method: "POST", body: JSON.stringify(payload) });
}

async function getJson(path) {
  return httpJson(path, { method: "GET" });
}

async function deleteJson(path) {
  return httpJson(path, { method: "DELETE" });
}

async function putJson(path, payload) {
  return httpJson(path, { method: "PUT", body: JSON.stringify(payload) });
}

async function httpJson(path, options = {}) {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try {
    data = await resp.json();
  } catch (err) {
    data = null;
  }
  if (!resp.ok) {
    const message = (data && data.detail) || "Erro ao enviar requisição.";
    throw new Error(message);
  }
  return data || {};
}

function showMessage(elementId, message, isError = false) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.textContent = message;
  el.classList.remove("success", "error");
  el.classList.add(isError ? "error" : "success");
}

function redirectByRole(tipoUsuario) {
  if (tipoUsuario === "PACIENTE") {
    window.location.href = "dashboard_paciente.html";
  } else if (tipoUsuario === "MEDICO") {
    window.location.href = "dashboard_medico.html";
  } else if (tipoUsuario === "ADMIN") {
    window.location.href = "dashboard_admin.html";
  }
}

function saveUserSession(user) {
  localStorage.setItem("clinicbook_user", JSON.stringify(user));
}

function loadUserSession() {
  const raw = localStorage.getItem("clinicbook_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch (err) {
    return null;
  }
}

function requireUserSession() {
  const user = loadUserSession();
  if (!user) {
    alert("Faça login primeiro.");
    window.location.href = "login.html";
    return null;
  }
  return user;
}
