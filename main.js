/*
=============================================================
  main.js — Global JavaScript for FaceAttend
  Handles: attendance trigger, alerts, search, UI helpers
=============================================================
*/

/* ─────────────────────────────────────────
   1. TAKE ATTENDANCE — Calls Flask route,
      shows loading overlay, displays result
───────────────────────────────────────── */

/**
 * Starts the attendance pipeline.
 * Called when user clicks "Take Attendance".
 * Opens webcam on the server side via /take_attendance route.
 */
function startAttendance() {
  const overlay = document.getElementById('loadingOverlay');
  const loadingTitle = document.getElementById('loadingTitle');
  const loadingSub   = document.getElementById('loadingSub');

  // Show loading overlay
  if (overlay) {
    loadingTitle.textContent = 'Opening Webcam...';
    loadingSub.textContent   = 'Face recognition is starting. Please look at the camera.';
    overlay.classList.add('active');
  }

  // Call the Flask attendance route
  fetch('/take_attendance')
    .then(response => response.json())
    .then(data => {
      if (overlay) overlay.classList.remove('active');

      if (data.success) {
        showToast(data.message, 'success');
      } else {
        showToast(data.message, 'error');
      }
    })
    .catch(err => {
      if (overlay) overlay.classList.remove('active');
      showToast('Something went wrong. Please try again.', 'error');
      console.error('Attendance error:', err);
    });
}


/* ─────────────────────────────────────────
   2. TOAST NOTIFICATION SYSTEM
   Shows a floating message at top-right
───────────────────────────────────────── */

/**
 * Shows a toast notification on screen.
 * @param {string} message - The message to display
 * @param {string} type    - 'success', 'error', 'warning', 'info'
 * @param {number} duration - How long to show (ms), default 4000
 */
function showToast(message, type = 'info', duration = 4500) {
  // Create container if it doesn't exist
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.style.cssText = `
      position: fixed; top: 1.25rem; right: 1.25rem;
      z-index: 99999; display: flex; flex-direction: column; gap: 0.6rem;
    `;
    document.body.appendChild(container);
  }

  // Icon map
  const icons = {
    success: '✅',
    error:   '❌',
    warning: '⚠️',
    info:    'ℹ️'
  };

  // Color map
  const colors = {
    success: { bg: '#d1fae5', border: '#6ee7b7', text: '#065f46' },
    error:   { bg: '#fee2e2', border: '#fca5a5', text: '#991b1b' },
    warning: { bg: '#fffbeb', border: '#fde68a', text: '#92400e' },
    info:    { bg: '#dbeafe', border: '#93c5fd', text: '#1e40af' }
  };

  const c = colors[type] || colors.info;

  // Create toast element
  const toast = document.createElement('div');
  toast.style.cssText = `
    background: ${c.bg}; border: 1px solid ${c.border};
    color: ${c.text}; border-radius: 10px;
    padding: 0.85rem 1.1rem; font-size: 0.9rem;
    font-family: Inter, sans-serif; font-weight: 500;
    display: flex; align-items: center; gap: 0.5rem;
    max-width: 340px; box-shadow: 0 4px 16px rgba(0,0,0,0.12);
    animation: slideIn 0.3s ease; cursor: pointer;
    min-width: 240px;
  `;
  toast.innerHTML = `<span>${icons[type] || '•'}</span><span>${message}</span>`;
  toast.onclick = () => toast.remove();

  container.appendChild(toast);

  // Auto-remove after duration
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.4s';
    setTimeout(() => toast.remove(), 400);
  }, duration);
}

// CSS for slide-in animation (injected once)
const toastStyle = document.createElement('style');
toastStyle.textContent = `
  @keyframes slideIn {
    from { opacity: 0; transform: translateX(40px); }
    to   { opacity: 1; transform: translateX(0); }
  }
`;
document.head.appendChild(toastStyle);


/* ─────────────────────────────────────────
   3. TABLE SEARCH FILTER
   Filters any table rows by typed text
───────────────────────────────────────── */

/**
 * Attaches a live search filter to a table.
 * @param {string} inputId  - ID of the search <input> element
 * @param {string} tableId  - ID of the <table> element to filter
 */
function attachTableSearch(inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);

  if (!input || !table) return;

  input.addEventListener('input', function () {
    const query = this.value.toLowerCase().trim();
    const rows  = table.querySelectorAll('tbody tr');

    rows.forEach(row => {
      const text = row.textContent.toLowerCase();
      row.style.display = text.includes(query) ? '' : 'none';
    });

    // Show empty message if no rows visible
    const visible = [...rows].filter(r => r.style.display !== 'none');
    let noResultRow = table.querySelector('.no-result-row');

    if (visible.length === 0 && query !== '') {
      if (!noResultRow) {
        const cols = table.querySelectorAll('thead th').length;
        noResultRow = document.createElement('tr');
        noResultRow.className = 'no-result-row';
        noResultRow.innerHTML = `
          <td colspan="${cols}" style="text-align:center;padding:2rem;color:#9ca3af;">
            No results found for "<strong>${escapeHtml(query)}</strong>"
          </td>`;
        table.querySelector('tbody').appendChild(noResultRow);
      }
    } else if (noResultRow) {
      noResultRow.remove();
    }
  });
}

/** Escapes HTML to prevent XSS in search result display */
function escapeHtml(text) {
  return text.replace(/[&<>"']/g, m => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[m]));
}


/* ─────────────────────────────────────────
   4. CONFIRM DIALOG HELPER
───────────────────────────────────────── */

/**
 * Shows a styled confirmation dialog.
 * @param {string} message - Question to ask the user
 * @returns {boolean} - True if user confirmed
 */
function confirmAction(message) {
  return window.confirm(message);
}


/* ─────────────────────────────────────────
   5. DATE UTILITIES
───────────────────────────────────────── */

/** Returns today's date as YYYY-MM-DD */
function getTodayString() {
  return new Date().toISOString().slice(0, 10);
}

/** Formats a date string nicely: "2024-01-15" → "15 Jan 2024" */
function formatDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
}


/* ─────────────────────────────────────────
   6. FORM VALIDATION HELPERS
───────────────────────────────────────── */

/**
 * Validates a registration form before submission.
 * Returns true if valid, false + shows error if not.
 */
function validateRegistrationForm(formId) {
  const form       = document.getElementById(formId);
  const studentId  = form.querySelector('[name="student_id"]');
  const name       = form.querySelector('[name="name"]');
  const department = form.querySelector('[name="department"]');

  if (!studentId.value.trim()) {
    showToast('Please enter a Student ID.', 'warning');
    studentId.focus();
    return false;
  }

  if (!name.value.trim()) {
    showToast('Please enter the student name.', 'warning');
    name.focus();
    return false;
  }

  if (!department.value) {
    showToast('Please select a department.', 'warning');
    department.focus();
    return false;
  }

  return true;
}


/* ─────────────────────────────────────────
   7. AUTO-INITIALIZE ON PAGE LOAD
───────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', function () {

  // Auto-attach search to common table IDs
  attachTableSearch('searchInput', 'reportTable');
  attachTableSearch('attendanceSearch', 'attendanceTable');

  // Highlight current nav link
  const currentPath = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(link => {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
    }
  });

  // Set today's date as default in any date inputs without a value
  document.querySelectorAll('input[type="date"]').forEach(input => {
    if (!input.value) {
      input.value = getTodayString();
    }
  });

  console.log('[FaceAttend] main.js loaded ✓');
});
