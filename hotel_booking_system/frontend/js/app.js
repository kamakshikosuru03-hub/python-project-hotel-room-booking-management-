const page = document.getElementById("page");
const toastRegion = document.getElementById("toast-region");

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function todayString() {
  const today = new Date();
  const offset = today.getTimezoneOffset();
  return new Date(today.getTime() - offset * 60000).toISOString().slice(0, 10);
}

function currency(value) {
  return "$" + Number(value).toFixed(2);
}

function statusBadge(status) {
  return `<span class="badge ${escapeHtml(status.toLowerCase().replace(/[^a-z]+/g, "-"))}">${escapeHtml(status)}</span>`;
}

function toast(message, kind = "success") {
  const item = document.createElement("div");
  item.className = `toast ${kind}`;
  item.textContent = kind === "success" ? `SUCCESS: ${message}` : `ERROR: ${message}`;
  toastRegion.appendChild(item);
  window.setTimeout(() => item.remove(), 4000);
}

function setFieldError(form, name, message) {
  const field = form.querySelector(`[name="${CSS.escape(name)}"]`);
  if (!field) return;
  const container = field.closest(".field");
  const error = container ? container.querySelector(".field-error") : null;
  if (container) container.classList.toggle("invalid", Boolean(message));
  if (error) error.textContent = message || "";
  field.setAttribute("aria-invalid", message ? "true" : "false");
}

function clearFieldErrors(form) {
  form.querySelectorAll(".field").forEach((field) => {
    field.classList.remove("invalid");
    const error = field.querySelector(".field-error");
    if (error) error.textContent = "";
  });
  form.querySelectorAll("[aria-invalid]").forEach((field) => field.setAttribute("aria-invalid", "false"));
}

function setSubmitting(button, submitting) {
  if (!button) return;
  button.disabled = submitting;
  if (submitting) {
    button.dataset.originalText = button.textContent;
    button.textContent = "Please wait...";
  } else if (button.dataset.originalText) {
    button.textContent = button.dataset.originalText;
  }
}

async function handleRequest(button, promise, successMessage, refresh) {
  setSubmitting(button, true);
  try {
    const response = await promise;
    toast(successMessage || response.message);
    if (refresh) await refresh();
  } catch (error) {
    toast(error.message || "The request failed.", "error");
  } finally {
    setSubmitting(button, false);
  }
}

function pageHeader(title, subtitle = "") {
  return `<div class="page-header"><div><h1>${escapeHtml(title)}</h1>${subtitle ? `<p>${escapeHtml(subtitle)}</p>` : ""}</div></div>`;
}

async function renderDashboard() {
  page.innerHTML = pageHeader("Dashboard", "Today at a glance");
  try {
    const [dashboard, arrivals] = await Promise.all([
      apiRequest("/api/dashboard"),
      apiRequest("/api/reports/arrivals"),
    ]);
    const data = dashboard.data;
    const cards = [
      ["Total rooms", data.total_rooms],
      ["Available", data.available_rooms],
      ["Occupied", data.occupied_rooms],
      ["Guests", data.total_guests],
      ["Active bookings", data.active_bookings],
      ["Upcoming arrivals", data.upcoming_arrivals_count],
    ];
    page.insertAdjacentHTML("beforeend", `
      <section class="grid stats-grid">
        ${cards.map(([label, value]) => `<article class="stat-card"><span>${escapeHtml(label)}</span><strong>${value}</strong></article>`).join("")}
      </section>
      <section class="card" style="margin-top:18px">
        <h2>Next arrivals</h2>
        ${arrivalTable(arrivals.data.slice(0, 5))}
      </section>
    `);
  } catch (error) {
    toast(error.message, "error");
  }
}

function arrivalTable(rows) {
  if (!rows.length) return `<div class="empty-state">No upcoming arrivals.</div>`;
  return `<div class="table-wrap"><table><thead><tr><th>Booking</th><th>Guest</th><th>Room</th><th>Check-in</th><th>Check-out</th></tr></thead><tbody>
    ${rows.map((row) => `<tr><td>${escapeHtml(row.booking_id)}</td><td>${escapeHtml(row.guest_name)}</td><td>${escapeHtml(row.room_number)}</td><td>${escapeHtml(row.check_in)}</td><td>${escapeHtml(row.check_out)}</td></tr>`).join("")}
  </tbody></table></div>`;
}

