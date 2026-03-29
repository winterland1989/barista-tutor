/**
 * Barista Tutor - Frontend Application
 *
 * Handles LiveKit room connection, audio streaming, and UI state management.
 */

/* global LivekitClient */

(function () {
    "use strict";

    // --- State ---
    let currentRoom = null;
    let micEnabled = true;
    let selectedSkill = "beginner";
    let selectedMachine = "home_brewing";

    // --- DOM Elements ---
    const selectionScreen = document.getElementById("selection-screen");
    const lessonScreen = document.getElementById("lesson-screen");
    const startBtn = document.getElementById("start-btn");
    const endBtn = document.getElementById("end-btn");
    const micBtn = document.getElementById("mic-btn");
    const micIconOn = document.getElementById("mic-icon-on");
    const micIconOff = document.getElementById("mic-icon-off");
    const statusText = document.getElementById("status-text");
    const visualizer = document.getElementById("visualizer");
    const sessionLevel = document.getElementById("session-level");
    const sessionMachine = document.getElementById("session-machine");
    const audioContainer = document.getElementById("audio-container");
    const skillCards = document.getElementById("skill-cards");
    const machineCards = document.getElementById("machine-cards");

    // --- Labels ---
    const SKILL_LABELS = {
        beginner: "Beginner",
        intermediate: "Intermediate",
        advanced: "Advanced",
        master: "Master",
    };

    const MACHINE_LABELS = {
        home_brewing: "Home Brewing",
        home_espresso: "Home Espresso",
        semi_pro: "Semi-Professional",
        professional: "Professional",
    };

    // --- Card Selection ---
    function setupCardSelection(container, callback) {
        container.addEventListener("click", function (e) {
            const card = e.target.closest(".card");
            if (!card) return;

            container.querySelectorAll(".card").forEach(function (c) {
                c.classList.remove("selected");
            });
            card.classList.add("selected");
            callback(card.dataset.value);
        });
    }

    setupCardSelection(skillCards, function (value) {
        selectedSkill = value;
    });

    setupCardSelection(machineCards, function (value) {
        selectedMachine = value;
    });

    // --- Screen Navigation ---
    function showScreen(screen) {
        selectionScreen.classList.remove("active");
        lessonScreen.classList.remove("active");
        screen.classList.add("active");
    }

    // --- Status Updates ---
    function setStatus(text, state) {
        statusText.textContent = text;
        visualizer.className = "visualizer";
        if (state) {
            visualizer.classList.add(state);
        }
    }

    // --- LiveKit Connection ---
    async function startLesson() {
        startBtn.disabled = true;
        startBtn.textContent = "Connecting...";

        try {
            // Get token from backend
            const response = await fetch("/api/token", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    skill_level: selectedSkill,
                    machine_type: selectedMachine,
                }),
            });

            if (!response.ok) {
                throw new Error("Failed to get session token");
            }

            const data = await response.json();

            // Update session info badges
            sessionLevel.textContent = SKILL_LABELS[selectedSkill] || selectedSkill;
            sessionMachine.textContent = MACHINE_LABELS[selectedMachine] || selectedMachine;

            // Switch to lesson screen
            showScreen(lessonScreen);
            setStatus("Connecting to your tutor...", "connecting");

            // Connect to LiveKit room
            await connectToRoom(data.url, data.token);
        } catch (err) {
            console.error("Failed to start lesson:", err);
            startBtn.disabled = false;
            startBtn.textContent = "Start Lesson";
            alert("Failed to start lesson. Please check your connection and try again.");
        }
    }

    async function connectToRoom(url, token) {
        const Room = LivekitClient.Room;
        const RoomEvent = LivekitClient.RoomEvent;
        const Track = LivekitClient.Track;

        currentRoom = new Room({
            adaptiveStream: true,
            dynacast: true,
        });

        // --- Event Handlers ---

        currentRoom.on(RoomEvent.Connected, function () {
            setStatus("Connected! Waiting for your tutor...", "connecting");
        });

        currentRoom.on(RoomEvent.Disconnected, function () {
            setStatus("Disconnected", "");
            endLesson();
        });

        currentRoom.on(RoomEvent.TrackSubscribed, function (track, publication, participant) {
            if (track.kind === Track.Kind.Audio) {
                // Attach audio track to play the agent's voice
                var element = track.attach();
                audioContainer.appendChild(element);
                setStatus("Your tutor is here! Start speaking...", "listening");
            }
        });

        currentRoom.on(RoomEvent.TrackUnsubscribed, function (track) {
            // Clean up detached tracks
            track.detach().forEach(function (el) {
                el.remove();
            });
        });

        // Track agent speaking state via ActiveSpeakersChanged
        currentRoom.on(RoomEvent.ActiveSpeakersChanged, function (speakers) {
            var agentSpeaking = speakers.some(function (s) {
                return s.identity !== currentRoom.localParticipant.identity;
            });

            if (agentSpeaking) {
                setStatus("Tutor is speaking...", "speaking");
            } else {
                setStatus("Listening...", "listening");
            }
        });

        currentRoom.on(RoomEvent.ParticipantConnected, function (participant) {
            setStatus("Your tutor has joined!", "listening");
        });

        // Connect and publish microphone
        await currentRoom.connect(url, token);
        await currentRoom.localParticipant.setMicrophoneEnabled(true);
        micEnabled = true;
        updateMicUI();
    }

    function endLesson() {
        if (currentRoom) {
            currentRoom.disconnect();
            currentRoom = null;
        }

        // Clear audio elements
        audioContainer.innerHTML = "";

        // Reset UI
        showScreen(selectionScreen);
        startBtn.disabled = false;
        startBtn.textContent = "Start Lesson";
        micEnabled = true;
        updateMicUI();
    }

    // --- Microphone Toggle ---
    function toggleMic() {
        if (!currentRoom) return;

        micEnabled = !micEnabled;
        currentRoom.localParticipant.setMicrophoneEnabled(micEnabled);
        updateMicUI();
    }

    function updateMicUI() {
        if (micEnabled) {
            micBtn.classList.remove("muted");
            micIconOn.classList.remove("hidden");
            micIconOff.classList.add("hidden");
        } else {
            micBtn.classList.add("muted");
            micIconOn.classList.add("hidden");
            micIconOff.classList.remove("hidden");
        }
    }

    // --- Event Listeners ---
    startBtn.addEventListener("click", startLesson);
    endBtn.addEventListener("click", endLesson);
    micBtn.addEventListener("click", toggleMic);
})();
