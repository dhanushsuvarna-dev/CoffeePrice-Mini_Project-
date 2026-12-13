document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("price-chart");
  if (!canvas) return;
  const sourceLabel = document.getElementById("chart-source-label");
  const typeSelect = document.getElementById("chart-type");
  const formSelect = document.getElementById("chart-form");
  const formControl = document.getElementById("chart-form-control");
  const daysSelect = document.getElementById("chart-days");
  const unitSelect = document.getElementById("price-unit");
  const message = document.getElementById("chart-message");
  let chart;
  let chartInitialized = false;

  const isKannada = () => document.documentElement.lang === "kn";
  const coffeeName = type => isKannada()
    ? (type === "Arabica" ? "ಅರೇಬಿಕಾ" : "ರೊಬಸ್ಟಾ")
    : type;
  const formName = form => isKannada()
    ? (form === "Parchment" ? "ಪಾರ್ಚ್‌ಮೆಂಟ್" : "ಚೆರಿ")
    : form;
  const unitName = multiplier => isKannada()
    ? (multiplier === 1 ? "1 ಕೆಜಿ" : "50 ಕೆಜಿ ಚೀಲ")
    : (multiplier === 1 ? "1 kg" : "50 kg bag");

  async function refreshChart() {
    const type = typeSelect.value;
    const days = daysSelect.value;
    const multiplier = Number(unitSelect.value);
    const unitLabel = unitName(multiplier);
    const international = days === "all";
    const longRange = international;
    const productForm = formSelect.value;
    const typeText = coffeeName(type);
    const formText = formName(productForm);
    sourceLabel.textContent = isKannada()
      ? (international ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮಾಸಿಕ ಇತಿಹಾಸ (CSV)" : "ಕರ್ನಾಟಕದ ಕಾಫಿ ಮಂಡಳಿ ದೈನಂದಿನ ವರದಿಗಳು")
      : (international ? "International monthly history (CSV)" : "Karnataka daily Coffee Board reports");
    message.textContent = isKannada() ? "ಬೆಲೆ ಚಾರ್ಟ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ…" : "Loading price chart…";
    try {
      if (typeof window.Chart !== "function") {
        throw new Error(isKannada()
          ? "ಚಾರ್ಟ್ ಲೈಬ್ರರಿ ಲೋಡ್ ಆಗಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಪುಟವನ್ನು ಮರುಲೋಡ್ ಮಾಡಿ."
          : "The chart library did not load. Check your internet connection and reload the page.");
      }
      const endpoint = international
        ? `/api/prices?type=${encodeURIComponent(type)}&days=${days}`
        : `/api/market-prices?market=KARNATAKA_RAW&type=${encodeURIComponent(type)}&form=${encodeURIComponent(productForm)}&days=${days}`;
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      let response;
      try {
        response = await fetch(endpoint, { signal: controller.signal });
      } catch (error) {
        if (controller.signal.aborted) {
          throw new Error(isKannada()
            ? "ಬೆಲೆ ಸರ್ವರ್ 15 ಸೆಕೆಂಡುಗಳಲ್ಲಿ ಉತ್ತರಿಸಲಿಲ್ಲ. ಸರ್ವರ್ ಮತ್ತು MySQL ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ."
            : "The price server did not respond within 15 seconds. Check that Flask and MySQL are running.");
        }
        throw error;
      } finally {
        clearTimeout(timeout);
      }
      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(payload?.error || (isKannada()
          ? `ಬೆಲೆ ಇತಿಹಾಸ ಲೋಡ್ ಆಗಲಿಲ್ಲ (HTTP ${response.status}).`
          : `Unable to load price history (HTTP ${response.status}).`));
      }
      if (!Array.isArray(payload)) {
        throw new Error(isKannada() ? "ಬೆಲೆ ಇತಿಹಾಸದ ಉತ್ತರ ಸರಿಯಾದ ರೂಪದಲ್ಲಿಲ್ಲ." : "The price history response is not a list.");
      }
      const rows = payload;
      if (chart) chart.destroy();
      let datasets;
      if (!international) {
        datasets = [{
          label: isKannada() ? "ಸರಾಸರಿ ಬೆಲೆ" : "Average price",
          data: rows.map(row => ((Number(row.low) + Number(row.high)) / 2) * multiplier),
          borderColor: "#4d704b",
          backgroundColor: "rgba(77,112,75,.18)",
          pointBackgroundColor: "#4d704b",
          pointBorderColor: "#fff",
          pointBorderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 0,
          pointHitRadius: 14,
          borderWidth: 3,
          tension: 0,
          segment: {
            borderColor: context => context.p1.parsed.y < context.p0.parsed.y
              ? "#b44840"
              : context.p1.parsed.y > context.p0.parsed.y ? "#287a38" : "#151515"
          },
          fill: true
        }];
      } else {
        const label = isKannada()
          ? `${typeText} ಅಂತರರಾಷ್ಟ್ರೀಯ ಐತಿಹಾಸಿಕ ಬೆಲೆ · ${unitLabel}ಗೆ`
          : `${typeText} international historical price per ${unitLabel}`;
        datasets = [{
          label,
          data: rows.map(row => row.price * multiplier),
          borderColor: "#4d704b",
          backgroundColor: "rgba(77,112,75,.12)",
          pointBackgroundColor: "#4d704b",
          pointBorderColor: "#fff",
          pointBorderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 0,
          pointHitRadius: 14,
          borderWidth: 3,
          tension: 0,
          segment: {
            borderColor: context => context.p1.parsed.y < context.p0.parsed.y
              ? "#b44840"
              : context.p1.parsed.y > context.p0.parsed.y ? "#287a38" : "#151515"
          },
          fill: true
        }];
      }
      chart = new Chart(canvas, {
        type: "line",
        data: {
          labels: rows.map(row => row.date),
          datasets
        },
        options: {
          font: { family: isKannada() ? "'Noto Serif Kannada', serif" : "'Poppins', sans-serif", size: isKannada() ? 14 : 12 },
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { display: true },
            tooltip: {
              callbacks: {
                title(items) {
                  if (!items.length) return "";
                  const date = new Date(`${items[0].label}T00:00:00`);
                  const options = international
                    ? { month: "long", year: "numeric" }
                    : { day: "2-digit", month: "short", year: "numeric" };
                  return new Intl.DateTimeFormat(isKannada() ? "kn-IN" : "en-IN", options).format(date);
                },
                label(context) {
                  if (!international) {
                    const row = rows[context.dataIndex];
                    const low = (row.low * multiplier).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    const high = (row.high * multiplier).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    const average = (((Number(row.low) + Number(row.high)) / 2) * multiplier).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    return isKannada()
                      ? `ಸರಾಸರಿ ₹${average}  ·  ಕನಿಷ್ಠ ₹${low}  ·  ಗರಿಷ್ಠ ₹${high}`
                      : `Average ₹${average}  ·  Low ₹${low}  ·  High ₹${high}`;
                  }
                  const value = Number(context.parsed.y).toLocaleString("en-IN", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                  });
                  return `${context.dataset.label}: ₹${value}`;
                }
              }
            }
          },
          scales: {
            x: {
              ticks: {
                autoSkip: true,
                maxTicksLimit: 12,
                callback(value) {
                  const label = this.getLabelForValue(value);
                  const date = new Date(`${label}T00:00:00`);
                  const options = international
                    ? { month: "short", year: "2-digit" }
                    : { day: "2-digit", month: "short" };
                  return new Intl.DateTimeFormat(isKannada() ? "kn-IN" : "en-IN", options).format(date);
                }
              }
            },
            y: { beginAtZero: false, title: { display: true, text: isKannada() ? `ಬೆಲೆ (ರೂ./${unitLabel})` : `Price (INR/${unitLabel})` } }
          }
        }
      });
      if (isKannada()) {
        message.textContent = rows.length
          ? (days === "7"
            ? `ಲಭ್ಯವಿರುವ ಇತ್ತೀಚಿನ ${rows.length} ಕರ್ನಾಟಕ ಕಾಫಿ ಮಂಡಳಿ ವರದಿಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.`
            : `${rows.length} ${international ? "ಮಾಸಿಕ ಅಂತರರಾಷ್ಟ್ರೀಯ CSV" : "ದೈನಂದಿನ ಕರ್ನಾಟಕ ಕಾಫಿ ಮಂಡಳಿ ವರದಿ"} ಬೆಲೆ ದಾಖಲೆಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.`)
          : international
            ? "ಈ ಅವಧಿಗೆ ಅಂತರರಾಷ್ಟ್ರೀಯ ಐತಿಹಾಸಿಕ CSV ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ."
            : "ಈ ಅವಧಿಗೆ ಕರ್ನಾಟಕದ ಕಚ್ಚಾ ಕಾಫಿ ಮಂಡಳಿ ಬೆಲೆ ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ.";
      } else {
        message.textContent = rows.length
          ? (days === "7"
            ? `Showing the latest ${rows.length} available Karnataka Coffee Board report(s).`
            : `Showing ${rows.length} ${international ? "monthly international CSV" : "daily Karnataka Coffee Board report"} price point(s).`)
          : international
            ? "No international historical CSV records are available for this period yet."
            : "No Karnataka raw Coffee Board price records are available for this period yet.";
      }
    } catch (error) {
      if (chart) {
        chart.destroy();
        chart = null;
      }
      message.textContent = error.message || (isKannada() ? "ಬೆಲೆ ಇತಿಹಾಸವನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." : "Unable to load price history.");
    }
  }

  function updateSourceControls() {
    const international = daysSelect.value === "all";
    formControl.hidden = international;
    sourceLabel.textContent = isKannada()
      ? (international ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮಾಸಿಕ ಇತಿಹಾಸ (CSV)" : "ಕರ್ನಾಟಕದ ಕಾಫಿ ಮಂಡಳಿ ದೈನಂದಿನ ವರದಿಗಳು")
      : (international ? "International monthly history (CSV)" : "Karnataka daily Coffee Board reports");
  }

  typeSelect.addEventListener("change", refreshChart);
  formSelect.addEventListener("change", refreshChart);
  daysSelect.addEventListener("change", () => {
    updateSourceControls();
    refreshChart();
  });
  unitSelect.addEventListener("change", refreshChart);
  document.addEventListener("coffeeprice:languagechange", () => {
    updateSourceControls();
    if (chartInitialized) refreshChart();
  });
  updateSourceControls();
  chartInitialized = true;
  refreshChart();
});
