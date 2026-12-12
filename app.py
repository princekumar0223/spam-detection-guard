import streamlit as st
from src.detector import analyze_message

st.set_page_config(
    page_title="Spam Detection Guard",
    page_icon=":material/shield:",
    layout="centered",
)

CHANNEL_MAP = {
    "Auto": "auto",
    "Email": "email",
    "SMS / WhatsApp": "sms",
}

PLACEHOLDERS = {
    "Auto": "Paste an email, SMS, or WhatsApp message to scan...",
    "Email": "Subject: Security alert\n\nDear customer, your account has been suspended...",
    "SMS / WhatsApp": "Urgent! Ur bank account is blocked. Verify now at http://fake-bank.xyz",
}

TOOLBAR_THEME_HTML = r"""
<style>
[data-testid="stAppDeployButton"] {
  display: none !important;
}

[data-testid="stMainMenu"] {
  position: fixed !important;
  left: -9999px !important;
  width: 0 !important;
  height: 0 !important;
  overflow: hidden !important;
  opacity: 0 !important;
  pointer-events: none !important;
}

body[data-theme-switching="1"] [data-testid="stMainMenuPopover"] {
  opacity: 0 !important;
  pointer-events: none !important;
}

#pg-theme-toggle {
  position: fixed;
  top: 14px;
  right: 20px;
  z-index: 1000001;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 8px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  background: transparent;
  cursor: pointer;
  transition: background-color 0.15s ease, transform 0.1s ease;
}

#pg-theme-toggle:hover {
  background: rgba(148, 163, 184, 0.18);
}

#pg-theme-toggle:active {
  transform: scale(0.95);
}
</style>

<script>
(function () {
  const SUN_SVG =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const MOON_SVG =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';

  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  let audioCtx = null;

  function playSwitchSound(toDark) {
    if (!AudioCtx) return;
    if (!audioCtx) audioCtx = new AudioCtx();
    if (audioCtx.state === "suspended") audioCtx.resume().catch(function () {});

    const now = audioCtx.currentTime;
    const notes = toDark ? [520, 390] : [440, 620];

    notes.forEach(function (freq, idx) {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + idx * 0.065);
      gain.gain.setValueAtTime(0.0001, now + idx * 0.065);
      gain.gain.exponentialRampToValueAtTime(0.12, now + idx * 0.065 + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.065 + 0.14);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now + idx * 0.065);
      osc.stop(now + idx * 0.065 + 0.15);
    });
  }

  function isDarkBg() {
    const el =
      document.querySelector('[data-testid="stAppViewContainer"]') ||
      document.querySelector(".stApp") ||
      document.body;
    if (!el) return false;
    const bg = getComputedStyle(el).backgroundColor;
    const m = bg.match(/\d+/g);
    if (!m || m.length < 3) return false;
    return (0.299 * Number(m[0]) + 0.587 * Number(m[1]) + 0.114 * Number(m[2])) / 255 < 0.5;
  }

  function updateIcon() {
    const btn = document.getElementById("pg-theme-toggle");
    if (!btn) return;
    const dark = isDarkBg();
    btn.innerHTML = dark ? SUN_SVG : MOON_SVG;
    btn.style.color = dark ? "#F8FAFC" : "#0F172A";
    btn.style.backgroundColor = dark ? "rgba(30, 41, 59, 0.7)" : "rgba(248, 250, 252, 0.85)";
    btn.title = dark ? "Switch to light theme" : "Switch to dark theme";
    btn.setAttribute("aria-label", btn.title);
  }

  function toggleTheme() {
    const targetLabel = isDarkBg() ? "Light" : "Dark";
    const menuBtn =
      document.querySelector('[data-testid="stMainMenuButton"]') ||
      document.querySelector('[data-testid="stMainMenu"] button');

    if (!menuBtn) return;

    document.body.dataset.themeSwitching = "1";
    if (!document.querySelector('[data-testid="stMainMenuPopover"]')) {
      menuBtn.click();
    }

    let attempts = 0;
    function pickThemeOption() {
      attempts += 1;
      const switcher = document.querySelector('[data-testid="stThemeSwitcher"]');
      const scope = switcher || document.querySelector('[data-testid="stMainMenuPopover"]');
      if (scope) {
        const candidates = scope.querySelectorAll(
          "button, [role='menuitemradio'], [role='radio'], [role='menuitem']"
        );
        for (let i = 0; i < candidates.length; i++) {
          const text = (candidates[i].textContent || "").trim();
          if (text === targetLabel) {
            candidates[i].click();
            playSwitchSound(targetLabel === "Dark");
            setTimeout(function () {
              if (document.querySelector('[data-testid="stMainMenuPopover"]')) {
                menuBtn.click();
              }
              delete document.body.dataset.themeSwitching;
              updateIcon();
            }, 50);
            return;
          }
        }
      }
      if (attempts < 20) {
        requestAnimationFrame(pickThemeOption);
      } else {
        delete document.body.dataset.themeSwitching;
      }
    }

    requestAnimationFrame(pickThemeOption);
  }

  function mountToggleButton() {
    if (!document.getElementById("pg-theme-toggle") && document.body) {
      const btn = document.createElement("button");
      btn.id = "pg-theme-toggle";
      btn.type = "button";
      btn.addEventListener("click", toggleTheme);
      document.body.appendChild(btn);
    }
    updateIcon();
  }

  if (!window.__pgThemeObserver) {
    window.__pgThemeObserver = new MutationObserver(function () {
      mountToggleButton();
    });
    window.__pgThemeObserver.observe(document.body, { childList: true, subtree: true });
    window.__pgHeadObserver = new MutationObserver(function () {
      requestAnimationFrame(updateIcon);
    });
    window.__pgHeadObserver.observe(document.head, { childList: true, subtree: true, characterData: true });
  }

  mountToggleButton();
})();
</script>
"""


