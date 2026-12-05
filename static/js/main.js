const menuToggle = document.getElementById("menuToggle");
const navLinks = document.querySelector(".nav-links");
if (menuToggle && navLinks) {
  menuToggle.addEventListener("click", () => navLinks.classList.toggle("open"));
}

// Set the report date to today when the date field is empty.
const dateInput = document.querySelector('input[name="item_date"]');
if (dateInput && !dateInput.value) {
  dateInput.value = new Date().toISOString().slice(0, 10);
}

// Small client-side confirmation before submitting a report.
const reportForm = document.getElementById("reportForm");
if (reportForm) {
  reportForm.addEventListener("submit", (event) => {
    if (!reportForm.checkValidity()) {
      event.preventDefault();
      reportForm.reportValidity();
    }
  });
}

// Automatically hide flash messages after a few seconds.
document.querySelectorAll(".flash").forEach((message) => {
  window.setTimeout(() => {
    message.style.opacity = "0";
    window.setTimeout(() => message.remove(), 350);
  }, 4500);
});
