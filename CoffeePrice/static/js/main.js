const COFFEE_KN = {
  Arabica: "ಅರೇಬಿಕಾ",
  Robusta: "ರೊಬಸ್ಟಾ"
};

function currentLanguage() {
  return document.documentElement.lang === "kn" ? "kn" : "en";
}

function applyLanguage(language, save = true) {
  const lang = language === "kn" ? "kn" : "en";
  document.documentElement.lang = lang;

  document.querySelectorAll("[data-en][data-kn]").forEach((node) => {
    node.textContent = lang === "kn" ? node.dataset.kn : node.dataset.en;
  });
  document.querySelectorAll("[data-en-placeholder][data-kn-placeholder]").forEach((node) => {
    node.placeholder = lang === "kn" ? node.dataset.knPlaceholder : node.dataset.enPlaceholder;
  });
  document.querySelectorAll("[data-en-aria][data-kn-aria]").forEach((node) => {
    node.setAttribute("aria-label", lang === "kn" ? node.dataset.knAria : node.dataset.enAria);
  });
  document.querySelectorAll("[data-en-alt][data-kn-alt]").forEach((node) => {
    node.alt = lang === "kn" ? node.dataset.knAlt : node.dataset.enAlt;
  });
  document.querySelectorAll("[data-report-date]").forEach((node) => {
    const date = new Date(`${node.dataset.reportDate}T00:00:00`);
    node.textContent = new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-IN", {
      day: "2-digit", month: "short", year: "numeric"
    }).format(date);
  });

  const toggle = document.getElementById("language-toggle");
  if (toggle) toggle.textContent = lang === "kn" ? "English" : "ಕನ್ನಡ";
  if (save) localStorage.setItem("coffeeprice-language", lang);

  document.dispatchEvent(new CustomEvent("coffeeprice:languagechange", {
    detail: { language: lang }
  }));
}

function calculatePrice() {
  const quantityInput = document.getElementById("quantity");
  const priceInput = document.getElementById("price");
  const coffeeType = document.getElementById("coffeeType").value;
  const bagCount = Number(quantityInput.value);
  const price = Number(priceInput.value);
  const result = document.getElementById("result");
  const kannada = currentLanguage() === "kn";

  result.classList.remove("pop", "error");
  void result.offsetWidth;
  result.dataset.hasCalculation = "true";

  if (
    quantityInput.value.trim() === "" ||
    priceInput.value.trim() === "" ||
    !Number.isInteger(bagCount) ||
    !Number.isFinite(price) ||
    bagCount <= 0 ||
    price <= 0
  ) {
    result.innerText = kannada
      ? "ಚೀಲಗಳ ಪೂರ್ಣ ಸಂಖ್ಯೆಯನ್ನು ಮತ್ತು ಸರಿಯಾದ ಪ್ರತಿ ಚೀಲದ ಬೆಲೆಯನ್ನು ನಮೂದಿಸಿ."
      : "Enter a whole number of bags and a valid price per bag.";
    result.classList.add("error", "pop");
    return;
  }

  const total = bagCount * price;
  const formattedTotal = total.toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
  const typeName = kannada ? COFFEE_KN[coffeeType] : coffeeType;
  result.innerText = kannada
    ? `${typeName} — ${bagCount} ಚೀಲಗಳ ಅಂದಾಜು ಮೊತ್ತ: ₹${formattedTotal}`
    : `${typeName} estimated value for ${bagCount} bag(s): ₹${formattedTotal}`;
  result.classList.add("pop");
}

document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("language-toggle");
  const savedLanguage = localStorage.getItem("coffeeprice-language") || "en";
  applyLanguage(savedLanguage, false);
  if (toggle) {
    toggle.addEventListener("click", () => {
      applyLanguage(currentLanguage() === "kn" ? "en" : "kn");
    });
  }

  document.addEventListener("coffeeprice:languagechange", () => {
    const result = document.getElementById("result");
    if (result?.dataset.hasCalculation === "true") calculatePrice();
    updateDisplayedPrices();
  });
});

// Fade sections in as they scroll into view.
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

// Highlight the nav link for the section currently in view.
const navLinks = document.querySelectorAll("nav a");
const sections = Array.from(navLinks)
  .map((link) => link.hash ? document.querySelector(link.hash) : null)
  .filter(Boolean);
function updateActiveNav() {
  let current = null;
  sections.forEach((section) => {
    if (section.getBoundingClientRect().top <= window.innerHeight * 0.4) current = section.id;
  });
  navLinks.forEach((link) => {
    if (link.hash) {
      link.classList.toggle("active", Boolean(current) && link.hash === `#${current}`);
    }
  });
}
window.addEventListener("scroll", updateActiveNav, { passive: true });
updateActiveNav();

