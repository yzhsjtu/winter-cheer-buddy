const buttons = document.querySelectorAll(".big-btn");
const jokeBox = document.getElementById("joke-box");
const jokeText = document.getElementById("joke-text");
const messageEl = document.getElementById("message");

// Live Status badge parts
const badge = document.getElementById("live-badge");
const liveLabel = document.getElementById("live-label");
const chimeEl = document.getElementById("chime");
const badgeEmoji = document.getElementById("badge-emoji");
const badgeTitle = document.getElementById("badge-title");
const badgeStep = document.getElementById("badge-step");
const progressBar = document.getElementById("progress-bar");

function setButtonsEnabled(enabled) {
    buttons.forEach((b) => (b.disabled = !enabled));
}

function showStatus(s) {
    badge.classList.remove("offline");
    badge.classList.toggle("busy", s.busy);
    liveLabel.textContent = "Live";
    badgeEmoji.textContent = s.emoji;
    badgeTitle.textContent = s.title;
    badgeStep.textContent = s.step_count
        ? `${s.step} · step ${s.step_index} of ${s.step_count}`
        : s.step;
    progressBar.style.width = s.step_count ? `${(100 * s.step_index) / s.step_count}%` : "0";
    chimeEl.hidden = !(s.busy && s.chime);
    setButtonsEnabled(!s.busy);
}

function showOffline() {
    badge.classList.add("offline");
    badge.classList.remove("busy");
    liveLabel.textContent = "Offline";
    badgeEmoji.textContent = "🙈";
    badgeTitle.textContent = "Can't reach Reachy";
    badgeStep.textContent = "Is the app running? Trying again…";
    progressBar.style.width = "0";
    chimeEl.hidden = true;
    setButtonsEnabled(false);
}

// Ask the app what Reachy is doing, over and over, to keep the badge live.
async function pollStatus() {
    try {
        const resp = await fetch("/status", { cache: "no-store" });
        if (resp.ok) showStatus(await resp.json());
        else showOffline();
    } catch (e) {
        showOffline();
    }
    setTimeout(pollStatus, 300);
}

async function doAction(name) {
    setButtonsEnabled(false);
    try {
        const resp = await fetch(`/action/${name}`, { method: "POST" });
        const data = await resp.json();
        messageEl.textContent = data.ok ? "" : data.message;
        if (data.joke) {
            jokeText.textContent = data.joke;
            jokeBox.hidden = false;
        }
    } catch (e) {
        messageEl.textContent = "Oops! Reachy can't hear us. 🙈";
    }
}

buttons.forEach((b) => b.addEventListener("click", () => doAction(b.dataset.action)));

// Gentle falling snowflakes.
const snow = document.getElementById("snow");
for (let i = 0; i < 25; i++) {
    const f = document.createElement("span");
    f.className = "flake";
    f.textContent = "❄";
    f.style.left = `${Math.random() * 100}vw`;
    f.style.fontSize = `${0.8 + Math.random() * 1.4}rem`;
    f.style.animationDuration = `${8 + Math.random() * 10}s`;
    f.style.animationDelay = `${-Math.random() * 18}s`;
    snow.appendChild(f);
}

setButtonsEnabled(false);
pollStatus();
