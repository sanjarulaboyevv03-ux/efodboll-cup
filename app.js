
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";

import {
  getDatabase,
  ref,
  onValue,
  runTransaction
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-database.js";

const firebaseConfig = {
  apiKey: "AIzaSyA-QsLez7MP72zoWQVmel_tA6FvPN16AhQ",
  authDomain: "efootball-cup-95073.firebaseapp.com",
  databaseURL: "https://efootball-cup-95073-default-rtdb.europe-west1.firebasedatabase.app",
  projectId: "efootball-cup-95073",
  storageBucket: "efootball-cup-95073.firebasestorage.app",
  messagingSenderId: "575369223137",
  appId: "1:575369223137:web:a3263abddef305ebfe90a0",
  measurementId: "G-F9J5LMG0M1"
};

const app = initializeApp(firebaseConfig);
const db = getDatabase(app);

// Bot bilan umumiy Firebase manzili
const tournamentRef = ref(db, "tournament");

const form = document.getElementById("registrationForm");
const countBox = document.getElementById("registrationCount");
const message = document.getElementById("registrationMessage");
const button = document.getElementById("registerButton");
const statusBox = document.getElementById("tournamentStatus");
const bracket = document.getElementById("bracket");

const rounds = [
  { name: "1/32 FINAL", count: 32 },
  { name: "1/16 FINAL", count: 16 },
  { name: "1/8 FINAL", count: 8 },
  { name: "CHORAK FINAL", count: 4 },
  { name: "YARIM FINAL", count: 2 },
  { name: "FINAL", count: 1 }
];

function makeTeam(name, score, winner) {
  const el = document.createElement("div");
  el.className = "team" + (winner ? " winner" : "");
  el.textContent = name || "—";

  if (score !== undefined && score !== null) {
    const s = document.createElement("span");
    s.textContent = score;
    el.appendChild(s);
  }

  return el;
}

function render(data) {
  const players = data.players || {};
  const matches = data.matches || {};
  const tournament = data.tournament || {};

  const total = Object.keys(players).length;
  const open = total < 64 &&
    tournament.status !== "started" &&
    tournament.status !== "finished";

  countBox.textContent = total + " / 64 o‘yinchi";

  if (tournament.status === "finished") {
    statusBox.textContent = "🏆 Turnir yakunlandi!";
  } else if (tournament.status === "started") {
    statusBox.textContent = "⚽ Turnir boshlandi!";
  } else if (total >= 64) {
    statusBox.textContent = "🔒 Ro‘yxatdan o‘tish yopildi!";
  } else {
    statusBox.textContent = "Ro‘yxatdan o‘tish • " + total + "/64";
  }

  form.querySelectorAll("input").forEach(input => {
    input.disabled = !open;
  });

  button.disabled = !open;
  button.textContent = open
    ? "RO‘YXATDAN O‘TISH"
    : "QABUL YOPILGAN";

  bracket.replaceChildren();

  rounds.forEach((round, index) => {
    const column = document.createElement("div");
    column.className = "round";

    const heading = document.createElement("h3");
    heading.textContent = round.name;
    column.appendChild(heading);

    for (let number = 1; number <= round.count; number++) {
      const match = Object.values(matches).find(m =>
        Number(m.round) === index + 1 &&
        Number(m.number) === number
      );

      const card = document.createElement("div");
      card.className = "match";

      card.appendChild(makeTeam(
        match?.player1Username
          ? "@" + match.player1Username : "—",
        match?.score1,
        match?.status === "approved" &&
        String(match.winnerId) === String(match.player1Id)
      ));

      card.appendChild(makeTeam(
        match?.player2Username
          ? "@" + match.player2Username : "—",
        match?.score2,
        match?.status === "approved" &&
        String(match.winnerId) === String(match.player2Id)
      ));

      const state = document.createElement("small");
      state.className = "match-status";

      state.textContent = match?.status === "approved"
        ? "✅ Tasdiqlandi"
        : match ? "⏳ O‘yin kutilmoqda"
        : "Juftlik kutilmoqda";

      card.appendChild(state);
      column.appendChild(card);
    }

    bracket.appendChild(column);
  });
}

form.addEventListener("submit", async event => {
  event.preventDefault();

  const fullName =
    document.getElementById("fullName").value.trim();

  const telegramId =
    document.getElementById("telegramId").value.trim();

  const efootballId =
    document.getElementById("efootballId").value.trim();

  const gameNickname =
    document.getElementById("gameNickname").value.trim();

  if (!/^[0-9]{5,15}$/.test(telegramId)) {
    message.textContent = "Telegram ID noto‘g‘ri!";
    return;
  }

  message.textContent = "Ma’lumotlar yuborilmoqda...";
  button.disabled = true;

  try {
    const result = await runTransaction(
      tournamentRef,
      current => {
        const data = current || {};
        const players = data.players || {};
        const tournament = data.tournament || {};

        if (
          Object.keys(players).length >= 64 ||
          players[telegramId] ||
          tournament.status === "started" ||
          tournament.status === "finished"
        ) {
          return;
        }

        return {
          ...data,
          players: {
            ...players,
            [telegramId]: {
              id: Number(telegramId),
              username: gameNickname,
              fullName,
              telegramId,
              efootballId,
              gameNickname,
              joined: true,
              registeredAt: Date.now()
            }
          }
        };
      },
      { applyLocally: false }
    );

    if (result.committed) {
      message.textContent =
        "✅ Siz muvaffaqiyatli ro‘yxatdan o‘tdingiz!";
      form.reset();
    } else {
      message.textContent =
        "❌ ID band, joylar to‘lgan yoki turnir boshlangan!";
    }

  } catch (error) {
    console.error(error);
    message.textContent =
      "Firebase xatosi! Database Rules sozlamalarini tekshiring.";
  }

  button.disabled = false;
});

onValue(
  tournamentRef,
  snapshot => {
    render(snapshot.val() || {});
  },
  error => {
    console.error(error);
    statusBox.textContent = "Firebase bilan aloqa xatosi!";
  }
);