function updateDisplayedPrices() {
  const unitSelect = document.getElementById("price-unit");
  if (!unitSelect) return;
  const multiplier = Number(unitSelect.value);
  const kannada = currentLanguage() === "kn";
  const unitLabel = kannada
    ? (multiplier === 1 ? "1 ಕೆಜಿ" : "50 ಕೆಜಿ ಚೀಲ")
    : (multiplier === 1 ? "1 kg" : "50 kg bag");

  document.querySelectorAll("[data-price-low-per-kg][data-price-high-per-kg]").forEach((node) => {
    const lowPerKg = Number(node.dataset.priceLowPerKg);
    const highPerKg = Number(node.dataset.priceHighPerKg);
    if (!Number.isFinite(lowPerKg) || !Number.isFinite(highPerKg)) return;
    const format = (amount) => `₹${amount.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const low = format(lowPerKg * multiplier);
    const high = format(highPerKg * multiplier);
    node.textContent = low === high ? low : `${low} – ${high}`;
  });

  document.querySelectorAll("[data-price-movement]").forEach((node) => {
    const rawLow = node.dataset.changeLowPerKg;
    const rawHigh = node.dataset.changeHighPerKg;
    if (rawLow === "" || rawHigh === "") {
      node.textContent = "—";
      node.title = kannada ? "ಹಿಂದಿನ ವರದಿಯ ಹೋಲಿಕೆ ಲಭ್ಯವಿಲ್ಲ." : "No previous report comparison available.";
      node.setAttribute("aria-label", node.title);
      node.classList.remove("up", "down", "steady");
      node.classList.add("steady");
      const price = node.closest(".product-price-row")?.querySelector(".price-range");
      if (price) {
        price.classList.remove("up", "down", "steady");
        price.classList.add("steady");
      }
      return;
    }

    const lowChange = Number(rawLow) * multiplier;
    const highChange = Number(rawHigh) * multiplier;
    const formatChange = amount => `${amount > 0 ? "+" : amount < 0 ? "−" : ""}₹${Math.abs(amount).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const unitSuffix = kannada
      ? (multiplier === 1 ? "ಪ್ರತಿ ಕೆಜಿಗೆ" : "ಪ್ರತಿ 50 ಕೆಜಿ ಚೀಲಕ್ಕೆ")
      : `per ${unitLabel}`;

    if (lowChange === highChange) {
      node.textContent = formatChange(lowChange);
    } else if (lowChange === 0) {
      node.textContent = formatChange(highChange);
    } else if (highChange === 0) {
      node.textContent = formatChange(lowChange);
    } else {
      node.textContent = `L ${formatChange(lowChange)} · H ${formatChange(highChange)}`;
    }

    node.classList.remove("up", "down", "steady");
    const averageChange = (lowChange + highChange) / 2;
    const movementClass = averageChange > 0 ? "up" : averageChange < 0 ? "down" : "steady";
    node.classList.add(movementClass);
    const price = node.closest(".product-price-row")?.querySelector(".price-range");
    if (price) {
      price.classList.remove("up", "down", "steady");
      price.classList.add(movementClass);
    }
    const details = kannada
      ? `ಕನಿಷ್ಠ ಮಿತಿ ${formatChange(lowChange)}; ಗರಿಷ್ಠ ಮಿತಿ ${formatChange(highChange)} — ${unitSuffix}.`
      : `Lower limit ${formatChange(lowChange)}; upper limit ${formatChange(highChange)} ${unitSuffix}.`;
    node.title = details;
    node.setAttribute("aria-label", details);
  });

  document.querySelectorAll("[data-price-unit-label]").forEach((node) => {
    const isRange = node.dataset.priceUnitLabel === "range";
    const label = kannada
      ? (isRange ? "ಕರ್ನಾಟಕದ ಬೆಲೆ ವ್ಯಾಪ್ತಿ" : "ಐಸಿಒ ಸೂಚಕ ಬೆಲೆ")
      : (isRange ? "Karnataka price range" : "ICO indicator");
    node.textContent = kannada
      ? `${label} — ${multiplier === 1 ? "ಪ್ರತಿ ಕೆಜಿಗೆ" : "ಪ್ರತಿ 50 ಕೆಜಿ ಚೀಲಕ್ಕೆ"}`
      : `${label} per ${unitLabel}`;
  });

  document.querySelectorAll("[data-price-unit-heading]").forEach((node) => {
    node.textContent = kannada ? `${unitLabel}ಗೆ ಬೆಲೆ` : `Price per ${unitLabel}`;
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const unitSelect = document.getElementById("price-unit");
  if (unitSelect) unitSelect.addEventListener("change", updateDisplayedPrices);
  updateDisplayedPrices();

});
