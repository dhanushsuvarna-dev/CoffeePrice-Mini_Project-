document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("price-chart");
  if (!canvas) return;
  const typeSelect = document.getElementById("chart-type");
  const daysSelect = document.getElementById("chart-days");
  const unitSelect = document.getElementById("price-unit");
  const message = document.getElementById("chart-message");
  let chart;

  async function refreshChart() {
    const type = typeSelect.value;
    const days = daysSelect.value;
    const multiplier = Number(unitSelect.value);
    const unitLabel = multiplier === 1 ? "1 kg" : "50 kg bag";
    const longRange = days === "5y" || days === "all";
    try {
      const response = await fetch(`/api/prices?type=${encodeURIComponent(type)}&days=${days}`);
      if (!response.ok) throw new Error("Unable to load price history.");
      const rows = await response.json();
      if (chart) chart.destroy();
      chart = new Chart(canvas, {
        type: "line",
        data: {
          labels: rows.map(row => row.date),
          datasets: [{
            label: `${type} price per ${unitLabel}`,
            data: rows.map(row => row.price * multiplier),
            borderColor: "#a05b32",
            backgroundColor: "rgba(198,134,66,.12)",
            pointBackgroundColor: "#386641",
            pointBorderColor: "#fff",
            pointBorderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 8,
            pointHitRadius: 14,
            borderWidth: 3,
            tension: .35,
            fill: true
          }]
        },
        options: {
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
                  return new Intl.DateTimeFormat("en-IN", options).format(date);
                },
                label(context) {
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
            x: { ticks: { autoSkip: true, maxTicksLimit: 12 } },
            y: { beginAtZero: false, title: { display: true, text: `Price (INR/${unitLabel})` } }
          }
        }
      });
      message.textContent = rows.length
        ? `Showing ${rows.length} recorded price point(s).`
        : "No historical records for this period yet.";
      updateSellSuggestion(rows, longRange);
    } catch (error) {
      message.textContent = error.message;
    }
  }

  function updateSellSuggestion(rows, longRange) {
    const target = document.getElementById("sell-suggestion");
    if (!target) return;
    if (longRange) {
      target.textContent = "Long-term history is shown above. Select 7 or 30 days for a recent trend signal.";
      return;
    }
    if (rows.length < 3) {
      target.textContent = "At least 3 recorded days are needed before a trend signal can be shown.";
      return;
    }
    const first = Number(rows[0].price);
    const last = Number(rows[rows.length - 1].price);
    const change = ((last - first) / first) * 100;
    if (change >= 2) {
      target.textContent = `Recent prices have increased by ${change.toFixed(1)}% across the selected period. Consider checking current local buyer offers.`;
    } else if (change <= -2) {
      target.textContent = `Recent prices have decreased by ${Math.abs(change).toFixed(1)}% across the selected period. Compare local offers and monitor the next updates.`;
    } else {
      target.textContent = "Prices have been relatively stable across the selected period. Compare buyer offers before deciding.";
    }
  }

  typeSelect.addEventListener("change", refreshChart);
  daysSelect.addEventListener("change", refreshChart);
  unitSelect.addEventListener("change", refreshChart);
  refreshChart();
});
