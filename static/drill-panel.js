// Sends the current plan to the TaksiTelsiz drill desk and shows here what happens there.
//
// The two sites are separate deployments. A unit accepts on TaksiTelsiz, and this page learns it
// by asking that site. Only the fields in `drill_request` leave this page, never the report text.

const POLL_MS = 1000;

const TEXT = {
  en: {
    send: "Send to the drill desk",
    again: "Send as a new drill",
    note: "Drill only. The units are simulated and nobody is sent. Only the priority, number of people, location and assembly area are sent, not your text.",
    sending: "Sending...",
    offline: "The drill desk could not be reached.",
    tooMany: "Too many drills were started from here. Try again in a few minutes.",
    ended: "This drill has ended.",
    team: "Open the team screen",
    both: "Show both sides and a QR code",
    help: "Accept on the team screen and the status here changes.",
    units: { rescue: "rescue team", vehicle: "evacuation vehicle" },
    simulated: "simulated",
    status: {
      offered: (unit) => `Waiting for an answer from ${unit}`,
      accepted: (unit) => `${unit} accepted and is on the way`,
      arrived: (unit) => `${unit} has arrived`,
      no_answer: () => "No unit accepted in time",
    },
    events: {
      received: () => "Request received by TaksiTelsiz",
      offered: (unit) => `Offered to ${unit}`,
      timeout: (unit) => `No answer from ${unit}, moving on`,
      declined: (unit) => `${unit} declined`,
      accepted: (unit) => `${unit} accepted`,
      arrived: (unit) => `${unit} arrived`,
      no_answer: () => "No unit left to ask",
    },
  },
  tr: {
    send: "Tatbikat masasına gönder",
    again: "Yeni tatbikat olarak gönder",
    note: "Yalnız tatbikat. Birimler temsilidir, kimse yola çıkmaz. Yazdığınız metin değil, yalnız öncelik, kişi sayısı, konum ve toplanma alanı gönderilir.",
    sending: "Gönderiliyor...",
    offline: "Tatbikat masasına ulaşılamadı.",
    tooMany: "Buradan çok fazla tatbikat başlatıldı. Birkaç dakika sonra yeniden deneyin.",
    ended: "Bu tatbikat sona erdi.",
    team: "Ekip ekranını aç",
    both: "İki tarafı ve QR kodu göster",
    help: "Ekip ekranında kabul edin, buradaki durum değişsin.",
    units: { rescue: "kurtarma ekibi", vehicle: "tahliye aracı" },
    simulated: "temsili",
    status: {
      offered: (unit) => `Yanıt bekleniyor: ${unit}`,
      accepted: (unit) => `${unit} kabul etti, yolda`,
      arrived: (unit) => `${unit} vardı`,
      no_answer: () => "Hiçbir birim zamanında kabul etmedi",
    },
    events: {
      received: () => "TaksiTelsiz isteği aldı",
      offered: (unit) => `Teklif edildi: ${unit}`,
      timeout: (unit) => `${unit} yanıt vermedi, sıradakine geçiliyor`,
      declined: (unit) => `${unit} reddetti`,
      accepted: (unit) => `${unit} kabul etti`,
      arrived: (unit) => `${unit} vardı`,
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
    this.find("button").addEventListener("click", () => this.send());
    setInterval(() => this.refresh(), POLL_MS);
  }

  find(selector) {
    return this.root.querySelector(selector);
  }

  /** Start over for a new report. Without a known place there is nothing to send. */
  reset(request) {
    this.request = request;
    this.drill = null;
    this.message = "";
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
    const request = this.request;
    const button = this.find("button");
    button.disabled = true;
    this.message = "sending";
    this.render();
    try {
      const res = await fetch(`${this.desk}/api/drill/requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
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
    if (!drill || drill.status === "arrived" || this.message === "ended") return;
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
    this.find("button").textContent = drill ? text.again : text.send;
    this.find("[data-drill=note]").textContent = text.note;
    this.find("[data-drill=message]").textContent = this.message ? text[this.message] : "";
    this.find("[data-drill=live]").hidden = !drill;
    if (!drill) return;

    const status = this.find("[data-drill=status]");
    const statusText = text.status[drill.status](name(drill.unit));
    if (status.textContent !== statusText) status.textContent = statusText;
    status.className = `drill-status ${drill.status}`;
    this.find("[data-drill=help]").textContent = drill.status === "offered" ? text.help : "";
    for (const [key, suffix] of [["team", "/team"], ["both", ""]]) {
      const link = this.find(`[data-drill=${key}]`);
      link.textContent = text[key];
      link.href = `${this.desk}/drill.html#${drill.id}${suffix}`;
    }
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
