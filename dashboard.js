/*
=============================================================
  dashboard.js — JavaScript for the Analytics Dashboard Page
  Handles: Chart rendering, date-wise attendance fetching
=============================================================
*/

/**
 * Draws a bar chart showing attendance count per student.
 * Data comes from the Python template variable injected as JSON.
 *
 * @param {Array} studentReport - Array of {name, total_present, attendance_percentage}
 */
function drawStudentBarChart(studentReport) {
  const canvas = document.getElementById('studentBarChart');
  if (!canvas || studentReport.length === 0) return;

  const labels = studentReport.map(s => s.name);
  const data   = studentReport.map(s => s.total_present);
  const pct    = studentReport.map(s => s.attendance_percentage);

  new Chart(canvas.getContext('2d'), {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Days Present',
        data: data,
        backgroundColor: labels.map((_, i) =>
          `hsl(${(i * 47) % 360}, 65%, 55%)`
        ),
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            afterLabel: (ctx) => `Attendance: ${pct[ctx.dataIndex]}%`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1 },
          grid: { color: '#f3f4f6' }
        },
        x: {
          grid: { display: false }
        }
      }
    }
  });
}


/**
 * Fetches attendance for a specific date via the JSON API
 * and re-renders a mini table below the date selector.
 *
 * @param {string} dateStr - Date in YYYY-MM-DD format
 */
function fetchAttendanceByDate(dateStr) {
  const tableBody = document.getElementById('dateTableBody');
  const countBadge = document.getElementById('dateCountBadge');

  if (!tableBody) return;

  tableBody.innerHTML = `
    <tr>
      <td colspan="5" style="text-align:center;padding:1.5rem;color:#9ca3af;">
        Loading...
      </td>
    </tr>`;

  fetch(`/api/attendance_json?date=${dateStr}`)
    .then(res => res.json())
    .then(records => {
      if (countBadge) countBadge.textContent = records.length + ' present';

      if (records.length === 0) {
        tableBody.innerHTML = `
          <tr>
            <td colspan="5" style="text-align:center;padding:2rem;color:#9ca3af;">
              No attendance records for ${dateStr}
            </td>
          </tr>`;
        return;
      }

      tableBody.innerHTML = records.map((r, i) => `
        <tr>
          <td>${i + 1}</td>
          <td><strong>${r.student_id}</strong></td>
          <td>${r.name}</td>
          <td>${r.department}</td>
          <td>${r.time}</td>
        </tr>
      `).join('');
    })
    .catch(() => {
      tableBody.innerHTML = `
        <tr>
          <td colspan="5" style="text-align:center;padding:1.5rem;color:#ef4444;">
            Failed to load records.
          </td>
        </tr>`;
    });
}


/* ── Auto-init on page load ── */
document.addEventListener('DOMContentLoaded', function () {

  // Date picker in dashboard → fetch records on change
  const datePicker = document.getElementById('dashDatePicker');
  if (datePicker) {
    datePicker.addEventListener('change', function () {
      fetchAttendanceByDate(this.value);
    });
    // Load today's records immediately
    fetchAttendanceByDate(datePicker.value);
  }

  console.log('[FaceAttend] dashboard.js loaded ✓');
});
