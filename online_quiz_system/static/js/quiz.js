/* ============================================================
   quiz.js
   Handles the interactive quiz attempt page:
     - Countdown timer with auto-submit at 0
     - One-question-at-a-time navigation (Prev / Next / dots)
     - Highlight answered questions in the navigator
     - Progress bar
     - Confirm-before-submit modal
     - Prevent accidental double submission
   ============================================================ */

document.addEventListener("DOMContentLoaded", function () {
    const app = document.getElementById("quizApp");
    if (!app) return; // Not on the quiz page

    // ---- Read config from data-* attributes ----
    const durationMinutes = parseInt(app.dataset.duration, 10) || 10;
    const totalQuestions = parseInt(app.dataset.total, 10) || 0;

    const slides = document.querySelectorAll(".question-slide");
    const dots = document.querySelectorAll(".nav-dot");
    const prevBtn = document.getElementById("prevBtn");
    const nextBtn = document.getElementById("nextBtn");
    const submitBtn = document.getElementById("submitBtn");
    const submitBtnSide = document.getElementById("submitBtnSide");
    const progressBar = document.getElementById("progressBar");
    const timerEl = document.getElementById("timer");
    const form = document.getElementById("quizForm");

    let current = 0;         // index of the currently visible question
    let submitted = false;   // guard against double submission

    /* --------------------------------------------------------
       Navigation
    -------------------------------------------------------- */
    function showQuestion(index) {
        slides.forEach((slide, i) => slide.classList.toggle("d-none", i !== index));
        current = index;

        // Toggle Prev/Next/Submit visibility based on position.
        prevBtn.disabled = index === 0;
        const isLast = index === totalQuestions - 1;
        nextBtn.classList.toggle("d-none", isLast);
        submitBtn.classList.toggle("d-none", !isLast);

        updateNavigator();
    }

    function updateNavigator() {
        dots.forEach((dot, i) => {
            // Is this question answered? (any radio in that slide is checked)
            const answered = slides[i].querySelector("input.answer-input:checked") !== null;
            dot.classList.toggle("answered", answered && i !== current);
            dot.classList.toggle("current", i === current);
        });
        updateProgress();
    }

    function updateProgress() {
        const answeredCount = countAnswered();
        const pct = totalQuestions ? Math.round((answeredCount / totalQuestions) * 100) : 0;
        progressBar.style.width = pct + "%";
    }

    function countAnswered() {
        let count = 0;
        slides.forEach((slide) => {
            if (slide.querySelector("input.answer-input:checked")) count++;
        });
        return count;
    }

    // Prev / Next buttons
    prevBtn.addEventListener("click", () => { if (current > 0) showQuestion(current - 1); });
    nextBtn.addEventListener("click", () => { if (current < totalQuestions - 1) showQuestion(current + 1); });

    // Navigator dots jump directly to a question
    dots.forEach((dot) => {
        dot.addEventListener("click", () => showQuestion(parseInt(dot.dataset.goto, 10)));
    });

    // When any answer changes, refresh navigator highlighting
    document.querySelectorAll("input.answer-input").forEach((input) => {
        input.addEventListener("change", updateNavigator);
    });

    /* --------------------------------------------------------
       Submission (with confirm modal + double-submit guard)
    -------------------------------------------------------- */
    const confirmModalEl = document.getElementById("confirmModal");
    const confirmModal = confirmModalEl ? new bootstrap.Modal(confirmModalEl) : null;
    const answeredCountEl = document.getElementById("answeredCount");
    const confirmSubmitBtn = document.getElementById("confirmSubmit");

    function openConfirm() {
        if (answeredCountEl) answeredCountEl.textContent = countAnswered();
        if (confirmModal) confirmModal.show();
    }

    function doSubmit() {
        if (submitted) return;      // prevent multiple submissions
        submitted = true;
        // Disable buttons so the user cannot click twice.
        [submitBtn, submitBtnSide, confirmSubmitBtn].forEach((b) => { if (b) b.disabled = true; });
        form.submit();
    }

    // The two "Submit" buttons open the confirmation modal first.
    if (submitBtn) submitBtn.addEventListener("click", openConfirm);
    if (submitBtnSide) submitBtnSide.addEventListener("click", openConfirm);
    if (confirmSubmitBtn) confirmSubmitBtn.addEventListener("click", doSubmit);

    /* --------------------------------------------------------
       Countdown timer (auto-submit when it hits zero)
    -------------------------------------------------------- */
    let remaining = durationMinutes * 60; // seconds

    function renderTimer() {
        const m = Math.floor(remaining / 60);
        const s = remaining % 60;
        timerEl.textContent =
            String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
        // Turn red in the last minute.
        timerEl.classList.toggle("warning", remaining <= 60);
    }

    renderTimer();
    const timerInterval = setInterval(() => {
        remaining--;
        if (remaining <= 0) {
            clearInterval(timerInterval);
            remaining = 0;
            renderTimer();
            alert("Time is up! Your quiz will be submitted automatically.");
            doSubmit();      // auto-submit
            return;
        }
        renderTimer();
    }, 1000);

    /* --------------------------------------------------------
       Warn the student if they try to leave mid-exam
    -------------------------------------------------------- */
    window.addEventListener("beforeunload", (e) => {
        if (!submitted) {
            e.preventDefault();
            e.returnValue = "";
        }
    });

    // Initialise the first question view.
    showQuestion(0);
});
