
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import { getDatabase, ref, onValue } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-database.js";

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
const database = getDatabase(app);

const bracket = document.getElementById("bracket");
const statusBox = document.getElementById("tournamentStatus");

const rounds = [
  { name: "1/32 FINAL", count: 32 },
  { name: "1/16 FINAL", count: 16 },
  { name: "1/8 FINAL", count: 8 },
  { name: "CHORAK FINAL", count: 4 },
  { name: "YARIM FINAL", count: 2 },
  { name: "FINAL", count: 1 }
];

function makeTeam(name, score, isWinner) {
  const el = document.createElement("div");
  el.className = "team" + (isWinner ? " winner" : "");
  el.textContent = name || "—";

  if (score !== undefined && score !== null) {
    const scoreEl = document.createElement("span");
    scoreEl.textContent = score;
    el.appendChild(scoreEl);
  }

  return el;
}

function render(data) {
  const tournament = data.tournament || {};
  const matches = data.matches || {};
  const players = data.players || {};

  bracket.replaceChildren();

  rounds.forEach((round, roundIndex) => {
    const column = document.createElement("div");
    column.className = "round";

    const title = document.createElement("h3");
    title.textContent = round.name;
    column.appendChild(title);

    for (let number = 1; number <= round.count; number++) {
      const match = Object.values(matches).find(m =>
        Number(m.round) === roundIndex + 1 &&
        Number(m.number) === number
      );

      const card = document.createElement("div");
      card.className = "match";

      const p1Winner = match &&
        String(match.winnerId) === String(match.player1Id) &&
        match.status === "approved";

      const p2Winner = match &&
        String(match.winnerId) === String(match.player2Id) &&
        match.status === "approved";

      card.appendChild(makeTeam(
        match?.player1Username ? "@" + match.player1Username : "—",
        match?.score1,
        p1Winner
      ));

      card.appendChild(makeTeam(
        match?.player2Username ? "@" + match.player2Username : "—",
        match?.score2,
        p2Winner
      ));

      const state = document.createElement("small");
      state.className = "match-status";

      if (match?.status === "approved") {
        state.textContent = "✅ Tasdiqlandi";
      } else if (match) {
        state.textContent = "⏳ O‘yin kutilmoqda";
      } else {
        state.textContent = "Juftlik kutilmoqda";
      }

      card.appendChild(state);
      column.appendChild(card);
    }

    bracket.appendChild(column);
  });

  const playerCount = Object.keys(players).length;

  if (tournament.status === "finished") {
    statusBox.textContent =
      "🏆 Turnir yakunlandi! Chempion: @" +
      (tournament.championUsername || "");
  } else if (tournament.status === "started") {
    statusBox.textContent =
      "⚽ Turnir boshlandi • " + playerCount + "/64 o‘yinchi";
  } else {
    statusBox.textContent =
      "Ro‘yxatdan o‘tish • " + playerCount + "/64 o‘yinchi";
  }
}

onValue(ref(database, "/"), snapshot => {
  render(snapshot.val() || {});
}, error => {
  console.error(error);
  statusBox.textContent =
    "Firebase ma’lumotlarini yuklashda xatolik!";
});
