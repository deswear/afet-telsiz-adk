// Sends the current plan to the TaksiTelsiz drill desk and shows here what happens there.
//
// The two sites are separate deployments. A unit accepts on TaksiTelsiz, and this page learns it
// by asking that site. Only the fields in `drill_request` leave this page, never the report text.

const POLL_MS = 1000;
// A life threat goes to the simulated rescue team by itself after this long, unless a person stops it.
const COUNTDOWN_S = 10;
const EXERCISE_KEY = "afet-drill-exercise";

/** Drills sent from one tab share the simulated teams. The id is random and says nothing about the visitor. */
function exerciseId() {
  try {
    const saved = sessionStorage.getItem(EXERCISE_KEY);
    if (saved) return saved;
  } catch {
    // Without storage every drill gets an exercise of its own.
  }
  const id = Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) => byte.toString(16).padStart(2, "0")).join("");
  try {
    sessionStorage.setItem(EXERCISE_KEY, id);
  } catch {
    // As above.
  }
  return id;
}

const TEXT = {
  en: {
    send: "Send to the drill desk",
    again: "Send as a new drill",
    note: "Drill only. The units are simulated and nobody is sent. Only the priority, number of people, location and assembly area are sent, not your text.",
    countdown: "Life threat. Unless you stop it, this drill goes to the simulated rescue team by itself.",
    seconds: (n) => `${n} s`,
    stop: "Stop",
    stopped: "Stopped. Nothing was sent.",
    sending: "Sending...",
    offline: "The drill desk could not be reached.",
    tooMany: "Too many drills were started from here. Try again in a few minutes.",
    ended: "This drill has ended.",
    team: "Open the team screen",
    both: "Show both sides and a QR code",
    teams: "All teams and the queue",
    help: "Accept on the team screen and the status here changes.",
    units: { rescue: "rescue team", vehicle: "evacuation vehicle" },
    simulated: "simulated",
    status: {
      offered: (unit) => `Waiting for an answer from ${unit}`,
      accepted: (unit) => `${unit} accepted and is on the way`,
      arrived: (unit) => `${unit} has arrived`,
      finished: (unit) => `${unit} has finished the case`,
      waiting: (_, position) => `Every team is busy. Number ${position} in the queue`,
      no_answer: () => "No unit accepted in time",
    },
    events: {
      received: () => "Request received by TaksiTelsiz",
      offered: (unit) => `Offered to ${unit}`,
      timeout: (unit) => `No answer from ${unit}, moving on`,
      declined: (unit) => `${unit} declined`,
      accepted: (unit) => `${unit} accepted`,
      arrived: (unit) => `${unit} arrived`,
      finished: (unit) => `${unit} finished and is free again`,
      waiting: () => "Every team is busy, waiting in the queue",
      no_answer: () => "No unit left to ask",
    },
  },
  tr: {
    send: "Tatbikat masasına gönder",
    again: "Yeni tatbikat olarak gönder",
    note: "Yalnız tatbikat. Birimler temsilidir, kimse yola çıkmaz. Yazdığınız metin değil, yalnız öncelik, kişi sayısı, konum ve toplanma alanı gönderilir.",
    countdown: "Hayati tehlike. Durdurmazsanız bu tatbikat temsili kurtarma ekibine kendiliğinden gider.",
    seconds: (n) => `${n} sn`,
    stop: "Durdur",
    stopped: "Durduruldu. Hiçbir şey gönderilmedi.",
    sending: "Gönderiliyor...",
    offline: "Tatbikat masasına ulaşılamadı.",
    tooMany: "Buradan çok fazla tatbikat başlatıldı. Birkaç dakika sonra yeniden deneyin.",
    ended: "Bu tatbikat sona erdi.",
    team: "Ekip ekranını aç",
    both: "İki tarafı ve QR kodu göster",
    teams: "Bütün ekipler ve sıra",
    help: "Ekip ekranında kabul edin, buradaki durum değişsin.",
    units: { rescue: "kurtarma ekibi", vehicle: "tahliye aracı" },
    simulated: "temsili",
    status: {
      offered: (unit) => `Yanıt bekleniyor: ${unit}`,
      accepted: (unit) => `${unit} kabul etti, yolda`,
      arrived: (unit) => `${unit} vardı`,
      finished: (unit) => `${unit} işi bitirdi`,
      waiting: (_, position) => `Bütün ekipler meşgul. Sırada ${position}. istek`,
      no_answer: () => "Hiçbir birim zamanında kabul etmedi",
    },
    events: {
      received: () => "TaksiTelsiz isteği aldı",
      offered: (unit) => `Teklif edildi: ${unit}`,
      timeout: (unit) => `${unit} yanıt vermedi, sıradakine geçiliyor`,
      declined: (unit) => `${unit} reddetti`,
      accepted: (unit) => `${unit} kabul etti`,
      arrived: (unit) => `${unit} vardı`,
      finished: (unit) => `${unit} işi bitirdi, yeniden boşta`,
      waiting: () => "Bütün ekipler meşgul, sırada bekliyor",
      no_answer: () => "Sorulacak birim kalmadı",
    },
  },
};