async function renderRooms() {
  page.innerHTML = `${pageHeader("Rooms", "Manage room inventory")}<div class="grid two-column">
    <section class="card"><h2>Add Room</h2><form id="room-form" novalidate>
      <div class="field"><label for="room-number">Room number</label><input id="room-number" name="room_number" autocomplete="off"><div class="field-error"></div></div>
      <div class="field"><label for="room-type">Room type</label><select id="room-type" name="room_type"><option>Standard</option><option>Deluxe</option><option>Suite</option></select><div class="field-error"></div></div>
      <div class="field"><label for="room-price">Price per night</label><input id="room-price" name="price_per_night" type="number" min="0.01" step="0.01"><div class="field-error"></div></div>
      <div class="form-actions"><button class="primary-button" type="submit">Add Room</button></div>
    </form></section>
    <section><div id="rooms-table"></div></section>
  </div>`;
  const form = document.getElementById("room-form");
  form.onsubmit = async (event) => {
    event.preventDefault();
    clearFieldErrors(form);
    const number = form.elements.room_number.value.trim();
    const price = Number(form.elements.price_per_night.value);
    let valid = true;
    if (!number) { setFieldError(form, "room_number", "Room number cannot be empty."); valid = false; }
    if (!Number.isFinite(price) || price <= 0) { setFieldError(form, "price_per_night", "Price must be a positive number."); valid = false; }
    if (!["Standard", "Deluxe", "Suite"].includes(form.elements.room_type.value)) { setFieldError(form, "room_type", "Choose a valid room type."); valid = false; }
    if (!valid) return;
    await handleRequest(form.querySelector("button[type=submit]"),
      apiRequest("/api/rooms", { method: "POST", body: JSON.stringify({ room_number: number, room_type: form.elements.room_type.value, price_per_night: price }) }),
      "Room added.", refreshRoomsTable);
    if (!form.querySelector("button[type=submit]").disabled) form.reset();
  };
  await refreshRoomsTable();
}

async function refreshRoomsTable() {
  const host = document.getElementById("rooms-table");
  if (!host) return;
  try {
    const response = await apiRequest("/api/rooms");
    const rows = response.data;
    host.innerHTML = !rows.length ? `<div class="empty-state card">No rooms have been added.</div>` :
      `<div class="table-wrap"><table><thead><tr><th>Room No</th><th>Type</th><th>Rate/night</th><th>Status</th><th>Amenities</th></tr></thead><tbody>
      ${rows.map((room) => `<tr><td>${escapeHtml(room.room_number)}</td><td>${statusBadge(room.room_type)}</td><td>${currency(room.rate_per_night)}</td><td>${statusBadge(room.status)}</td><td class="amenities">${escapeHtml(room.amenities.join(", "))}</td></tr>`).join("")}
      </tbody></table></div>`;
  } catch (error) {
    toast(error.message, "error");
  }
}