def render_results(result):
    pred = result["final_prediction"].upper()
    channel = result["channel"]

    if pred == "SAFE":
        st.success(f"No social engineering threat detected ({channel}).", title="Safe message", icon=":material/check_circle:")
    elif pred == "SPAM":
        st.warning(f"Detected promotional or unsolicited spam ({channel}).", title="Spam detected", icon=":material/warning:")
    else:
        st.error(f"High-risk social engineering attempt detected ({channel}).", title="Phishing detected", icon=":material/gpp_bad:")

    with st.grid(3):
        st.metric("Classification", pred, border=True, height="stretch")
        st.metric("Risk score", f"{result['risk_score']} / 100", border=True, height="stretch")
        st.metric("Threat level", result["threat_level"], border=True, height="stretch")

    left_col, right_col = st.columns(2)

    with left_col:
        with st.container(border=True, height="stretch"):
            st.markdown("**Key indicators**")
            for reason in result["reasons"]:
                st.markdown(f"- {reason}")

    with right_col:
        with st.container(border=True, height="stretch"):
            st.markdown("**Confidence breakdown**")
            for label, prob in result["probabilities"].items():
                st.write(f"{label.capitalize()} — {prob:.1f}%")
                st.progress(min(prob / 100.0, 1.0))
            st.caption(f"Rule score: {result['rule_score']}/100")

    if result["url_analysis"]:
        st.subheader("Link analysis", icon=":material/link:")
        for idx, item in enumerate(result["url_analysis"], start=1):
            with st.expander(f"Link {idx}: {item['url']} (Risk: {item['risk_score']}/100)"):
                if item["reasons"]:
                    for r in item["reasons"]:
                        st.warning(r, icon=":material/warning:")
                else:
                    st.caption("No suspicious URL patterns found.")

    if pred == "SAFE":
        st.info(result["recommendation"], icon=":material/shield:")
    elif pred == "SPAM":
        st.warning(result["recommendation"], icon=":material/info:")
    else:
        st.error(result["recommendation"], icon=":material/security:")


st.title("Spam Detection Guard", anchor=False)
st.caption("Detect phishing, smishing, and spam across emails, SMS, and WhatsApp messages.")

with st.container(border=True):
    selected = st.segmented_control(
        "Message channel",
        options=list(CHANNEL_MAP.keys()),
        default="Auto",
        key="channel_select",
    )
    active_channel = selected or "Auto"

    message = st.text_area(
        "Message content",
        height=180,
        placeholder=PLACEHOLDERS[active_channel],
        key="message_input",
    )

    analyze_clicked = st.button(
        "Analyze message",
        type="primary",
        icon=":material/search:",
        width="stretch",
        key="analyze_btn",
    )

if analyze_clicked:
    if not message.strip():
        st.warning("Enter a message before analyzing.", icon=":material/warning:")
    else:
        try:
            with st.spinner("Analyzing message..."):
                result = analyze_message(message, channel=CHANNEL_MAP[active_channel])
            render_results(result)
        except Exception as exc:
            st.error(f"Analysis failed: {exc}", icon=":material/error:")

st.html(TOOLBAR_THEME_HTML, unsafe_allow_javascript=True)
