/* ============================================================
   dashboard.js
   Draws the performance charts using Chart.js:
     1. Doughnut chart on the result page (correct / wrong / skipped)
     2. Line chart on the "My Results" page (percentage over time)
   Chart.js is loaded from a CDN in base.html before this file.
   ============================================================ */

document.addEventListener("DOMContentLoaded", function () {

    /* --------------------------------------------------------
       1) RESULT PAGE - doughnut chart
       Reads correct/wrong/unattempted from data-* attributes.
    -------------------------------------------------------- */
    const resultCanvas = document.getElementById("resultChart");
    if (resultCanvas && typeof Chart !== "undefined") {
        const correct = parseInt(resultCanvas.dataset.correct, 10) || 0;
        const wrong = parseInt(resultCanvas.dataset.wrong, 10) || 0;
        const unattempted = parseInt(resultCanvas.dataset.unattempted, 10) || 0;

        new Chart(resultCanvas, {
            type: "doughnut",
            data: {
                labels: ["Correct", "Wrong", "Unattempted"],
                datasets: [{
                    data: [correct, wrong, unattempted],
                    backgroundColor: ["#22c55e", "#ef4444", "#cbd5e1"],
                    borderWidth: 2,
                    borderColor: "#ffffff"
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: "bottom" }
                }
            }
        });
    }

    /* --------------------------------------------------------
       2) MY RESULTS PAGE - line chart (trend)
       Reads a JSON blob from the #trendData <script> element.
    -------------------------------------------------------- */
    const trendCanvas = document.getElementById("trendChart");
    const trendDataEl = document.getElementById("trendData");
    if (trendCanvas && trendDataEl && typeof Chart !== "undefined") {
        let parsed = { labels: [], scores: [] };
        try {
            parsed = JSON.parse(trendDataEl.textContent);
        } catch (err) {
            console.log("[v0] Could not parse trend data:", err);
        }

        new Chart(trendCanvas, {
            type: "line",
            data: {
                labels: parsed.labels,
                datasets: [{
                    label: "Percentage (%)",
                    data: parsed.scores,
                    fill: true,
                    backgroundColor: "rgba(79, 70, 229, 0.12)",
                    borderColor: "#4f46e5",
                    tension: 0.3,
                    pointBackgroundColor: "#4f46e5",
                    pointRadius: 4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 100, ticks: { callback: (v) => v + "%" } }
                },
                plugins: { legend: { display: false } }
            }
        });
    }
});
