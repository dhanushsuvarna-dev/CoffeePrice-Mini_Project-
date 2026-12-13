document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("future-price-chart");
  if (!canvas) return;

  const typeSelect = document.getElementById("future-type");
  const formSelect = document.getElementById("future-form");
  const unitSelect = document.getElementById("price-unit");
  const message = document.getElementById("future-chart-message");
  const latestDate = document.getElementById("future-latest-date");
  const currentPrice = document.getElementById("future-current-price");
  const tomorrowPrice = document.getElementById("future-tomorrow-price");
  const tomorrowDate = document.getElementById("future-tomorrow-date");
  const sevenDayPrice = document.getElementById("future-seven-day-price");
  const sevenDayDate = document.getElementById("future-seven-day-date");
  const tableBody = document.getElementById("future-price-rows");
  const methodNote = document.getElementById("future-method-note");
  const localViewButton = document.getElementById("future-view-local");
  const internationalViewButton = document.getElementById("future-view-international");
  const localSummary = document.querySelector(".future-summary");
  const localTableSection = document.querySelector(".future-table-section");
  const recommendation = document.getElementById("future-recommendation");
  const recommendationTitle = document.getElementById("future-recommendation-title");
  const recommendationText = document.getElementById("future-recommendation-text");
  const internationalContext = document.getElementById("international-context");
  const internationalPanel = document.querySelector(".international-outlook-panel");
  const localDisclaimer = document.getElementById("future-disclaimer");
  const chartHeading = document.querySelector(".future-panel .trend-heading h3");
  const chartCaption = document.getElementById("shared-chart-caption");
  const internationalMessage = document.getElementById("international-message");
  const internationalMae = document.getElementById("international-mae");
  const internationalNaiveMae = document.getElementById("international-naive-mae");
  const internationalOrigins = document.getElementById("international-origins");
  const seasonalityRows = document.getElementById("seasonality-rows");
  let chart;
  let requestNumber = 0;
  let activeView = "local";
  let latestLocalPayload;
  let latestInternationalPayload;

  const isKannada = () => document.documentElement.lang === "kn";
  const multiplier = () => Number(unitSelect.value);
  const unitText = () => multiplier() === 1
    ? (isKannada() ? "/ಕೆಜಿ" : "/kg")
    : (isKannada() ? "/50 ಕೆಜಿ ಚೀಲ" : "/50 kg bag");
  const money = value => `₹${(Number(value) * multiplier()).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}${unitText()}`;
  const internationalMoney = value => `₹${Number(value).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}/kg`;
  const setPriceDirection = (element, amount, reference) => {
    element.classList.remove("price-up", "price-down", "price-steady");
    const change = Number(amount) - Number(reference);
    element.classList.add(change > 0 ? "price-up" : change < 0 ? "price-down" : "price-steady");
  };
  const formatDate = (value, options = { day: "2-digit", month: "short" }) => {
    const [year, month, day] = value.split("-").map(Number);
    return new Intl.DateTimeFormat(isKannada() ? "kn-IN" : "en-IN", options)
      .format(new Date(year, month - 1, day));
  };

  function renderTable(rows) {
    tableBody.replaceChildren();
    let previousPrice = Number(latestLocalPayload?.latest_midpoint_inr_per_kg);
    rows.forEach(row => {
      const tr = document.createElement("tr");
      const dateCell = document.createElement("td");
      dateCell.textContent = formatDate(row.date, { weekday: "short", day: "2-digit", month: "short" });
      const priceCell = document.createElement("td");
      priceCell.textContent = money(row.price_per_kg);
      const priceChange = Number(row.price_per_kg) - previousPrice;
      const movementClass = priceChange < 0 ? "price-down" : priceChange > 0 ? "price-up" : "price-steady";
      priceCell.className = movementClass;
      const changeCell = document.createElement("td");
      const change = Number(row.change_from_current_percent);
      changeCell.textContent = `${change > 0 ? "+" : ""}${change.toFixed(2)}%`;
      changeCell.className = movementClass;
      const actionCell = document.createElement("td");
      const badge = document.createElement("span");
      const isSell = row.recommendation === "SELL";
      badge.className = `forecast-badge ${isSell ? "sell" : "hold"}`;
      badge.textContent = isSell
        ? (isKannada() ? "ಮಾರಾಟ" : "Sell")
        : (isKannada() ? "ಕಾಯಿರಿ" : "Hold");
      actionCell.appendChild(badge);
      tr.append(dateCell, priceCell, changeCell, actionCell);
      tableBody.appendChild(tr);
      previousPrice = Number(row.price_per_kg);
    });
  }

  function renderChart(payload) {
    if (typeof window.Chart !== "function") {
      throw new Error(isKannada()
        ? "ಚಾರ್ಟ್ ಲೈಬ್ರರಿ ಲೋಡ್ ಆಗಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಪುಟವನ್ನು ಮರುಲೋಡ್ ಮಾಡಿ."
        : "The chart library did not load. Check your internet connection and reload the page.");
    }
    if (chart) chart.destroy();
    const labels = payload.chart.map(point => point.date);
    const scale = multiplier();
    const values = payload.chart.map(point => Number(point.price_per_kg) * scale);
    chart = new Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: isKannada() ? "ಕರ್ನಾಟಕದ ಅಂದಾಜು ಬೆಲೆ" : "Estimated Karnataka price",
            data: values,
            borderColor: "#4d704b",
            backgroundColor: "transparent",
            pointRadius: 0,
            pointHoverRadius: 0,
            pointHitRadius: 12,
            borderWidth: 3,
            tension: 0,
            fill: false,
            segment: {
              borderColor: context => context.p1.parsed.y < context.p0.parsed.y
                ? "#b44840"
                : context.p1.parsed.y > context.p0.parsed.y ? "#287a38" : "#151515",
              backgroundColor: context => context.p1.parsed.y < context.p0.parsed.y ? "rgba(180,72,64,.10)" : "rgba(77,112,75,.10)",
            },
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        font: { family: isKannada() ? "'Noto Serif Kannada', serif" : "'Poppins', sans-serif", size: isKannada() ? 14 : 12 },
        plugins: {
          tooltip: {
            callbacks: {
              title(items) {
                return items.length ? formatDate(items[0].label, { weekday: "long", day: "2-digit", month: "long", year: "numeric" }) : "";
              },
              label(context) {
                const row = payload.chart[context.dataIndex];
                const text = isKannada() ? "ಅಂದಾಜು" : "Estimate";
                return `${row.kind === "current" ? context.dataset.label : text}: ₹${Number(context.parsed.y).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}${unitText()}`;
              },
            },
          },
        },
        scales: {
          x: {
            ticks: {
              maxTicksLimit: 8,
              callback(value) {
                return formatDate(this.getLabelForValue(value), { day: "2-digit", month: "short" });
              },
            },
          },
          y: {
            beginAtZero: false,
            title: {
              display: true,
              text: isKannada() ? `ಬೆಲೆ (ರೂ. ${unitText()})` : `Price (INR ${unitText()})`,
            },
          },
        },
      },
    });
  }

  function renderInternational(payload) {
    if (typeof window.Chart !== "function") throw new Error("Chart.js did not load.");
    if (chart) chart.destroy();
    chart = new Chart(canvas, {
      type: "line",
      data: {
        labels: payload.forecast.map(item => item.month),
        datasets: [{
          label: isKannada() ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮಾಸಿಕ ಅಂದಾಜು" : "International monthly estimate",
          data: payload.forecast.map(item => Number(item.price_inr_per_kg)),
          borderColor: "#4d704b",
          backgroundColor: "transparent",
          borderWidth: 3,
          pointRadius: 0,
          pointHoverRadius: 4,
          tension: 0,
          fill: false,
          segment: {
            borderColor: context => context.p1.parsed.y < context.p0.parsed.y
              ? "#b44840"
              : context.p1.parsed.y > context.p0.parsed.y ? "#287a38" : "#151515",
            backgroundColor: context => context.p1.parsed.y < context.p0.parsed.y ? "rgba(180,72,64,.10)" : "rgba(77,112,75,.10)",
          },
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        font: { family: isKannada() ? "'Noto Serif Kannada', serif" : "'Poppins', sans-serif", size: isKannada() ? 14 : 12 },
        plugins: {
          tooltip: { callbacks: {
            title(items) { return items.length ? formatDate(items[0].label, { month: "long", year: "numeric" }) : ""; },
            label(context) { return `${context.dataset.label}: ${internationalMoney(context.parsed.y)}`; },
          } },
        },
        scales: {
          x: { ticks: { maxTicksLimit: 8, callback(value) { return formatDate(this.getLabelForValue(value), { month: "short", year: "2-digit" }); } } },
          y: { beginAtZero: false, title: { display: true, text: isKannada() ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಬೆಲೆ (ರೂ./ಕೆಜಿ)" : "International price (INR/kg)" } },
        },
      },
    });

    const monthNames = isKannada()
      ? ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"]
      : ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
    const currentMonthPattern = payload.seasonality[new Date().getMonth()];
    if (currentMonthPattern) {
      internationalContext.textContent = isKannada()
        ? `ಈ ತಿಂಗಳ ಅಂತರರಾಷ್ಟ್ರೀಯ ಇತಿಹಾಸ: ${currentMonthPattern.observations} ಹಿಂದಿನ ತಿಂಗಳುಗಳಲ್ಲಿ ${currentMonthPattern.up_months} ಬಾರಿ ಏರಿಕೆ; ಸಾಮಾನ್ಯ ಚಲನೆ ${currentMonthPattern.average_absolute_change_percent}%. ಇದು ಕರ್ನಾಟಕದ ಮುನ್ಸೂಚನೆಗೆ ಸೇರಿಸಿದ ಅಂಶವಲ್ಲ.`
        : `Long-term international history for ${monthNames[currentMonthPattern.month - 1]}: prices rose ${currentMonthPattern.up_months} of ${currentMonthPattern.observations} times; typical movement was ${currentMonthPattern.average_absolute_change_percent}%. This is context, not part of the Karnataka price calculation.`;
    }
    seasonalityRows.replaceChildren();
    payload.seasonality.forEach(item => {
      const row = document.createElement("tr");
      const values = [
        monthNames[item.month - 1],
        `${item.average_change_percent > 0 ? "+" : ""}${item.average_change_percent}%`,
        `${item.average_absolute_change_percent}%`,
        isKannada()
          ? `${item.up_months} ಏರಿಕೆ / ${item.down_months} ಇಳಿಕೆ (${item.observations})`
          : `${item.up_months} up / ${item.down_months} down (${item.observations})`,
      ];
      values.forEach((value, index) => {
        const cell = document.createElement("td");
        cell.textContent = value;
        if (index === 1) {
          const change = Number(item.average_change_percent);
          cell.className = change > 0 ? "price-up" : change < 0 ? "price-down" : "price-steady";
        }
        row.appendChild(cell);
      });
      seasonalityRows.appendChild(row);
    });
    internationalMae.textContent = payload.backtest_mae_inr_per_kg === null ? "—" : internationalMoney(payload.backtest_mae_inr_per_kg);
    internationalNaiveMae.textContent = payload.seasonal_naive_mae_inr_per_kg === null ? "—" : internationalMoney(payload.seasonal_naive_mae_inr_per_kg);
    internationalOrigins.textContent = payload.backtest_origins;
    const start = formatDate(payload.history_start, { month: "short", year: "numeric" });
    const end = formatDate(payload.history_end, { month: "short", year: "numeric" });
    const forecastStart = formatDate(payload.forecast_start, { month: "short", year: "numeric" });
    const forecastEnd = formatDate(payload.forecast_end, { month: "short", year: "numeric" });
    internationalMessage.textContent = isKannada()
      ? `${start} ರಿಂದ ${end} ವರೆಗೆ ${payload.history_months} ಮಾಸಿಕ ದಾಖಲೆಗಳು · ಮುಂದಿನ ಮುನ್ಸೂಚನೆ: ${forecastStart}–${forecastEnd} · ${payload.months_behind_current ? `ಇತ್ತೀಚಿನ ದತ್ತಾಂಶ ${payload.months_behind_current} ತಿಂಗಳು ಹಳೆಯದು` : "ದತ್ತಾಂಶ ಇತ್ತೀಚಿನದು"}`
      : `${payload.history_months} monthly observations from ${start} to ${end} · Forecast: ${forecastStart}–${forecastEnd} · ${payload.months_behind_current ? `History is ${payload.months_behind_current} completed month(s) behind` : "History is current through the previous month"}`;
  }

  function showView(view) {
    activeView = view;
    const isInternational = view === "international";
    localViewButton.classList.toggle("active", !isInternational);
    internationalViewButton.classList.toggle("active", isInternational);
    localViewButton.setAttribute("aria-selected", String(!isInternational));
    internationalViewButton.setAttribute("aria-selected", String(isInternational));
    localSummary.hidden = isInternational;
    localTableSection.hidden = isInternational;
    recommendation.hidden = isInternational;
    internationalPanel.hidden = !isInternational;
    localDisclaimer.hidden = isInternational;
    chartHeading.textContent = isInternational
      ? (isKannada() ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮಾಸಿಕ ಬೆಲೆ ಮಾದರಿ" : "International monthly price pattern")
      : (isKannada() ? "ಮುಂದಿನ 7 ದಿನಗಳ ಕರ್ನಾಟಕ ಬೆಲೆ" : "Karnataka price for the next 7 days");
    chartCaption.textContent = isInternational
      ? (isKannada() ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಬೆಲೆ ಪ್ರತಿ ಕೆಜಿಗೆ. ಹಸಿರು ರೇಖೆ ಏರಿಕೆಯನ್ನು, ಕೆಂಪು ರೇಖೆ ಇಳಿಕೆಯನ್ನು ತೋರಿಸುತ್ತದೆ." : "International reference price per kg. Solid green means rising; solid red means falling.")
      : (isKannada() ? "50 ಕೆಜಿ ಚೀಲಕ್ಕೆ ಕರ್ನಾಟಕದ ಅಂದಾಜು ಬೆಲೆ. ಹಸಿರು ರೇಖೆ ಏರಿಕೆಯನ್ನು, ಕೆಂಪು ರೇಖೆ ಇಳಿಕೆಯನ್ನು ತೋರಿಸುತ್ತದೆ." : `Estimated Karnataka price per ${multiplier() === 1 ? "kg" : "50 kg bag"}. Solid green means rising; solid red means falling.`);
    if (isInternational && latestInternationalPayload) renderInternational(latestInternationalPayload);
    if (!isInternational && latestLocalPayload) renderChart(latestLocalPayload);
  }

  function renderRecommendation(payload) {
    const sellDays = payload.forecast.filter(day => day.recommendation === "SELL");
    const isSell = sellDays.length > 0;
    recommendation.classList.toggle("sell", Boolean(isSell));
    recommendation.classList.toggle("hold", !isSell);
    recommendationTitle.textContent = isSell
      ? (isKannada() ? "ಸಲಹೆ: ಮಾರಾಟದ ದರಗಳನ್ನು ಹೋಲಿಸಿ" : "Suggestion: Compare selling offers")
      : (isKannada() ? "ಸಲಹೆ: ಕಾಯಿರಿ" : "Suggestion: Hold");
    recommendationText.textContent = isSell
      ? (isKannada() ? `ಮುಂದಿನ 7 ದಿನಗಳಲ್ಲಿ ${sellDays.length} ದಿನಕ್ಕೆ ಅಂದಾಜು ಇಳಿಕೆ ಕಾಣುತ್ತದೆ. ಖರೀದಿದಾರರ ದರಗಳನ್ನು ಹೋಲಿಸಿ; ಇದು ಖಚಿತ ಸಲಹೆಯಲ್ಲ.` : `The model estimates a larger-than-usual fall on ${sellDays.length} of the next 7 days. Compare buyer offers; this is only a suggestion.`)
      : (isKannada() ? "7 ದಿನಗಳಲ್ಲಿ ಹಿಂದಿನ ಮುನ್ಸೂಚನೆಯ ಸಾಮಾನ್ಯ ವ್ಯತ್ಯಾಸಕ್ಕಿಂತ ಹೆಚ್ಚಿನ ಇಳಿಕೆ ಕಾಣುತ್ತಿಲ್ಲ. ನಿರ್ಧಾರಕ್ಕೂ ಮೊದಲು ಖರೀದಿದಾರರ ದರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ." : "No 7-day fall larger than the usual difference in past forecasts is predicted. Check buyer offers before deciding.");
  }

  async function refreshInternational() {
    try {
      const response = await fetch(`/api/international-seasonality?type=${encodeURIComponent(typeSelect.value)}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Unable to load international outlook.");
      latestInternationalPayload = payload;
      if (activeView === "international") renderInternational(payload);
    } catch (error) {
      if (activeView === "international" && chart) { chart.destroy(); chart = null; }
      internationalMessage.textContent = error.message || (isKannada() ? "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮುನ್ಸೂಚನೆ ಲಭ್ಯವಿಲ್ಲ." : "International outlook unavailable.");
      internationalMae.textContent = internationalNaiveMae.textContent = internationalOrigins.textContent = "—";
      seasonalityRows.replaceChildren();
    }
  }

  async function refresh() {
    const thisRequest = ++requestNumber;
    message.textContent = isKannada() ? "7 ದಿನಗಳ ಮುನ್ಸೂಚನೆ ಲೋಡ್ ಆಗುತ್ತಿದೆ…" : "Loading the 7-day outlook…";
    try {
      const params = new URLSearchParams({ type: typeSelect.value, form: formSelect.value });
      const response = await fetch(`/api/future-price?${params.toString()}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Unable to calculate the forecast.");
      if (thisRequest !== requestNumber) return;

      const tomorrow = payload.forecast[0];
      const sevenDays = payload.forecast[payload.forecast.length - 1];
      const latest = formatDate(payload.latest_report_date, { day: "2-digit", month: "short", year: "numeric" });
      latestDate.textContent = isKannada() ? `ವರದಿ ದಿನಾಂಕ: ${latest}` : `Report date: ${latest}`;
      currentPrice.textContent = money(payload.latest_midpoint_inr_per_kg);
      tomorrowPrice.textContent = money(tomorrow.price_per_kg);
      tomorrowDate.textContent = formatDate(tomorrow.date, { weekday: "long", day: "2-digit", month: "short" });
      sevenDayPrice.textContent = money(sevenDays.price_per_kg);
      sevenDayDate.textContent = formatDate(sevenDays.date, { weekday: "long", day: "2-digit", month: "short" });
      setPriceDirection(tomorrowPrice, tomorrow.price_per_kg, payload.latest_midpoint_inr_per_kg);
      setPriceDirection(sevenDayPrice, sevenDays.price_per_kg, payload.latest_midpoint_inr_per_kg);
      const [coffee, form] = [typeSelect.selectedOptions[0].textContent, formSelect.selectedOptions[0].textContent];
      message.textContent = isKannada()
        ? `${coffee} ${form} · ${payload.history_reports} ವರದಿ ದಾಖಲೆಗಳು · ${payload.backtest_origins} ಹಿಂದಿನ 7 ದಿನಗಳ ಪರಿಶೀಲನೆಗಳು`
        : `${coffee} ${form} · ${payload.history_reports} report observations · ${payload.backtest_origins} rolling 7-day checks`;
      methodNote.textContent = isKannada()
        ? `ಇತ್ತೀಚಿನ ಕಾಫಿ ಮಂಡಳಿ ವರದಿಗಳ ಆಧಾರಿತ ಅಂದಾಜು. ಸಲಹೆ ನೀಡುವ ಮೊದಲು ಮಾದರಿಯ ಹಿಂದಿನ ಅಂದಾಜುಗಳು ಎಷ್ಟು ವ್ಯತ್ಯಾಸವಾಗಿದ್ದವು ಎಂದು ಪರಿಗಣಿಸಲಾಗಿದೆ.`
        : `Estimate based on recent Coffee Board reports. The suggestion also considers how far past estimates differed from actual prices.`;
      latestLocalPayload = payload;
      renderTable(payload.forecast);
      renderRecommendation(payload);
      if (activeView === "local") renderChart(payload);
    } catch (error) {
      if (thisRequest !== requestNumber) return;
      if (chart && activeView === "local") {
        chart.destroy();
        chart = null;
      }
      latestDate.textContent = "—";
      currentPrice.textContent = "—";
      tomorrowPrice.textContent = sevenDayPrice.textContent = "—";
      tomorrowDate.textContent = sevenDayDate.textContent = "—";
      tableBody.replaceChildren();
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 4;
      cell.textContent = error.message || (isKannada() ? "ಮುನ್ಸೂಚನೆ ಲಭ್ಯವಿಲ್ಲ." : "Forecast unavailable.");
      row.appendChild(cell);
      tableBody.appendChild(row);
      message.textContent = error.message || (isKannada() ? "ಮುನ್ಸೂಚನೆ ಲಭ್ಯವಿಲ್ಲ." : "Forecast unavailable.");
    }
  }

  typeSelect.addEventListener("change", refresh);
  formSelect.addEventListener("change", refresh);
  unitSelect.addEventListener("change", refresh);
  unitSelect.addEventListener("change", refreshInternational);
  typeSelect.addEventListener("change", refreshInternational);
  localViewButton.addEventListener("click", () => showView("local"));
  internationalViewButton.addEventListener("click", () => showView("international"));
  document.addEventListener("coffeeprice:languagechange", refresh);
  document.addEventListener("coffeeprice:languagechange", refreshInternational);
  document.addEventListener("coffeeprice:languagechange", () => showView(activeView));
  showView("local");
  refresh();
  refreshInternational();
});