export class DrillPanel {
  constructor(root) {
    this.root = root;
    this.desk = "";
    this.lang = "en";
    this.reset(null);
    this.find("button.primary").addEventListener("click", () => this.send());
    this.find("[data-drill=stop]").addEventListener("click", () => this.stop());
    setInterval(() => this.refresh(), POLL_MS);
  }

  find(selector) {
    return this.root.querySelector(selector);
  }

  /**
   * Start over for a new report. Without a known place there is nothing to send.
   * `byPerson` is true when a visitor ran the report. Only then may a life threat be sent by the
   * countdown: a report run by the assistant or on page load still needs a click or a consent.
   */
  reset(request, byPerson = false) {
    this.cancelCountdown();
    this.request = request;
    this.drill = null;
    this.message = "";
    if (byPerson && this.desk && request?.priority === "P1_LIFE_THREAT") this.startCountdown();
    this.render();
  }

  startCountdown() {
    this.sendAt = Date.now() + COUNTDOWN_S * 1000;
    this.timer = setInterval(() => {
      if (Date.now() >= this.sendAt) this.send();
      else this.render();
    }, 1000);
  }

  cancelCountdown() {
    clearInterval(this.timer);
    this.sendAt = null;
  }

  /** Stop counting while a new report is being read. */
  hold() {
    this.cancelCountdown();
    this.render();
  }

  stop() {
    this.cancelCountdown();
    this.message = "stopped";
    this.render();
  }

  setLang(lang) {
    this.lang = lang;
    this.render();
  }

  setDesk(url) {
    this.desk = url;
    this.render();
  }

  async send() {
    this.cancelCountdown();
    const request = this.request;
    const button = this.find("button.primary");
    button.disabled = true;
    this.message = "sending";
    this.render();
    try {
      const res = await fetch(`${this.desk}/api/drill/requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...request, exercise_id: exerciseId() }),
      });
      const data = await res.json();
      // The visitor may have run another report while this one was on its way.
      if (request === this.request) {
        this.message = res.ok ? "" : res.status === 429 ? "tooMany" : "offline";
        if (res.ok) this.drill = data.drill;
      }
    } catch {
      if (request === this.request) this.message = "offline";
    }
    button.disabled = false;
    this.render();
  }

  async refresh() {
    const { drill } = this;
    if (!drill || drill.status === "finished" || this.message === "ended") return;
    try {
      const res = await fetch(`${this.desk}/api/drill/requests/${drill.id}`);
      const data = await res.json();
      if (this.drill?.id !== drill.id) return;
      this.message = res.ok ? "" : res.status === 404 ? "ended" : "offline";
      if (res.ok && data.drill.server_time >= this.drill.server_time) this.drill = data.drill;
    } catch {
      this.message = "offline";
    }
    this.render();
  }

  render() {
    const text = TEXT[this.lang];
    this.root.hidden = !this.request || !this.desk;
    if (this.root.hidden) return;
    const { drill } = this;
    const name = (unit) => (unit ? `${unit.district} ${text.units[unit.kind]} (${text.simulated})` : "");
    this.find("button.primary").textContent = drill ? text.again : text.send;
    this.find("[data-drill=note]").textContent = text.note;
    this.find("[data-drill=message]").textContent = this.message ? text[this.message] : "";
    this.find("[data-drill=countdown]").hidden = !this.sendAt;
    if (this.sendAt) {
      const notice = this.find("[data-drill=countdown-text]");
      // Changed only once, so a screen reader does not repeat it every second.
      if (notice.textContent !== text.countdown) notice.textContent = text.countdown;
      this.find("[data-drill=seconds]").textContent = text.seconds(Math.ceil((this.sendAt - Date.now()) / 1000));
      this.find("[data-drill=stop]").textContent = text.stop;
    }
    this.find("[data-drill=live]").hidden = !drill;
    if (!drill) return;

    const status = this.find("[data-drill=status]");
    const statusText = text.status[drill.status](name(drill.unit), drill.queue_position);
    if (status.textContent !== statusText) status.textContent = statusText;
    status.className = `drill-status ${drill.status}`;
    this.find("[data-drill=help]").textContent = drill.status === "offered" ? text.help : "";
    for (const [key, suffix] of [["team", "/team"], ["both", ""]]) {
      const link = this.find(`[data-drill=${key}]`);
      link.textContent = text[key];
      link.href = `${this.desk}/drill.html#${drill.id}${suffix}`;
    }
    const teams = this.find("[data-drill=teams]");
    teams.hidden = !drill.exercise_id;
    teams.textContent = text.teams;
    teams.href = `${this.desk}/teams.html#${drill.exercise_id}`;
    const clock = new Intl.DateTimeFormat(this.lang, { hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
    this.find("[data-drill=log]").replaceChildren(
      ...drill.log.map((step) => {
        const row = document.createElement("li");
        const time = document.createElement("time");
        time.textContent = clock.format(step.at);
        const what = document.createElement("span");
        what.textContent = text.events[step.event](name(step.unit));
        row.append(time, what);
        return row;
      }),
    );
  }
}
