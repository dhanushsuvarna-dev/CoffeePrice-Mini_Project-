function calculatePrice() {

    let bagCount = Number(document.getElementById("quantity").value);
    let price = Number(document.getElementById("price").value);
    let coffeeType = document.getElementById("coffeeType").value;

    let result = document.getElementById("result");

    // Restart the pop animation on every click
    result.classList.remove("pop", "error");
    void result.offsetWidth;

    if (
        document.getElementById("quantity").value.trim() === "" ||
        document.getElementById("price").value.trim() === "" ||
        !Number.isInteger(bagCount) ||
        !Number.isFinite(price) ||
        bagCount <= 0 ||
        price <= 0
    ) {
        result.innerText = "Enter a whole number of bags and a valid price per bag.";
        result.classList.add("error", "pop");
        return;
    }

    let total = bagCount * price;

    result.innerText =
        coffeeType + " estimated value for " + bagCount + " bag(s): ₹" +
        total.toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    result.classList.add("pop");
}

// Fade-in sections as they scroll into view
const revealItems = document.querySelectorAll(".reveal");

if ("IntersectionObserver" in window) {
    const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("visible");
                revealObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12 });

    revealItems.forEach((el, i) => {
        el.style.transitionDelay = (i % 3) * 90 + "ms";
        revealObserver.observe(el);
    });
} else {
    revealItems.forEach((el) => el.classList.add("visible"));
}

// Highlight the nav link of the section currently in view
const navLinks = document.querySelectorAll("nav a");
const sections = Array.from(navLinks)
    .map((link) => link.hash ? document.querySelector(link.hash) : null)
    .filter(Boolean);

function updateActiveNav() {
    let current = null;
    sections.forEach((section) => {
        if (section.getBoundingClientRect().top <= window.innerHeight * 0.4) {
            current = section.id;
        }
    });
    navLinks.forEach((link) => {
        link.classList.toggle("active", Boolean(current) && link.hash === "#" + current);
    });
}

window.addEventListener("scroll", updateActiveNav, { passive: true });
updateActiveNav();

// Small English/Kannada text toggle for the main dashboard.
document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("language-toggle");
  if (!toggle) return;
  let kannada = false;
  toggle.addEventListener("click", () => {
    kannada = !kannada;
    document.querySelectorAll("[data-en][data-kn]").forEach((node) => {
      node.textContent = kannada ? node.dataset.kn : node.dataset.en;
    });
    toggle.textContent = kannada ? "English" : "ಕನ್ನಡ";
    document.documentElement.lang = kannada ? "kn" : "en";
  });
});

document.addEventListener("DOMContentLoaded", () => {
  const unitSelect = document.getElementById("price-unit");
  if (!unitSelect) return;

  function updateDisplayedPrices() {
    const multiplier = Number(unitSelect.value);
    const unitLabel = multiplier === 1 ? "1 kg" : "50 kg bag";

    document.querySelectorAll("[data-price-low-per-kg][data-price-high-per-kg]").forEach((node) => {
      const lowPerKg = Number(node.dataset.priceLowPerKg);
      const highPerKg = Number(node.dataset.priceHighPerKg);
      if (!Number.isFinite(lowPerKg) || !Number.isFinite(highPerKg)) return;
      const low = lowPerKg * multiplier;
      const high = highPerKg * multiplier;
      const format = (amount) => "₹" + amount.toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      });
      node.textContent = low === high ? format(low) : `${format(low)} – ${format(high)}`;
    });

    document.querySelectorAll("[data-price-unit-label]").forEach((node) => {
      const description = node.dataset.priceUnitLabel === "range"
        ? "Karnataka price range"
        : "ICO indicator";
      node.textContent = `${description} per ${unitLabel}`;
    });
    document.querySelectorAll("[data-price-unit-heading]").forEach((node) => {
      node.textContent = `Price per ${unitLabel}`;
    });
  }

  unitSelect.addEventListener("change", updateDisplayedPrices);
  updateDisplayedPrices();
});
