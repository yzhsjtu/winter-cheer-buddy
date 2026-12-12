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
        if (data.surprise) {
            document.getElementById("surprise-round").textContent =
                `Cheer ${data.surprise.round} this round 🎉`;
        }
        if (data.joke) {
            jokeText.textContent = data.joke;
            jokeBox.hidden = false;
        }
    } catch (e) {
        messageEl.textContent = "Oops! Reachy can't hear us. 🙈";
    }
}

buttons.forEach((b) => b.addEventListener("click", () => doAction(b.dataset.action)));

// Gentle falling snowflakes: slow, soft, and swaying like real snow.
const snow = document.getElementById("snow");
const FLAKES = ["❄", "❅", "❆", "✻", "•"];
for (let i = 0; i < 35; i++) {
    const fall = document.createElement("span");
    const flake = document.createElement("span");
    const size = 0.6 + Math.random() * 1.4; // rem
    fall.className = "flake";
    fall.style.left = `${Math.random() * 100}vw`;
    fall.style.fontSize = `${size}rem`;
    fall.style.opacity = (0.45 + Math.random() * 0.5).toFixed(2);
    // Bigger flakes are "closer", so they fall a bit faster.
    const fallSeconds = 22 - size * 6 + Math.random() * 8;
    fall.style.animationDuration = `${fallSeconds}s`;
    fall.style.animationDelay = `${-Math.random() * fallSeconds}s`; // start mid-fall
    flake.textContent = FLAKES[Math.floor(Math.random() * FLAKES.length)];
    flake.style.setProperty("--sway", `${10 + Math.random() * 30}px`);
    flake.style.animationDuration = `${2.5 + Math.random() * 3}s`;
    fall.appendChild(flake);
    snow.appendChild(fall);
}

setButtonsEnabled(false);
pollStatus();
