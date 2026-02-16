import { requestJson } from "./api.js";
import { state } from "./state.js";
import { formatJson } from "./utils.js";

function parsePermissions(raw) {
  return String(raw || "")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);
}

function roleNameMap(roles) {
  return new Map(roles.map((role) => [role.role_id, role.name]));
}

function createTag(text) {
  const span = document.createElement("span");
  span.className = "tag";
  span.textContent = text;
  return span;
}

export function initUsersModule() {
  const roleForm = document.getElementById("role-form");
  const userForm = document.getElementById("user-form");
  const userRoleSelect = document.getElementById("user-role-select");
  const rolesList = document.getElementById("roles-list");
  const usersList = document.getElementById("users-list");
  const rolesOutput = document.getElementById("roles-output");
  const usersOutput = document.getElementById("users-output");
  const activeUserSelect = document.getElementById("active-user-select");
  const activeCompanyInput = document.getElementById("active-company-id");
  const activeBranchInput = document.getElementById("active-branch-id");
  const activeAuthStatus = document.getElementById("active-auth-status");

  let roles = [];
  let users = [];
  let editingRoleId = "";
  let editingUserId = "";

  const syncRoleSelect = () => {
    userRoleSelect.innerHTML = "";
    for (const role of roles) {
      const option = document.createElement("option");
      option.value = role.role_id;
      option.textContent = role.name;
      userRoleSelect.appendChild(option);
    }
  };

  const renderRoles = () => {
    rolesList.innerHTML = "";
    for (const role of roles) {
      const item = document.createElement("div");
      item.className = "entity-item";

      const row = document.createElement("div");
      row.className = "entity-row";

      const title = document.createElement("strong");
      title.textContent = `${role.name} (${role.role_id})`;

      const actions = document.createElement("div");
      actions.className = "actions";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "btn-small";
      editBtn.textContent = "Editar";
      editBtn.addEventListener("click", () => {
        editingRoleId = role.role_id;
        roleForm.elements.name.value = role.name;
        roleForm.elements.permissions.value = role.permissions.join(",");
      });

      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "btn-small btn-danger";
      deleteBtn.textContent = "Eliminar";
      deleteBtn.addEventListener("click", async () => {
        try {
          await requestJson(`/api/admin/roles/${encodeURIComponent(role.role_id)}`, {
            method: "DELETE",
          });
          await refreshData();
        } catch (error) {
          rolesOutput.textContent = `Error: ${error.message}`;
        }
      });

      actions.append(editBtn, deleteBtn);
      row.append(title, actions);

      const tags = document.createElement("div");
      tags.className = "tag-list";
      for (const permission of role.permissions) {
        tags.appendChild(createTag(permission));
      }

      item.append(row, tags);
      rolesList.appendChild(item);
    }
    rolesOutput.textContent = formatJson({ total_roles: roles.length, roles });
  };

  const renderUsers = () => {
    usersList.innerHTML = "";
    const roleNames = roleNameMap(roles);
    for (const user of users) {
      const item = document.createElement("div");
      item.className = "entity-item";

      const row = document.createElement("div");
      row.className = "entity-row";

      const title = document.createElement("strong");
      const activeText = user.active ? "activo" : "inactivo";
      title.textContent = `${user.full_name} (${user.email}) - ${user.status} / ${activeText}`;

      const actions = document.createElement("div");
      actions.className = "actions";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "btn-small";
      editBtn.textContent = "Editar";
      editBtn.addEventListener("click", () => {
        editingUserId = user.user_id;
        userForm.elements.full_name.value = user.full_name;
        userForm.elements.email.value = user.email;
        userForm.elements.status.value = user.status;
        userForm.elements.active.checked = Boolean(user.active);
        for (const option of userRoleSelect.options) {
          option.selected = user.role_ids.includes(option.value);
        }
      });

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = "btn-small";
      toggleBtn.textContent = user.active ? "Desactivar" : "Activar";
      toggleBtn.addEventListener("click", async () => {
        try {
          await requestJson(`/api/admin/users/${encodeURIComponent(user.user_id)}/active`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ active: !user.active }),
          });
          await refreshData();
        } catch (error) {
          usersOutput.textContent = `Error: ${error.message}`;
        }
      });

      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "btn-small btn-danger";
      deleteBtn.textContent = "Eliminar";
      deleteBtn.addEventListener("click", async () => {
        try {
          await requestJson(`/api/admin/users/${encodeURIComponent(user.user_id)}`, {
            method: "DELETE",
          });
          await refreshData();
        } catch (error) {
          usersOutput.textContent = `Error: ${error.message}`;
        }
      });

      actions.append(editBtn, toggleBtn, deleteBtn);
      row.append(title, actions);

      const roleTags = document.createElement("div");
      roleTags.className = "tag-list";
      if (!user.role_ids.length) {
        roleTags.appendChild(createTag("sin roles"));
      } else {
        for (const roleId of user.role_ids) {
          roleTags.appendChild(createTag(roleNames.get(roleId) || roleId));
        }
      }

      item.append(row, roleTags);
      usersList.appendChild(item);
    }
    usersOutput.textContent = formatJson({ total_users: users.length, users });
    if (activeUserSelect) {
      const previous = state.currentUserId;
      activeUserSelect.innerHTML = "";
      const empty = document.createElement("option");
      empty.value = "";
      empty.textContent = "Seleccionar usuario";
      activeUserSelect.appendChild(empty);
      for (const user of users) {
        const option = document.createElement("option");
        option.value = user.user_id;
        option.textContent = `${user.full_name} (${user.email})`;
        if (user.user_id === previous) {
          option.selected = true;
        }
        activeUserSelect.appendChild(option);
      }
      if (!users.find((user) => user.user_id === previous)) {
        state.currentUserId = users.length ? users[0].user_id : "";
      }
      if (state.currentUserId) {
        activeUserSelect.value = state.currentUserId;
      }
      updateAuthStatus();
    }
  };

  const updateAuthStatus = () => {
    if (!activeAuthStatus) {
      return;
    }
    activeAuthStatus.textContent =
      `Usuario activo: ${state.currentUserId || "ninguno"} | Empresa: ${state.currentCompanyId || "N/A"} | Sucursal: ${state.currentBranchId || "N/A"}`;
  };

  const refreshData = async () => {
    const [fetchedRoles, fetchedUsers] = await Promise.all([
      requestJson("/api/admin/roles"),
      requestJson("/api/admin/users"),
    ]);
    roles = Array.isArray(fetchedRoles) ? fetchedRoles : [];
    users = Array.isArray(fetchedUsers) ? fetchedUsers : [];
    syncRoleSelect();
    renderRoles();
    renderUsers();
  };

  roleForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(roleForm);
    const name = String(formData.get("name") || "").trim();
    const permissions = parsePermissions(formData.get("permissions"));
    if (!name || !permissions.length) {
      rolesOutput.textContent = "Error: nombre y permisos son requeridos.";
      return;
    }

    try {
      if (editingRoleId) {
        await requestJson(`/api/admin/roles/${encodeURIComponent(editingRoleId)}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, permissions }),
        });
        editingRoleId = "";
      } else {
        await requestJson("/api/admin/roles", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, permissions }),
        });
      }
      roleForm.reset();
      await refreshData();
    } catch (error) {
      rolesOutput.textContent = `Error: ${error.message}`;
    }
  });

  userForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(userForm);
    const fullName = String(formData.get("full_name") || "").trim();
    const email = String(formData.get("email") || "").trim().toLowerCase();
    const status = String(formData.get("status") || "active").trim();
    const active = formData.get("active") === "on";
    const roleIds = [...userRoleSelect.selectedOptions].map((option) => option.value);

    if (!fullName || !email) {
      usersOutput.textContent = "Error: nombre y email son requeridos.";
      return;
    }

    const payload = {
      full_name: fullName,
      email,
      status,
      active,
      role_ids: roleIds,
    };

    try {
      if (editingUserId) {
        await requestJson(`/api/admin/users/${encodeURIComponent(editingUserId)}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        editingUserId = "";
      } else {
        await requestJson("/api/admin/users", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
      }

      userForm.reset();
      userForm.elements.status.value = "active";
      userForm.elements.active.checked = true;
      for (const option of userRoleSelect.options) {
        option.selected = false;
      }
      await refreshData();
    } catch (error) {
      usersOutput.textContent = `Error: ${error.message}`;
    }
  });

  if (activeUserSelect) {
    activeUserSelect.addEventListener("change", () => {
      state.currentUserId = activeUserSelect.value.trim();
      updateAuthStatus();
    });
  }
  if (activeCompanyInput) {
    state.currentCompanyId = activeCompanyInput.value.trim().toUpperCase();
    activeCompanyInput.addEventListener("input", () => {
      state.currentCompanyId = activeCompanyInput.value.trim().toUpperCase();
      updateAuthStatus();
    });
  }
  if (activeBranchInput) {
    state.currentBranchId = activeBranchInput.value.trim().toUpperCase();
    activeBranchInput.addEventListener("input", () => {
      state.currentBranchId = activeBranchInput.value.trim().toUpperCase();
      updateAuthStatus();
    });
  }

  refreshData().catch((error) => {
    const message = `Error: ${error.message}`;
    rolesOutput.textContent = message;
    usersOutput.textContent = message;
  });

  updateAuthStatus();
}
