// Role-based dashboards and their actions.
(() => {
  const { computed, onMounted, reactive } = Vue;
  const { state, api, errorText } = window.TMA;
  const DashboardPage = {
    template: `
      <main class="container py-4">
        <section v-if="state.user?.role === 'admin'">
          <div class="d-flex flex-wrap justify-content-between align-items-end mb-4">
            <div><p class="text-teal fw-semibold mb-1">MANAGEMENT OVERVIEW</p><h1 class="h2 mb-0">Overview</h1></div>
            <span class="text-secondary">Review accounts, manage treks and check booking activity.</span>
          </div>
          <div class="row g-3 mb-4">
            <div v-for="item in summaryCards" :key="item.label" class="col-6 col-xl-3">
              <div class="card p-3 p-md-4"><span class="text-secondary">{{ item.label }}</span><strong class="fs-2">{{ item.value }}</strong></div>
            </div>
          </div>
          <div class="card p-3 p-md-4">
            <div class="d-flex flex-wrap gap-2 border-bottom mb-3 pb-3 no-print">
              <button class="btn" :class="tab === 'people' ? 'btn-primary' : 'btn-light'" @click="tab = 'people'">
                Users &amp; Approvals <span class="badge text-bg-secondary ms-1">{{ pendingCount }}</span>
              </button>
              <button class="btn" :class="tab === 'treks' ? 'btn-primary' : 'btn-light'" @click="tab = 'treks'">Manage Treks</button>
              <button class="btn" :class="tab === 'reports' ? 'btn-primary' : 'btn-light'" @click="tab = 'reports'">Trek Reports</button>
            </div>
            <section v-if="tab === 'people'">
              <div class="d-flex justify-content-between align-items-center mb-3">
                <h2 class="h5 mb-0">Accounts</h2>
                <button class="btn btn-primary" @click="openStaffModal">Add Trek Staff</button>
              </div>
              <div class="row g-2 mb-3 no-print">
                <div class="col-md-8"><input v-model="personSearch" class="form-control" placeholder="Search users and staff"></div>
                <div class="col-md-4"><select v-model="peopleFilter" class="form-select">
                  <option value="pending">Pending staff approval ({{ pendingCount }})</option>
                  <option value="all">All users and staff</option>
                  <option value="user">Users</option>
                  <option value="staff">Staff</option>
                </select></div>
              </div>
              <div class="table-responsive"><table class="table">
                <thead><tr><th>Username</th><th>Email</th><th>Mobile</th><th>Role</th><th>Approval</th><th>Account</th><th>Actions</th></tr></thead>
                <tbody><tr v-for="person in filteredPersonnel" :key="person.id">
                  <td>{{ person.username }}</td><td>{{ person.email }}</td><td>{{ person.mobile }}</td>
                  <td><span class="badge text-bg-light">{{ person.role }}</span></td>
                  <td>{{ person.is_approved ? "Approved" : "Pending" }}</td><td>{{ person.is_active ? "Active" : "Inactive" }}</td>
                  <td class="text-nowrap">
                    <button v-if="person.role === 'staff' && !person.is_approved" class="btn btn-sm btn-outline-primary me-1" @click="changePerson(person, {is_approved: true})">Approve</button>
                    <button class="btn btn-sm btn-outline-secondary" @click="changePerson(person, {is_active: !person.is_active})">{{ person.is_active ? "Deactivate" : "Activate" }}</button>
                  </td>
                </tr><tr v-if="!filteredPersonnel.length"><td colspan="7" class="text-secondary">{{ peopleFilter === 'pending' ? 'No staff accounts are waiting for approval.' : 'No users or staff match this filter.' }}</td></tr></tbody>
              </table></div>
            </section>
            <section v-else-if="tab === 'treks'">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                <h2 class="h5 mb-0">Trek listings</h2>
                <div class="d-flex gap-2">
                  <input v-model="trekSearch" class="form-control" placeholder="Search treks">
                  <button class="btn btn-primary text-nowrap" @click="openTrekModal">Create New Trek</button>
                </div>
              </div>
              <div class="table-responsive"><table class="table">
                <thead><tr><th>Trek</th><th>Dates</th><th>Slots</th><th>Status</th><th>Assign Staff</th><th></th></tr></thead>
                <tbody><tr v-for="trek in filteredAdminTreks" :key="trek.id">
                  <td><strong>{{ trek.name }}</strong><div class="small text-secondary">{{ trek.location }} · {{ trek.difficulty }}</div></td>
                  <td>{{ trek.start_date }} – {{ trek.end_date }}</td><td>{{ trek.available_slots }}</td><td>{{ trek.status }}</td>
                  <td><select class="form-select form-select-sm" :value="trek.assigned_staff_id || ''" @change="assignStaff(trek, $event.target.value)">
                    <option value="">Unassigned</option><option v-for="staff in staffList" :key="staff.id" :value="staff.id">{{ staff.username }}</option>
                  </select></td>
                  <td class="text-nowrap">
                    <button class="btn btn-sm btn-outline-primary me-1" @click="editTrek(trek)">Edit</button>
                    <button class="btn btn-sm btn-outline-danger" @click="deleteTrek(trek)">Delete</button>
                  </td>
                </tr><tr v-if="!filteredAdminTreks.length"><td colspan="6" class="text-secondary">{{ trekSearch ? "No treks match your search." : "No treks have been created." }}</td></tr></tbody>
              </table></div>
            </section>
            <section v-else>
              <div class="d-flex flex-wrap justify-content-between align-items-center mb-3">
                <div><h2 class="h5 mb-1">Trek reports</h2><p class="text-secondary small mb-0">Booking and participant totals by trek. Payments are not recorded.</p></div>
                <button class="btn btn-outline-primary no-print" @click="printReports"><i class="bi bi-printer me-1" aria-hidden="true"></i>Print Reports</button>
              </div>
              <div class="row g-3 mb-3">
                <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Treks</span><div class="fs-4 fw-semibold">{{ reportTotals.treks }}</div></div></div>
                <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Currently Booked</span><div class="fs-4 fw-semibold">{{ reportTotals.booked }}</div></div></div>
                <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Estimated Booking Value</span><div class="fs-4 fw-semibold">₹{{ reportTotals.value.toFixed(2) }}</div></div></div>
              </div>
              <div class="table-responsive"><table class="table">
                <thead><tr><th>Trek</th><th>Dates</th><th>Status</th><th>Booked</th><th>Completed</th><th>Cancelled</th><th>Estimated Value</th><th class="no-print"></th></tr></thead>
                <tbody><tr v-for="report in trekReports" :key="report.id">
                  <td><strong>{{ report.name }}</strong><div class="small text-secondary">{{ report.location }}</div></td>
                  <td>{{ report.start_date }} – {{ report.end_date }}</td><td>{{ report.status }}</td>
                  <td>{{ report.booked_participants }}</td><td>{{ report.completed_participants }}</td><td>{{ report.cancelled_bookings }}</td>
                  <td>₹{{ report.estimated_value.toFixed(2) }}</td>
                  <td class="no-print"><button class="btn btn-sm btn-outline-primary" @click="showTrekReport(report)">Details</button></td>
                </tr><tr v-if="!trekReports.length"><td colspan="8" class="text-secondary">Create a trek to see its report here.</td></tr></tbody>
              </table></div>
            </section>
          </div>
          <div class="modal fade" id="staffModal" tabindex="-1" aria-hidden="true">
            <div class="modal-dialog"><div class="modal-content">
              <form @submit.prevent="createStaff">
                <div class="modal-header"><h2 class="modal-title fs-5">Add Trek Staff</h2><button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
                <div class="modal-body">
                  <div v-if="staffError" class="alert alert-danger">{{ staffError }}</div>
                  <label class="form-label" for="staff-name">Username</label>
                  <input id="staff-name" v-model.trim="staffForm.username" class="form-control mb-3" required minlength="2">
                  <label class="form-label" for="staff-email">Email Address</label>
                  <input id="staff-email" v-model.trim="staffForm.email" type="email" class="form-control mb-3" required>
                  <label class="form-label" for="staff-mobile">Mobile Number</label>
                  <input id="staff-mobile" v-model.trim="staffForm.mobile" class="form-control mb-3" inputmode="numeric" pattern="[0-9]{10}" maxlength="10" required>
                  <label class="form-label" for="staff-password">Temporary Password</label>
                  <input id="staff-password" v-model="staffForm.password" type="password" class="form-control" minlength="8" required>
                </div>
                <div class="modal-footer"><button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button><button class="btn btn-primary" :disabled="savingStaff">{{ savingStaff ? "Creating..." : "Create Staff Account" }}</button></div>
              </form>
            </div></div>
          </div>
          <div class="modal fade" id="trekModal" tabindex="-1" aria-hidden="true">
            <div class="modal-dialog modal-lg modal-dialog-scrollable"><div class="modal-content">
              <form @submit.prevent="saveTrek">
                <div class="modal-header"><h2 class="modal-title fs-5">{{ editingTrekId ? "Edit Trek" : "Create New Trek" }}</h2><button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
                <div class="modal-body">
                  <div v-if="formError" class="alert alert-danger">{{ formError }}</div>
                  <div class="row g-3">
                    <div class="col-md-6"><label class="form-label">Name</label><input v-model.trim="trekForm.name" class="form-control" required></div>
                    <div class="col-md-6"><label class="form-label">Location</label><input v-model.trim="trekForm.location" class="form-control" required></div>
                    <div class="col-md-4"><label class="form-label">Difficulty</label><select v-model="trekForm.difficulty" class="form-select"><option>Easy</option><option>Moderate</option><option>Hard</option></select></div>
                    <div class="col-md-4"><label class="form-label">Duration (days)</label><input v-model.number="trekForm.duration" type="number" min="1" class="form-control" required></div>
                    <div class="col-md-4"><label class="form-label">Available Slots</label><input v-model.number="trekForm.available_slots" type="number" min="0" class="form-control" required></div>
                    <div class="col-md-6"><label class="form-label">Start Date</label><input v-model="trekForm.start_date" type="date" class="form-control" required></div>
                    <div class="col-md-6"><label class="form-label">End Date</label><input v-model="trekForm.end_date" type="date" class="form-control" required></div>
                    <div class="col-md-6"><label class="form-label">Price</label><input v-model.number="trekForm.price" type="number" min="0" step="0.01" class="form-control" required></div>
                    <div class="col-md-6"><label class="form-label">Status</label><select v-model="trekForm.status" class="form-select"><option>Open</option><option>Closed</option><option>Completed</option></select></div>
                    <div class="col-md-6"><label class="form-label">Assign Staff</label><select v-model="trekForm.assigned_staff_id" class="form-select"><option value="">Unassigned</option><option v-for="staff in staffList" :key="staff.id" :value="staff.id">{{ staff.username }}</option></select></div>
                    <div class="col-12"><label class="form-label">Description</label><textarea v-model.trim="trekForm.description" class="form-control" rows="3"></textarea></div>
                  </div>
                </div>
                <div class="modal-footer"><button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button><button class="btn btn-primary">{{ editingTrekId ? "Save Changes" : "Create Trek" }}</button></div>
              </form>
            </div></div>
          </div>
          <div class="modal fade" id="trekReportModal" tabindex="-1" aria-hidden="true">
            <div class="modal-dialog modal-lg modal-dialog-scrollable"><div class="modal-content">
              <div class="modal-header"><div><h2 class="modal-title fs-5">{{ selectedReport?.name }}</h2><div class="small text-secondary">{{ selectedReport?.location }} · {{ selectedReport?.start_date }} – {{ selectedReport?.end_date }}</div></div><button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
              <div class="modal-body">
                <div v-if="selectedReport" class="row g-3 mb-3">
                  <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Currently Booked</span><div class="fs-5 fw-semibold">{{ selectedReport.booked_participants }}</div></div></div>
                  <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Completed</span><div class="fs-5 fw-semibold">{{ selectedReport.completed_participants }}</div></div></div>
                  <div class="col-sm-4"><div class="border rounded-3 p-3"><span class="small text-secondary">Estimated Booking Value</span><div class="fs-5 fw-semibold">₹{{ selectedReport.estimated_value.toFixed(2) }}</div></div></div>
                </div>
                <p class="small text-secondary">Payments are not recorded in TMA. This value is an estimate based on current bookings.</p>
                <div class="table-responsive"><table class="table">
                  <thead><tr><th>Trekker</th><th>Email</th><th>Mobile</th><th>Booking Status</th><th>Booking Date</th></tr></thead>
                  <tbody><tr v-for="(person, index) in selectedReport?.participants || []" :key="index">
                    <td>{{ person.username }}</td><td>{{ person.email }}</td><td>{{ person.mobile }}</td><td>{{ person.status }}</td><td>{{ person.booking_date.slice(0, 10) }}</td>
                  </tr><tr v-if="!selectedReport?.participants.length"><td colspan="5" class="text-secondary">No participants or bookings yet.</td></tr></tbody>
                </table></div>
              </div>
            </div></div>
          </div>
        </section>

        <section v-else-if="state.user?.role === 'staff'">
          <p class="text-teal fw-semibold mb-1">TREK STAFF WORKSPACE</p><h1 class="h2 mb-4">Assigned Treks</h1>
          <div v-if="!treks.length" class="card p-4 text-secondary">No treks are currently assigned to you.</div>
          <div class="row g-3">
            <div v-for="trek in treks" :key="trek.id" class="col-md-6 col-xl-4">
              <div class="card card-hover p-4 h-100">
                <span class="text-teal small fw-semibold">{{ trek.location }}</span><h2 class="h5 mt-1">{{ trek.name }}</h2>
                <p class="text-secondary small mb-3">{{ trek.start_date }} – {{ trek.end_date }} · {{ trek.available_slots }} slots · {{ trek.participant_count }} participants</p>
                <label class="form-label small">Status</label><select v-model="trek.status" class="form-select mb-2"><option>Open</option><option>Closed</option><option>Completed</option></select>
                <label class="form-label small">Available Slots</label><input v-model.number="trek.available_slots" type="number" min="0" class="form-control mb-3">
                <div class="d-flex gap-2 mt-auto"><button class="btn btn-primary flex-grow-1" @click="saveStaffTrek(trek)">Save Update</button><button class="btn btn-outline-secondary" @click="showParticipants(trek)">View Participants</button></div>
              </div>
            </div>
          </div>
          <div class="modal fade" id="participantsModal" tabindex="-1" aria-hidden="true"><div class="modal-dialog modal-lg modal-dialog-scrollable"><div class="modal-content">
            <div class="modal-header"><h2 class="modal-title fs-5">Participants · {{ participantTrek?.name }}</h2><button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
            <div class="modal-body">
              <div class="d-flex justify-content-end mb-3"><button class="btn btn-sm btn-outline-primary" @click="exportParticipants">Export CSV</button></div>
              <div class="table-responsive"><table class="table">
              <thead><tr><th>Username</th><th>Email</th><th>Mobile</th><th>Status</th><th></th></tr></thead>
              <tbody><tr v-for="booking in participants" :key="booking.id"><td>{{ booking.user.username }}</td><td>{{ booking.user.email }}</td><td>{{ booking.user.mobile }}</td><td>{{ booking.status }}</td><td><button class="btn btn-sm btn-outline-danger" @click="removeParticipant(booking)">Remove</button></td></tr>
              <tr v-if="!participants.length"><td colspan="5" class="text-secondary">No active participants.</td></tr></tbody>
            </table></div></div>
          </div></div></div>
        </section>

        <section v-else>
          <p class="text-secondary small mb-1">TREK BOOKINGS</p><h1 class="h2 mb-4">Available Treks</h1>
          <div class="row g-4">
            <div class="col-lg-8">
              <div class="row g-2 mb-3">
                <div class="col-sm-8"><input v-model="search" class="form-control" placeholder="Search by trek or location"></div>
                <div class="col-sm-2"><select v-model="difficulty" class="form-select"><option>All</option><option>Easy</option><option>Moderate</option><option>Hard</option></select></div>
                <div class="col-sm-2"><input v-model.number="maxDuration" type="number" min="1" class="form-control" placeholder="Max days" aria-label="Maximum trek duration in days"></div>
              </div>
              <div v-if="!filteredTreks.length" class="card p-4 text-secondary">No treks match your search.</div>
              <div class="row g-3">
                <div v-for="trek in filteredTreks" :key="trek.id" class="col-md-6">
                  <article class="card card-hover h-100 p-4">
                    <div class="d-flex justify-content-between align-items-start"><span class="text-teal small fw-semibold">{{ trek.location }}</span><span class="badge badge-difficulty">{{ trek.difficulty }}</span></div>
                    <h2 class="h5 mt-2">{{ trek.name }}</h2><p class="text-secondary small flex-grow-1">{{ trek.description || "No description provided." }}</p>
                    <div class="d-flex justify-content-between text-secondary small mb-3"><span>{{ trek.duration }} days</span><span>{{ trek.available_slots }} slots</span><strong class="text-dark">₹{{ trek.price }}</strong></div>
                    <div class="d-flex justify-content-between align-items-center"><span class="badge text-bg-light">{{ trek.status }}</span><button class="btn btn-sm btn-primary" :disabled="!canBook(trek)" @click="bookTrek(trek)">{{ bookedTrekIds.has(trek.id) ? "Already booked" : "Book trek" }}</button></div>
                  </article>
                </div>
              </div>
            </div>
            <aside class="col-lg-4">
              <div class="card p-4">
                <div class="d-flex justify-content-between align-items-center mb-3"><h2 class="h5 mb-0">My Bookings</h2><button class="btn btn-sm btn-outline-primary" :disabled="exporting" @click="exportBookings">{{ exporting ? "Preparing..." : "Export CSV" }}</button></div>
                <div v-if="exportMessage" class="alert" :class="exportError ? 'alert-danger' : 'alert-info'" role="status">{{ exportMessage }} <a v-if="exportUrl" href="#" @click.prevent="downloadCsv">Download CSV</a></div>
                <div v-for="booking in bookings" :key="booking.id" class="border-bottom py-3">
                  <div class="fw-semibold">{{ booking.trek.name }}</div><div class="small text-secondary">{{ booking.trek.start_date }} – {{ booking.trek.end_date }}</div>
                  <div class="d-flex justify-content-between align-items-center mt-2"><span class="badge" :class="booking.status === 'Booked' ? 'text-bg-success' : 'text-bg-secondary'">{{ booking.status }}</span><button v-if="booking.status === 'Booked'" class="btn btn-sm btn-link text-danger p-0" @click="cancelBooking(booking)">Cancel</button></div>
                </div>
                <p v-if="!bookings.length" class="text-secondary small mb-0">Your bookings will appear here.</p>
              </div>
            </aside>
          </div>
        </section>
        <div v-if="pageError" class="alert alert-danger mt-4" role="alert">{{ pageError }}</div>
      </main>`,
    setup() {
      const tab = Vue.ref("people");
      const summary = reactive({ treks: 0, users: 0, staff: 0, bookings: 0 });
      const treks = Vue.ref([]);
      const personnel = Vue.ref([]);
      const trekReports = Vue.ref([]);
      const selectedReport = Vue.ref(null);
      const bookings = Vue.ref([]);
      const participants = Vue.ref([]);
      const participantTrek = Vue.ref(null);
      const search = Vue.ref("");
      const difficulty = Vue.ref("All");
      const maxDuration = Vue.ref("");
      const personSearch = Vue.ref("");
      const peopleFilter = Vue.ref("pending");
      const trekSearch = Vue.ref("");
      const pageError = Vue.ref("");
      const formError = Vue.ref("");
      const staffError = Vue.ref("");
      const savingStaff = Vue.ref(false);
      const exporting = Vue.ref(false);
      const exportMessage = Vue.ref("");
      const exportError = Vue.ref(false);
      const exportUrl = Vue.ref("");
      const editingTrekId = Vue.ref(null);
      const staffForm = reactive({ username: "", email: "", mobile: "", password: "" });
      const trekForm = reactive({
        name: "", location: "", difficulty: "Easy", duration: 1, available_slots: 10,
        start_date: "", end_date: "", price: 0, assigned_staff_id: "", description: "", status: "Open",
      });
      let exportTimer;
      const staffList = computed(() => personnel.value.filter((person) => person.role === "staff" && person.is_approved && person.is_active));
      const pendingCount = computed(() => personnel.value.filter((person) => person.role === "staff" && !person.is_approved).length);
      const summaryCards = computed(() => [
        { label: "Total Treks", value: summary.treks }, { label: "Total Users", value: summary.users },
        { label: "Total Staff", value: summary.staff }, { label: "Total Bookings", value: summary.bookings },
      ]);
      const filteredPersonnel = computed(() => personnel.value.filter((person) => {
        const matchesFilter = peopleFilter.value === "all" ||
          (peopleFilter.value === "pending" && person.role === "staff" && !person.is_approved) ||
          person.role === peopleFilter.value;
        const matchesSearch = `${person.username} ${person.email} ${person.mobile} ${person.role}`
          .toLowerCase().includes(personSearch.value.toLowerCase());
        return matchesFilter && matchesSearch;
      }));
      const filteredAdminTreks = computed(() => {
        const query = trekSearch.value.trim().toLowerCase();
        if (!query) return treks.value;
        return treks.value.filter((trek) =>
          `${trek.name} ${trek.location}`.toLowerCase().includes(query)
        );
      });
      const reportTotals = computed(() => ({
        treks: trekReports.value.length,
        booked: trekReports.value.reduce((total, report) => total + report.booked_participants, 0),
        value: trekReports.value.reduce((total, report) => total + report.estimated_value, 0),
      }));
      const filteredTreks = computed(() => treks.value.filter((trek) =>
        (difficulty.value === "All" || trek.difficulty === difficulty.value) &&
        (!maxDuration.value || trek.duration <= maxDuration.value) &&
        `${trek.name} ${trek.location}`.toLowerCase().includes(search.value.toLowerCase())
      ));
      const bookedTrekIds = computed(() => new Set(bookings.value.filter((booking) => booking.status === "Booked").map((booking) => booking.trek_id)));
      async function loadDashboard() {
        pageError.value = "";
        try {
          const trekResponse = await api.get("/treks");
          treks.value = trekResponse.data.treks;
          if (state.user.role === "admin") {
            const [summaryResponse, peopleResponse, reportResponse] = await Promise.all([
              api.get("/admin/summary"), api.get("/admin/personnel"), api.get("/admin/reports"),
            ]);
            Object.assign(summary, summaryResponse.data);
            personnel.value = peopleResponse.data.personnel;
            trekReports.value = reportResponse.data.reports;
          } else if (state.user.role === "user") {
            const bookingResponse = await api.get("/bookings");
            bookings.value = bookingResponse.data.bookings;
          }
        } catch (error) {
          pageError.value = errorText(error);
        }
      }
      async function changePerson(person, changes) {
        try {
          await api.patch(`/admin/personnel/${person.id}`, changes);
          await loadDashboard();
        } catch (error) { pageError.value = errorText(error); }
      }
      function openStaffModal() {
        staffError.value = "";
        Object.assign(staffForm, { username: "", email: "", mobile: "", password: "" });
        bootstrap.Modal.getOrCreateInstance(document.getElementById("staffModal")).show();
      }
      async function createStaff() {
        staffError.value = "";
        savingStaff.value = true;
        try {
          await api.post("/admin/personnel", staffForm);
          bootstrap.Modal.getOrCreateInstance(document.getElementById("staffModal")).hide();
          Object.assign(staffForm, { username: "", email: "", mobile: "", password: "" });
          await loadDashboard();
        } catch (error) {
          staffError.value = errorText(error);
        } finally {
          savingStaff.value = false;
        }
      }
      async function assignStaff(trek, staffId) {
        try {
          await api.patch(`/admin/treks/${trek.id}`, { assigned_staff_id: staffId || null });
          await loadDashboard();
        } catch (error) { pageError.value = errorText(error); }
      }
      async function deleteTrek(trek) {
        if (!confirm(`Delete "${trek.name}" and its bookings?`)) return;
        try { await api.delete(`/admin/treks/${trek.id}`); await loadDashboard(); }
        catch (error) { pageError.value = errorText(error); }
      }
      function openTrekModal() {
        formError.value = "";
        editingTrekId.value = null;
        resetTrekForm();
        bootstrap.Modal.getOrCreateInstance(document.getElementById("trekModal")).show();
      }
      function editTrek(trek) {
        formError.value = "";
        editingTrekId.value = trek.id;
        Object.assign(trekForm, {
          name: trek.name,
          location: trek.location,
          difficulty: trek.difficulty,
          duration: trek.duration,
          available_slots: trek.available_slots,
          start_date: trek.start_date,
          end_date: trek.end_date,
          price: trek.price,
          assigned_staff_id: trek.assigned_staff_id || "",
          description: trek.description || "",
          status: trek.status,
        });
        bootstrap.Modal.getOrCreateInstance(document.getElementById("trekModal")).show();
      }
      function resetTrekForm() {
        Object.assign(trekForm, {
          name: "", location: "", difficulty: "Easy", duration: 1,
          available_slots: 10, start_date: "", end_date: "", price: 0,
          assigned_staff_id: "", description: "", status: "Open",
        });
      }
      function showTrekReport(report) {
        selectedReport.value = report;
        bootstrap.Modal.getOrCreateInstance(document.getElementById("trekReportModal")).show();
      }
      function printReports() {
        window.print();
      }
      async function saveTrek() {
        formError.value = "";
        try {
          if (editingTrekId.value) {
            await api.patch(`/admin/treks/${editingTrekId.value}`, trekForm);
          } else {
            await api.post("/admin/treks", trekForm);
          }
          bootstrap.Modal.getOrCreateInstance(document.getElementById("trekModal")).hide();
          editingTrekId.value = null;
          resetTrekForm();
          await loadDashboard();
        } catch (error) { formError.value = errorText(error); }
      }
      async function saveStaffTrek(trek) {
        try {
          const response = await api.patch(`/staff/treks/${trek.id}`, { status: trek.status, available_slots: trek.available_slots });
          Object.assign(trek, response.data.trek);
        } catch (error) { pageError.value = errorText(error); }
      }
      async function showParticipants(trek) {
        participantTrek.value = trek;
        try {
          const response = await api.get(`/staff/treks/${trek.id}/participants`);
          participants.value = response.data.participants;
          bootstrap.Modal.getOrCreateInstance(document.getElementById("participantsModal")).show();
        } catch (error) { pageError.value = errorText(error); }
      }
      async function exportParticipants() {
        if (!participantTrek.value) return;
        try {
          const trekId = participantTrek.value.id;
          const response = await api.get(`/staff/treks/${trekId}/participants/export`, { responseType: "blob" });
          const objectUrl = URL.createObjectURL(response.data);
          const link = document.createElement("a");
          link.href = objectUrl;
          link.download = `trek-${trekId}-participants.csv`;
          link.click();
          URL.revokeObjectURL(objectUrl);
        } catch (error) {
          pageError.value = errorText(error);
        }
      }
      async function removeParticipant(booking) {
        try {
          await api.delete(`/bookings/${booking.id}`);
          participants.value = participants.value.filter((item) => item.id !== booking.id);
          const trek = treks.value.find((item) => item.id === participantTrek.value.id);
          if (trek) {
            trek.available_slots += 1;
            trek.participant_count = Math.max(0, trek.participant_count - 1);
          }
        } catch (error) { pageError.value = errorText(error); }
      }
      function canBook(trek) {
        return trek.status === "Open" && trek.available_slots > 0 && !bookedTrekIds.value.has(trek.id);
      }
      async function bookTrek(trek) {
        try { await api.post("/bookings", { trek_id: trek.id }); await loadDashboard(); }
        catch (error) { pageError.value = errorText(error); }
      }
      async function cancelBooking(booking) {
        try { await api.delete(`/bookings/${booking.id}`); await loadDashboard(); }
        catch (error) { pageError.value = errorText(error); }
      }
      async function exportBookings() {
        exporting.value = true;
        exportMessage.value = "Your CSV export is being prepared.";
        exportError.value = false;
        exportUrl.value = "";
        try {
          const response = await api.post("/exports");
          const taskId = response.data.task_id;
          exportTimer = setInterval(async () => {
            try {
              const status = await api.get(`/exports/${taskId}`);
              if (status.data.status === "ready") {
                clearInterval(exportTimer);
                exporting.value = false;
                exportUrl.value = status.data.download_url;
                exportMessage.value = "Your booking history is ready.";
              }
            } catch (error) {
              clearInterval(exportTimer);
              exporting.value = false;
              exportError.value = true;
              exportMessage.value = errorText(error);
            }
          }, 1500);
        } catch (error) {
          exporting.value = false;
          exportError.value = true;
          exportMessage.value = errorText(error);
        }
      }
      async function downloadCsv() {
        try {
          const response = await api.get(exportUrl.value, { responseType: "blob" });
          const objectUrl = URL.createObjectURL(response.data);
          const link = document.createElement("a");
          link.href = objectUrl;
          link.download = "booking-history.csv";
          link.click();
          URL.revokeObjectURL(objectUrl);
        } catch (error) {
          exportError.value = true;
          exportMessage.value = errorText(error);
        }
      }
      onMounted(loadDashboard);
      return {
        state, tab, summaryCards, treks, staffList, filteredPersonnel, filteredAdminTreks, filteredTreks, bookings,
        trekReports, selectedReport, reportTotals, pendingCount, peopleFilter,
        participants, participantTrek, search, difficulty, maxDuration, personSearch, trekSearch, pageError, formError,
        trekForm, editingTrekId, staffForm, staffError, savingStaff, exporting, exportMessage, exportError, exportUrl, bookedTrekIds,
        changePerson, openStaffModal, createStaff, assignStaff, deleteTrek, openTrekModal, editTrek, showTrekReport, printReports, saveTrek, saveStaffTrek,
        showParticipants, exportParticipants, removeParticipant, canBook, bookTrek, cancelBooking, exportBookings, downloadCsv,
      };
    },
  };
  window.TMA.DashboardPage = DashboardPage;
})();
