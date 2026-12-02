let priceChart;
async function loadPriceChart() {
  const type = document.getElementById("coffee-type").value;
  const days = document.getElementById("days").value;
  const message = document.getElementById("chart-message");
  try {
    const response = await fetch(`/api/prices?type=${encodeURIComponent(type)}&days=${days}`);
    if (!response.ok) throw new Error("Could not load price history");
    const rows = await response.json();
    const canvas = document.getElementById("price-chart");
    if (priceChart) priceChart.destroy();
    priceChart = new Chart(canvas, {
      type: "line",
      data: {
        labels: rows.map(row => row.date),
        datasets: [{
          label: `${type} price per 50 kg bag`,
          data: rows.map(row => row.price * 50),
          borderWidth: 2,
          tension: 0.25,
          fill: false
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { display: true } },
        scales: { y: { beginAtZero: false, title: { display: true, text: "Price (INR/50 kg bag)" } } }
      }
    });
    message.textContent = rows.length ? "" : "No records for this period yet. Add verified prices to build the chart.";
  } catch (error) {
    message.textContent = error.message;
  }
}
document.addEventListener("DOMContentLoaded", () => {
  if (document.getElementById("price-chart")) {
    document.getElementById("coffee-type").addEventListener("change", loadPriceChart);
    document.getElementById("days").addEventListener("change", loadPriceChart);
    loadPriceChart();
  }
});