async function renderGuests() {
  page.innerHTML = `${pageHeader("Guests", "Register and find guests")}<div class="grid two-column">
    <section class="card"><h2>Register Guest</h2><form id="guest-form" novalidate>
      <div class="field"><label for="guest-name">Name</label><input id="guest-name" name="name" autocomplete="name"><div class="field-error"></div></div>
      <div class="field"><label for="guest-phone">10-digit phone</label><input id="guest-phone" name="phone" inputmode="numeric" autocomplete="tel"><div class="field-error"></div></div>
      <div class="field"><label for="guest-email">Email</label><input id="guest-email" name="email" type="email" autocomplete="email"><div class="field-error"></div></div>
      <div class="form-actions"><button class="primary-button" type="submit">Register Guest</button></div>
    </form></section>
    <section>
      <div class="toolbar"><div class="field"><label for="guest-search">Search by ID, name or phone</label><input id="guest-search" type="search" placeholder="Start typing..."><div class="field-error"></div></div></div>
      <div id="guests-table"></div>
    </section>
  </div>`;
  const form = document.getElementById("guest-form");
  form.onsubmit = async (event) => {
    event.preventDefault();
    clearFieldErrors(form);
    const name = form.elements.name.value.trim();
    const phone = form.elements.phone.value.trim();
    const email = form.elements.email.value.trim();
    let valid = true;
    if (!name) { setFieldError(form, "name", "Name cannot be empty."); valid = false; }
    if (!/^\d{10}$/.test(phone)) { setFieldError(form, "phone", "Phone must contain exactly 10 digits."); valid = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { setFieldError(form, "email", "Enter a valid email address."); valid = false; }
    if (!valid) return;
    await handleRequest(form.querySelector("button[type=submit]"),
      apiRequest("/api/guests", { method: "POST", body: JSON.stringify({ name, phone, email }) }),
      "Guest registered.", () => refreshGuestsTable(document.getElementById("guest-search").value));
    if (!form.querySelector("button[type=submit]").disabled) form.reset();
  };
  document.getElementById("guest-search").addEventListener("input", (event) => refreshGuestsTable(event.target.value));
  await refreshGuestsTable();
}

async function refreshGuestsTable(query = "") {
  const host = document.getElementById("guests-table");
  if (!host) return;
  try {
    const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
    const response = await apiRequest(`/api/guests${params}`);
    const rows = response.data;
    host.innerHTML = !rows.length ? `<div class="empty-state card">No matching guests found.</div>` :
      `<div class="table-wrap"><table><thead><tr><th>ID</th><th>Name</th><th>Phone</th><th>Email</th></tr></thead><tbody>
      ${rows.map((guest) => `<tr><td>${escapeHtml(guest.guest_id)}</td><td>${escapeHtml(guest.name)}</td><td>${escapeHtml(guest.phone)}</td><td>${escapeHtml(guest.email)}</td></tr>`).join("")}
      </tbody></table></div>`;
  } catch (error) {
    toast(error.message, "error");
  }
}

async function renderAvailability(prefill = null) {
  page.innerHTML = `${pageHeader("Availability", "Find free rooms for a date range")}<section class="card">
    <form id="availability-form" class="form-grid" novalidate>
      <div class="field"><label for="availability-check-in">Check-in</label><input id="availability-check-in" name="check_in" type="date" min="${todayString()}"><div class="field-error"></div></div>
      <div class="field"><label for="availability-check-out">Check-out</label><input id="availability-check-out" name="check_out" type="date" min="${todayString()}"><div class="field-error"></div></div>
      <div class="form-actions"><button class="primary-button" type="submit">Check</button></div>
    </form>
  </section><section id="availability-results" class="grid cards-grid" style="margin-top:18px"></section>`;
  const form = document.getElementById("availability-form");
  if (prefill) {
    form.elements.check_in.value = prefill.checkIn || "";
    form.elements.check_out.value = prefill.checkOut || "";
  }
  form.onsubmit = async (event) => {
    event.preventDefault();
    clearFieldErrors(form);
    const checkIn = form.elements.check_in.value;
    const checkOut = form.elements.check_out.value;
    let valid = true;
    if (!checkIn) { setFieldError(form, "check_in", "Choose a check-in date."); valid = false; }
    if (checkIn && checkIn < todayString()) { setFieldError(form, "check_in", "Check-in cannot be in the past."); valid = false; }
    if (!checkOut) { setFieldError(form, "check_out", "Choose a check-out date."); valid = false; }
    if (checkIn && checkOut && checkOut <= checkIn) { setFieldError(form, "check_out", "Check-out must be after check-in."); valid = false; }
    if (!valid) return;
    const host = document.getElementById("availability-results");
    host.innerHTML = "";
    await handleRequest(form.querySelector("button[type=submit]"),
      apiRequest(`/api/availability?check_in=${encodeURIComponent(checkIn)}&check_out=${encodeURIComponent(checkOut)}`),
      "Availability checked.", async () => {
        const response = await apiRequest(`/api/availability?check_in=${encodeURIComponent(checkIn)}&check_out=${encodeURIComponent(checkOut)}`);
        host.innerHTML = !response.data.length ? `<div class="empty-state card">No rooms are available for that date range.</div>` :
          response.data.map((room) => `<article class="room-card">
            <h3>Room ${escapeHtml(room.room_number)}</h3>
            <p>${statusBadge(room.room_type)} ${statusBadge(room.status)}</p>
            <p><strong>${currency(room.rate_per_night)}</strong> per night</p>
            <p class="amenities">${escapeHtml(room.amenities.join(", "))}</p>
            <button type="button" class="primary-button book-room" data-room="${escapeHtml(room.room_number)}" data-check-in="${checkIn}" data-check-out="${checkOut}">Book this room</button>
          </article>`).join("");
        host.querySelectorAll(".book-room").forEach((button) => button.addEventListener("click", () => {
          window.location.hash = "#bookings";
          window.setTimeout(() => {
            const roomSelect = document.querySelector('[name="room_number"]');
            if (roomSelect) roomSelect.value = button.dataset.room;
            const checkInInput = document.querySelector('[name="check_in"]');
            const checkOutInput = document.querySelector('[name="check_out"]');
            if (checkInInput) checkInInput.value = button.dataset.checkIn;
            if (checkOutInput) checkOutInput.value = button.dataset.checkOut;
          }, 50);
        }));
      });
  };
  if (prefill) form.requestSubmit();
}

async function renderBookings() {
  page.innerHTML = `${pageHeader("Bookings", "Create and manage reservations")}<div class="grid two-column">
    <section class="card"><h2>New Booking</h2><form id="booking-form" novalidate>
      <div class="field"><label for="booking-guest">Guest</label><select id="booking-guest" name="guest_id"></select><div class="field-error"></div></div>
      <div class="field"><label for="booking-room">Room</label><select id="booking-room" name="room_number"></select><div class="field-error"></div></div>
      <div class="field"><label for="booking-check-in">Check-in</label><input id="booking-check-in" name="check_in" type="date" min="${todayString()}"><div class="field-error"></div></div>
      <div class="field"><label for="booking-check-out">Check-out</label><input id="booking-check-out" name="check_out" type="date" min="${todayString()}"><div class="field-error"></div></div>
      <div class="form-actions"><button class="primary-button" type="submit">Create Booking</button></div>
    </form></section>
    <section>
      <div class="toolbar"><div class="field"><label for="status-filter">Status filter</label><select id="status-filter"><option value="">All statuses</option><option>Booked</option><option>Checked-In</option><option>Checked-Out</option><option>Cancelled</option></select><div class="field-error"></div></div></div>
      <div id="bookings-table"></div>
    </section>
  </div>`;
  await loadBookingOptions();
  const form = document.getElementById("booking-form");
  form.onsubmit = async (event) => {
    event.preventDefault();
    clearFieldErrors(form);
    const guestId = form.elements.guest_id.value;
    const roomNumber = form.elements.room_number.value;
    const checkIn = form.elements.check_in.value;
    const checkOut = form.elements.check_out.value;
    let valid = true;
    if (!guestId) { setFieldError(form, "guest_id", "Choose a guest."); valid = false; }
    if (!roomNumber) { setFieldError(form, "room_number", "Choose a room."); valid = false; }
    if (!checkIn) { setFieldError(form, "check_in", "Choose a check-in date."); valid = false; }
    if (checkIn && checkIn < todayString()) { setFieldError(form, "check_in", "Check-in cannot be in the past."); valid = false; }
    if (!checkOut) { setFieldError(form, "check_out", "Choose a check-out date."); valid = false; }
    if (checkIn && checkOut && checkOut <= checkIn) { setFieldError(form, "check_out", "Check-out must be after check-in."); valid = false; }
    if (!valid) return;
    await handleRequest(form.querySelector("button[type=submit]"),
      apiRequest("/api/bookings", { method: "POST", body: JSON.stringify({ guest_id: guestId, room_number: roomNumber, check_in: checkIn, check_out: checkOut }) }),
      "Booking created.", () => refreshBookingsTable(document.getElementById("status-filter").value));
  };
  document.getElementById("status-filter").addEventListener("change", (event) => refreshBookingsTable(event.target.value));
  await refreshBookingsTable();
}

async function loadBookingOptions() {
  try {
    const [guests, rooms] = await Promise.all([apiRequest("/api/guests"), apiRequest("/api/rooms")]);
    const guestSelect = document.getElementById("booking-guest");
    const roomSelect = document.getElementById("booking-room");
    guestSelect.innerHTML = `<option value="">Select guest</option>` + guests.data.map((guest) =>
      `<option value="${escapeHtml(guest.guest_id)}">${escapeHtml(guest.guest_id)} - ${escapeHtml(guest.name)}</option>`).join("");
    roomSelect.innerHTML = `<option value="">Select room</option>` + rooms.data.map((room) =>
      `<option value="${escapeHtml(room.room_number)}">${escapeHtml(room.room_number)} - ${escapeHtml(room.room_type)}</option>`).join("");
  } catch (error) {
    toast(error.message, "error");
  }
}

async function refreshBookingsTable(status = "") {
  const host = document.getElementById("bookings-table");
  if (!host) return;
  try {
    const params = status ? `?status=${encodeURIComponent(status)}` : "";
    const response = await apiRequest(`/api/bookings${params}`);
    const rows = response.data;
    host.innerHTML = !rows.length ? `<div class="empty-state card">No bookings found.</div>` :
      `<div class="table-wrap"><table><thead><tr><th>ID</th><th>Guest</th><th>Room</th><th>Dates</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((booking) => {
        let actions = `<button type="button" class="link-button bill-button" data-id="${escapeHtml(booking.booking_id)}">Bill</button>`;
        if (booking.status === "Booked") {
          actions = `<button type="button" class="link-button cancel-button" data-id="${escapeHtml(booking.booking_id)}">Cancel</button>
            <button type="button" class="link-button checkin-button" data-id="${escapeHtml(booking.booking_id)}">Check-in</button>` + actions;
        } else if (booking.status === "Checked-In") {
          actions = `<button type="button" class="link-button checkout-button" data-id="${escapeHtml(booking.booking_id)}">Check-out</button>` + actions;
        }
        return `<tr><td>${escapeHtml(booking.booking_id)}</td><td>${escapeHtml(booking.guest_name)}<br><small>${escapeHtml(booking.guest_id)}</small></td><td>${escapeHtml(booking.room_number)}</td><td>${escapeHtml(booking.check_in)} to ${escapeHtml(booking.check_out)}<br><small>${booking.nights} nights</small></td><td>${statusBadge(booking.status)}</td><td><div class="action-group">${actions}</div></td></tr>`;
      }).join("")}</tbody></table></div>`;
    bindBookingActions(status);
  } catch (error) {
    toast(error.message, "error");
  }
}

function bindBookingActions(status) {
  document.querySelectorAll(".cancel-button").forEach((button) => button.addEventListener("click", async () => {
    if (!window.confirm("Cancel this booking?")) return;
    await handleRequest(button, apiRequest(`/api/bookings/${encodeURIComponent(button.dataset.id)}/cancel`, { method: "POST", body: "{}" }), "Booking cancelled.", () => refreshBookingsTable(status));
  }));
  document.querySelectorAll(".checkin-button").forEach((button) => button.addEventListener("click", async () => {
    await handleRequest(button, apiRequest(`/api/bookings/${encodeURIComponent(button.dataset.id)}/checkin`, { method: "POST", body: "{}" }), "Guest checked in.", () => refreshBookingsTable(status));
  }));
  document.querySelectorAll(".bill-button").forEach((button) => button.addEventListener("click", async () => openBill(button.dataset.id)));
  document.querySelectorAll(".checkout-button").forEach((button) => button.addEventListener("click", async () => {
    if (!window.confirm("Check out this guest?")) return;
    try {
      setSubmitting(button, true);
      const response = await apiRequest(`/api/bookings/${encodeURIComponent(button.dataset.id)}/checkout`, { method: "POST", body: "{}" });
      toast("Guest checked out.");
      openBillData(response.data);
      await refreshBookingsTable(status);
    } catch (error) {
      toast(error.message, "error");
    } finally {
      setSubmitting(button, false);
    }
  }));
}

async function openBill(bookingId) {
  try {
    const response = await apiRequest(`/api/bookings/${encodeURIComponent(bookingId)}/bill`);
    openBillData(response.data);
  } catch (error) {
    toast(error.message, "error");
  }
}

function openBillData(data) {
  const bill = data.bill;
  const booking = data.booking;
  document.getElementById("bill-content").innerHTML = `
    <p><strong>${escapeHtml(booking.guest_name)}</strong> — Booking ${escapeHtml(booking.booking_id)} — Room ${escapeHtml(booking.room_number)}</p>
    <table class="bill-table"><tbody>
      <tr><td>Nights</td><td>${escapeHtml(bill.nights)}</td></tr>
      <tr><td>Rate per night</td><td>${currency(bill.rate)}</td></tr>
      <tr><td>Subtotal</td><td>${currency(bill.subtotal)}</td></tr>
      <tr><td>Discount</td><td>-${currency(bill.discount)}</td></tr>
      <tr><td>Tax (10%)</td><td>${currency(bill.tax)}</td></tr>
      <tr><td>Total</td><td>${currency(bill.total)}</td></tr>
    </tbody></table>`;
  document.getElementById("bill-modal").classList.add("open");
  document.getElementById("bill-modal").setAttribute("aria-hidden", "false");
}

async function renderReports() {
  page.innerHTML = `${pageHeader("Reports", "Operational room and booking reports")}<div class="tabs">
    <button class="tab-button active" type="button" data-report="occupied">Occupied rooms</button>
    <button class="tab-button" type="button" data-report="arrivals">Upcoming arrivals</button>
    <button class="tab-button" type="button" data-report="history">Booking history</button>
  </div><div id="report-host"></div>`;
  document.querySelectorAll(".tab-button").forEach((button) => button.addEventListener("click", async () => {
    document.querySelectorAll(".tab-button").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    await loadReport(button.dataset.report);
  }));
  await loadReport("occupied");
}

async function loadReport(type) {
  const host = document.getElementById("report-host");
  try {
    if (type === "occupied") {
      const response = await apiRequest("/api/reports/occupied");
      host.innerHTML = !response.data.length ? `<div class="empty-state card">No occupied rooms right now.</div>` :
        `<div class="table-wrap"><table><thead><tr><th>Room No</th><th>Type</th><th>Rate/night</th><th>Status</th></tr></thead><tbody>
        ${response.data.map((room) => `<tr><td>${escapeHtml(room.room_number)}</td><td>${statusBadge(room.room_type)}</td><td>${currency(room.rate_per_night)}</td><td>${statusBadge(room.status)}</td></tr>`).join("")}</tbody></table></div>`;
    } else if (type === "arrivals") {
      const response = await apiRequest("/api/reports/arrivals");
      host.innerHTML = !response.data.length ? `<div class="empty-state card">No upcoming arrivals.</div>` : `<div class="card">${arrivalTable(response.data)}</div>`;
    } else {
      const guests = await apiRequest("/api/guests");
      host.innerHTML = `<div class="toolbar"><div class="field"><label for="history-guest">Guest filter</label><select id="history-guest"><option value="">All guests</option>${guests.data.map((guest) => `<option value="${escapeHtml(guest.guest_id)}">${escapeHtml(guest.guest_id)} - ${escapeHtml(guest.name)}</option>`).join("")}</select><div class="field-error"></div></div></div><div id="history-table"></div>`;
      document.getElementById("history-guest").addEventListener("change", () => refreshHistoryTable(document.getElementById("history-guest").value));
      await refreshHistoryTable();
    }
  } catch (error) {
    toast(error.message, "error");
  }
}

async function refreshHistoryTable(guestId = "") {
  const host = document.getElementById("history-table");
  if (!host) return;
  try {
    const params = guestId ? `?guest_id=${encodeURIComponent(guestId)}` : "";
    const response = await apiRequest(`/api/reports/history${params}`);
    const rows = response.data;
    host.innerHTML = !rows.length ? `<div class="empty-state card">No booking history found.</div>` :
      `<div class="table-wrap"><table><thead><tr><th>Booking</th><th>Guest</th><th>Room</th><th>Dates</th><th>Status</th></tr></thead><tbody>
      ${rows.map((booking) => `<tr><td>${escapeHtml(booking.booking_id)}</td><td>${escapeHtml(booking.guest_name)}</td><td>${escapeHtml(booking.room_number)}</td><td>${escapeHtml(booking.check_in)} to ${escapeHtml(booking.check_out)}</td><td>${statusBadge(booking.status)}</td></tr>`).join("")}
      </tbody></table></div>`;
  } catch (error) {
    toast(error.message, "error");
  }
}

async function route() {
  const routeName = (window.location.hash.slice(1) || "dashboard").toLowerCase();
  document.querySelectorAll(".nav-links a").forEach((link) => link.classList.toggle("active", link.dataset.route === routeName));
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("menu-toggle").setAttribute("aria-expanded", "false");
  const routes = {
    dashboard: renderDashboard,
    rooms: renderRooms,
    guests: renderGuests,
    availability: renderAvailability,
    bookings: renderBookings,
    reports: renderReports,
  };
  if (routes[routeName]) {
    await routes[routeName]();
  } else {
    window.location.hash = "#dashboard";
  }
  page.focus();
}

document.getElementById("menu-toggle").addEventListener("click", () => {
  const sidebar = document.getElementById("sidebar");
  const open = sidebar.classList.toggle("open");
  document.getElementById("menu-toggle").setAttribute("aria-expanded", String(open));
});

document.querySelectorAll("[data-close-modal]").forEach((button) => button.addEventListener("click", () => {
  const modal = document.getElementById("bill-modal");
  modal.classList.remove("open");
  modal.setAttribute("aria-hidden", "true");
}));
document.getElementById("print-bill").addEventListener("click", () => window.print());
window.addEventListener("hashchange", route);
route();
