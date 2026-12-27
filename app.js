// Firebase Console -> Project settings -> Your apps -> Web app config qiymatlarini kiriting.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import { getDatabase, ref, onValue } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-database.js";

const firebaseConfig = {
  apiKey: "YOUR_FIREBASE_API_KEY",
  authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
  databaseURL: "https://YOUR_PROJECT_ID-default-rtdb.firebaseio.com",
  projectId: "YOUR_PROJECT_ID",
  appId: "YOUR_FIREBASE_APP_ID"
};
const BOT_USERNAME = "YOUR_BOT_USERNAME"; // @ belgisiz yozing
document.getElementById("botLink").href = `https://t.me/${BOT_USERNAME}`;
const bracket = document.getElementById("bracket");
const rounds = ["1/32 FINAL", "1/16 FINAL", "1/8 FINAL", "CHORAK FINAL", "YARIM FINAL", "FINAL"];
const esc = s => String(s ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function render(data={}) {
  const players = data.players || {};
  const matches = data.matches || {};
  const list = Object.values(matches);
  document.getElementById("players").textContent = `${Object.keys(players).length}/64`;
  document.getElementById("completed").textContent = list.filter(m=>m.status==="approved").length;
  const final = list.find(m=>m.round===6 && m.status==="approved");
  document.getElementById("champion").textContent = data.tournament?.championUsername ? "@"+data.tournament.championUsername : (final?.winnerUsername ? "@"+final.winnerUsername : "—");
  document.getElementById("status").textContent = data.tournament?.status === "started" ? "Turnir davom etmoqda" : "Ro‘yxatdan o‘tish / qur’a holati botda e’lon qilinadi";
  bracket.innerHTML = "";
  for(let r=1;r<=6;r++){
    const col=document.createElement("section"); col.className="round";
    const title=document.createElement("h3"); title.textContent=rounds[r-1]; col.appendChild(title);
    const roundMatches=list.filter(m=>m.round===r).sort((a,b)=>a.number-b.number);
    if(!roundMatches.length){const e=document.createElement("div");e.className="match empty";e.textContent="Hozircha juftliklar yo‘q";col.appendChild(e)}
    roundMatches.forEach(m=>{
      const card=document.createElement("div");card.className="match";
      const a=m.player1Username ? "@"+m.player1Username : "Aniqlanmoqda";
      const b=m.player2Username ? "@"+m.player2Username : "Aniqlanmoqda";
      const aWin=m.winnerId && m.winnerId===m.player1Id, bWin=m.winnerId && m.winnerId===m.player2Id;
      card.innerHTML=`<div class="team ${aWin?'winner':''}"><span>${esc(a)}</span><span class="score">${m.status==="approved"&&m.score1!=null?esc(m.score1):"—"}</span></div><div class="team ${bWin?'winner':''}"><span>${esc(b)}</span><span class="score">${m.status==="approved"&&m.score2!=null?esc(m.score2):"—"}</span></div><small>${m.status==="approved"?"TASDIQLANGAN":m.status==="pending"?"SUDYA TEKSHIRUVIDA":"KUTILMOQDA"}</small>`;
      col.appendChild(card);
    });
    bracket.appendChild(col);
  }
}
try {
  const app=initializeApp(firebaseConfig), db=getDatabase(app);
  onValue(ref(db,"tournament"), snap=>render(snap.val()||{}), err=>{
    bracket.innerHTML=`<div class="loading">Firebase ulanishida xatolik: ${esc(err.message)}</div>`;
  });
} catch(e) {
  bracket.innerHTML='<div class="loading">Avval app.js ichidagi Firebase sozlamalarini to‘ldiring.</div>';
}
