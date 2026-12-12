const statusEl = document.getElementById("status");
const buttons = document.querySelectorAll(".big-btn");
const jokeBox = document.getElementById("joke-box");
const jokeText = document.getElementById("joke-text");

function setButtonsEnabled(enabled) {
    buttons.forEach((b) => (b.disabled = !enabled));
}

async function doAction(name) {
    setButtonsEnabled(false);
    try {
        const resp = await fetch(`/action/${name}`, { method: "POST" });
        const data = await resp.json();
        statusEl.textContent = data.message;
        if (data.joke) {
            jokeText.textContent = data.joke;
            jokeBox.hidden = false;
        }
    } catch (e) {
        statusEl.textContent = "Oops! Reachy can't hear us. Is the app running? 🙈";
    }
    pollStatus();
}

// Ask the app what Reachy is doing, and turn buttons back on when it's free.
let polling = false;
async function pollStatus() {
    if (polling) return;
    polling = true;
    while (true) {
        try {
            const resp = await fetch("/status");
            if (resp.ok) {
                const s = await resp.json();
                statusEl.textContent = s.doing;
                setButtonsEnabled(!s.busy);
                if (!s.busy) break;
            }
        } catch (e) {
            statusEl.textContent = "Waking up Reachy… ❄️";
        }
        await new Promise((r) => setTimeout(r, 500));
    }
    polling = false;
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
