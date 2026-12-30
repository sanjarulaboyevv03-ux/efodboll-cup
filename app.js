
const bracket = document.getElementById("bracket");

const rounds = [
  { name: "1/32 FINAL", count: 32 },
  { name: "1/16 FINAL", count: 16 },
  { name: "1/8 FINAL", count: 8 },
  { name: "CHORAK FINAL", count: 4 },
  { name: "YARIM FINAL", count: 2 },
  { name: "FINAL", count: 1 }
];

function createBracket() {
  bracket.innerHTML = "";

  rounds.forEach((round, index) => {
    const column = document.createElement("div");
    column.className = "round";

    const title = document.createElement("h3");
    title.textContent = round.name;
    column.appendChild(title);

    for (let i = 1; i <= round.count; i++) {
      const match = document.createElement("div");
      match.className = "match";

      const team1 = document.createElement("div");
      team1.className = "team";
      team1.textContent = "O‘yinchi " + (i * 2 - 1);

      const team2 = document.createElement("div");
      team2.className = "team";
      team2.textContent = "O‘yinchi " + (i * 2);

      match.appendChild(team1);
      match.appendChild(team2);
      column.appendChild(match);
    }

    bracket.appendChild(column);
  });

  document.getElementById("tournamentStatus").textContent =
    "Turnir setkasi tayyorlanmoqda";
}

createBracket();
