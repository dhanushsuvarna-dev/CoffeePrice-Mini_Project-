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
    const longRange = days === "5y" || days === "all";
    const source = longRange ? "international" : "KARNATAKA_RAW";
    const productForm = formSelect.value;
    const typeText = coffeeName(type);
    const formText = formName(productForm);
    sourceLabel.textContent = isKannada()
      ? (longRange ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಐತಿಹಾಸಿಕ ಬೆಲೆಗಳು (CSV)" : "ಕರ್ನಾಟಕದ ಕಚ್ಚಾ ಬೆಲೆಗಳು (ಕಾಫಿ ಮಂಡಳಿ)")
      : (longRange ? "International historical prices (CSV)" : "Karnataka raw prices (Coffee Board)");
    try {
      const endpoint = longRange
        ? `/api/prices?type=${encodeURIComponent(type)}&days=${days}`
        : `/api/market-prices?market=${encodeURIComponent(source)}&type=${encodeURIComponent(type)}&form=${encodeURIComponent(productForm)}&days=${days}`;
      const response = await fetch(endpoint);
      if (!response.ok) throw new Error(isKannada() ? "ಬೆಲೆ ಇತಿಹಾಸವನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." : "Unable to load price history.");
      const rows = await response.json();
      if (chart) chart.destroy();
      let datasets;
      if (!longRange) {
        datasets = [
          {
            label: isKannada() ? `${typeText} ${formText} ಕನಿಷ್ಠ` : `${typeText} ${formText} low`,
            data: rows.map(row => row.low * multiplier),
            borderColor: "#b44840",
            backgroundColor: "rgba(180,72,64,.12)",
            pointBackgroundColor: "#b44840",
            pointRadius: 4,
            pointHoverRadius: 8,
            pointHitRadius: 14,
            borderWidth: 2.5,
            tension: .25
          },
          {
            label: isKannada() ? `${typeText} ${formText} ಗರಿಷ್ಠ` : `${typeText} ${formText} high`,
            data: rows.map(row => row.high * multiplier),
            borderColor: "#4d704b",
            backgroundColor: "rgba(77,112,75,.08)",
            pointBackgroundColor: "#4d704b",
            pointRadius: 4,
            pointHoverRadius: 8,
            pointHitRadius: 14,
            borderWidth: 2.5,
            tension: .25
          }
        ];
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
          pointRadius: 4,
          pointHoverRadius: 8,
          pointHitRadius: 14,
          borderWidth: 3,
          tension: .35,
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
          font: { family: isKannada() ? "'Noto Serif Kannada', serif" : "'Poppins', sans-serif" },
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { display: true },
            tooltip: {
              callbacks: {
                title(items) {
                  if (!items.length) return "";
                  const date = new Date(`${items[0].label}T00:00:00`);
                  const options = longRange
                    ? { month: "long", year: "numeric" }
                    : { day: "2-digit", month: "short", year: "numeric" };
                  return new Intl.DateTimeFormat(isKannada() ? "kn-IN" : "en-IN", options).format(date);
                },
                label(context) {
                  const value = Number(context.parsed.y).toLocaleString("en-IN", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                  });
                  return `${context.dataset.label}: ₹${value}`;
                },
                afterBody(items) {
                  if (!items.length) return "";
                  const row = rows[items[0].dataIndex];
                  const details = [];
                  if (source === "KARNATAKA_RAW") {
                    const low = (row.low * multiplier).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    const high = (row.high * multiplier).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    details.push(isKannada()
                      ? `ವರದಿಯ ಬೆಲೆ ವ್ಯಾಪ್ತಿ: ₹${low} – ₹${high}`
                      : `Reported range: ₹${low} – ₹${high}`);
                  }
                  return details;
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
                  const options = longRange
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
          ? `${rows.length} ${longRange ? "ಮಾಸಿಕ ಅಂತರರಾಷ್ಟ್ರೀಯ CSV" : "ದೈನಂದಿನ ಕರ್ನಾಟಕ ಕಚ್ಚಾ SQL"} ಬೆಲೆ ದಾಖಲೆಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.`
          : longRange
            ? "ಈ ಅವಧಿಗೆ ಅಂತರರಾಷ್ಟ್ರೀಯ ಐತಿಹಾಸಿಕ CSV ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ."
            : "ಈ ಅವಧಿಗೆ ಕರ್ನಾಟಕದ ಕಚ್ಚಾ ಕಾಫಿ ಮಂಡಳಿ ಬೆಲೆ ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ.";
      } else {
        message.textContent = rows.length
          ? `Showing ${rows.length} ${longRange ? "monthly international CSV" : "daily Karnataka raw SQL"} price point(s).`
          : longRange
            ? "No international historical CSV records are available for this period yet."
            : "No Karnataka raw Coffee Board price records are available for this period yet.";
      }
      updateSellSuggestion(rows, longRange, source);
    } catch (error) {
      message.textContent = isKannada() ? "ಬೆಲೆ ಇತಿಹಾಸವನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." : error.message;
    }
  }

  function updateSellSuggestion(rows, longRange, source) {
    const target = document.getElementById("sell-suggestion");
    if (!target) return;
    if (longRange) {
      target.textContent = isKannada()
        ? "ಮೇಲೆ ದೀರ್ಘಾವಧಿಯ ಬೆಲೆ ಇತಿಹಾಸವಿದೆ. ಇತ್ತೀಚಿನ ಪ್ರವೃತ್ತಿಗಾಗಿ 7 ಅಥವಾ 30 ದಿನಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ."
        : "Long-term history is shown above. Select 7 or 30 days for a recent trend signal.";
      return;
    }
    if (rows.length < 3) {
      target.textContent = isKannada()
        ? "ಬೆಲೆ ಪ್ರವೃತ್ತಿ ಸೂಚನೆ ತೋರಿಸಲು ಕನಿಷ್ಠ 3 ದಿನಗಳ ದಾಖಲೆಗಳು ಬೇಕು."
        : "At least 3 recorded days are needed before a trend signal can be shown.";
      return;
    }
    const midpoint = row => source === "KARNATAKA_RAW"
      ? (Number(row.low) + Number(row.high)) / 2
      : Number(row.price);
    const first = midpoint(rows[0]);
    const last = midpoint(rows[rows.length - 1]);
    const change = ((last - first) / first) * 100;
    if (change >= 2) {
      target.textContent = isKannada()
        ? `ಆಯ್ಕೆ ಮಾಡಿದ ಅವಧಿಯಲ್ಲಿ ಬೆಲೆಗಳು ${change.toFixed(1)}% ಏರಿವೆ. ಸ್ಥಳೀಯ ಖರೀದಿದಾರರ ಇತ್ತೀಚಿನ ದರಗಳನ್ನೂ ಪರಿಶೀಲಿಸಿ.`
        : `Recent prices have increased by ${change.toFixed(1)}% across the selected period. Consider checking current local buyer offers.`;
    } else if (change <= -2) {
      target.textContent = isKannada()
        ? `ಆಯ್ಕೆ ಮಾಡಿದ ಅವಧಿಯಲ್ಲಿ ಬೆಲೆಗಳು ${Math.abs(change).toFixed(1)}% ಇಳಿದಿವೆ. ಸ್ಥಳೀಯ ದರಗಳನ್ನು ಹೋಲಿಸಿ ಮತ್ತು ಮುಂದಿನ ನವೀಕರಣಗಳನ್ನು ಗಮನಿಸಿ.`
        : `Recent prices have decreased by ${Math.abs(change).toFixed(1)}% across the selected period. Compare local offers and monitor the next updates.`;
    } else {
      target.textContent = isKannada()
        ? "ಆಯ್ಕೆ ಮಾಡಿದ ಅವಧಿಯಲ್ಲಿ ಬೆಲೆಗಳು ಬಹುತೇಕ ಸ್ಥಿರವಾಗಿವೆ. ನಿರ್ಧಾರಕ್ಕೂ ಮೊದಲು ಖರೀದಿದಾರರ ದರಗಳನ್ನು ಹೋಲಿಸಿ."
        : "Prices have been relatively stable across the selected period. Compare buyer offers before deciding.";
    }
  }

  function updateSourceControls() {
    const longRange = daysSelect.value === "5y" || daysSelect.value === "all";
    formControl.hidden = longRange;
    sourceLabel.textContent = isKannada()
      ? (longRange ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಐತಿಹಾಸಿಕ ಬೆಲೆಗಳು (CSV)" : "ಕರ್ನಾಟಕದ ಕಚ್ಚಾ ಬೆಲೆಗಳು (ಕಾಫಿ ಮಂಡಳಿ)")
      : (longRange ? "International historical prices (CSV)" : "Karnataka raw prices (Coffee Board)");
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
    refreshChart();
  });
  updateSourceControls();
  refreshChart();
});
