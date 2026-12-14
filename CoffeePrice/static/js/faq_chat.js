(() => {
  const toggle = document.getElementById("faq-chat-toggle");
  const panel = document.getElementById("faq-chat-panel");
  const close = document.getElementById("faq-chat-close");
  const messages = document.getElementById("faq-chat-messages");
  const quickQuestions = document.getElementById("faq-chat-quick-questions");
  const form = document.getElementById("faq-chat-form");
  const input = document.getElementById("faq-chat-input");
  const sendButton = form?.querySelector('button[type="submit"]');
  if (!toggle || !panel || !messages || !quickQuestions || !form || !input) return;

  const suggestions = [
    { en: "Where do prices come from?", kn: "ಬೆಲೆಗಳು ಎಲ್ಲಿಂದ ಬರುತ್ತವೆ?" },
    { en: "How do I use the calculator?", kn: "ಲೆಕ್ಕಾಚಾರವನ್ನು ಹೇಗೆ ಬಳಸುವುದು?" },
    { en: "What does Future Price show?", kn: "ಭವಿಷ್ಯ ಬೆಲೆ ಏನು ತೋರಿಸುತ್ತದೆ?" },
    { en: "What does Sell or Hold mean?", kn: "ಮಾರಾಟ ಅಥವಾ ಕಾಯಿರಿ ಎಂದರೇನು?" },
  ];
  const history = [];
  let pending = false;

  function language() {
    return document.documentElement.lang === "kn" ? "kn" : "en";
  }

  function addBubble(text, kind) {
    const bubble = document.createElement("div");
    bubble.className = `faq-chat-bubble ${kind}`;
    bubble.textContent = text;
    messages.appendChild(bubble);
  }

  function render() {
    const lang = language();
    messages.replaceChildren();
    addBubble(lang === "kn"
      ? "ನಮಸ್ಕಾರ! ಕಾಫಿಬೆಲೆ ತಾಣದ ಬಗ್ಗೆ ಏನು ತಿಳಿಯಬೇಕು?"
      : "Hello! What would you like to know about CoffeePrice?", "assistant");
    history.forEach((item) => addBubble(item.text, item.role));
    if (pending) addBubble(lang === "kn" ? "ಉತ್ತರ ಬರೆಯುತ್ತಿದೆ…" : "Thinking…", "assistant thinking");

    quickQuestions.replaceChildren();
    suggestions.forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = item[lang];
      button.disabled = pending;
      button.addEventListener("click", () => ask(item[lang]));
      quickQuestions.appendChild(button);
    });
    input.disabled = pending;
    if (sendButton) sendButton.disabled = pending;
    messages.setAttribute("aria-busy", String(pending));
    messages.scrollTop = messages.scrollHeight;
  }

  function explainError(code, serverMessage) {
    if (code === "gemini_not_configured") {
      return language() === "kn"
        ? "Gemini API key ಹೊಂದಿಸಿಲ್ಲ. ನಿಮ್ಮ .env ಕಡತದಲ್ಲಿ GEMINI_API_KEY ಸೇರಿಸಿ, Flask ಅನ್ನು ಮರುಪ್ರಾರಂಭಿಸಿ."
        : "Gemini is not configured yet. Add GEMINI_API_KEY to your .env file and restart Flask.";
    }
    if (code === "gemini_unavailable") {
      return language() === "kn"
        ? "Gemini ಈಗ ಉತ್ತರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್, API key ಮತ್ತು Gemini quota ಪರಿಶೀಲಿಸಿ."
        : "Gemini could not answer just now. Check your internet connection, API key, and Gemini quota.";
    }
    if (code === "gemini_quota") {
      return language() === "kn"
        ? "Gemini ಬಳಕೆ ಮಿತಿ ತಲುಪಿದೆ. Google AI Studio ಯಲ್ಲಿ ನಿಮ್ಮ quota ಪರಿಶೀಲಿಸಿ."
        : "Gemini's usage limit was reached. Check your quota in Google AI Studio.";
    }
    if (code === "gemini_access") {
      return language() === "kn"
        ? "Gemini ಪ್ರವೇಶ ನಿರಾಕರಿಸಲಾಗಿದೆ. .env ನಲ್ಲಿರುವ key, ಆಯ್ಕೆ ಮಾಡಿದ model ಮತ್ತು Gemini API ಪ್ರವೇಶ ಪರಿಶೀಲಿಸಿ."
        : "Gemini denied access. Check the key in .env, selected model, and Gemini API access.";
    }
    return serverMessage || (language() === "kn" ? "ಸಂದೇಶ ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ." : "The message could not be sent. Please try again.");
  }

  async function ask(question) {
    const cleanQuestion = question.trim();
    if (!cleanQuestion || pending) return;
    const context = history.slice(-8).map(item => ({ role: item.role, text: item.text }));
    history.push({ role: "user", text: cleanQuestion });
    input.value = "";
    pending = true;
    render();

    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45000);
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: cleanQuestion, language: language(), history: context }),
        signal: controller.signal,
      });
      const result = await response.json();
      if (!response.ok) {
        history.push({ role: "assistant", text: explainError(result.code, result.error) });
      } else if (typeof result.answer === "string" && result.answer.trim()) {
        history.push({ role: "assistant", text: result.answer.trim() });
      } else {
        history.push({ role: "assistant", text: explainError("gemini_unavailable") });
      }
    } catch (error) {
      const text = error.name === "AbortError"
        ? (language() === "kn" ? "ಉತ್ತರ ಬರಲು ಹೆಚ್ಚು ಸಮಯವಾಯಿತು. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ." : "The reply took too long. Please try again.")
        : explainError("gemini_unavailable");
      history.push({ role: "assistant", text });
    } finally {
      window.clearTimeout(timeout);
      pending = false;
      render();
      if (!panel.hidden) input.focus();
    }
  }

  function setOpen(open) {
    panel.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    if (open) {
      render();
      if (!pending) input.focus();
    }
  }

  toggle.addEventListener("click", () => setOpen(panel.hidden));
  close?.addEventListener("click", () => setOpen(false));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    ask(input.value);
  });
  document.addEventListener("coffeeprice:languagechange", render);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) setOpen(false);
  });
  render();
})();
