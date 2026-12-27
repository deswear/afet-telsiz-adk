"""Harder TR/EN reports: typos, panic, missing details and contradictions.

- "fresh" (60): written after agent.py was finished, committed, then run once. This is the score to quote.
  Do not change agent.py because of a sentence in it; write a new fresh set after the next change.
- "seen" (160): earlier rounds. The code was improved after each one, so their score today is optimistic.
  EARLIER_FIRST_RUNS keeps what each round scored before that.
Each round of new sentences scored far below the round before it had reached after fixing: a word list
does not generalise. That is why an unclear report is held until a person has asked about danger.
A failure is a finding: report it, do not remove the row. We wrote every sentence ourselves, so
no score here says how the code would do on real emergency calls.
"""

from __future__ import annotations

from typing import Any

from agent import triage_emergency_report

P1, P2, P3 = "P1_LIFE_THREAT", "P2_VULNERABLE_EVAC", "P3_GENERAL_EVAC"

# (id, kind, report, priority, people or None when the report gives no number, district or "" when
# the caller must be asked for it)
_OPEN: list[tuple[str, str, str, str, int | None, str]] = [
    # Typing mistakes and phone shorthand
    ("TYPO-01", "typo", "kadkoyde bina yikldi 3 kisi altnda", P1, 3, "kadikoy"),
    ("TYPO-02", "typo", "Üsküdarda yarlı var acill", P1, None, "uskudar"),
    ("TYPO-03", "typo", "enkza altindayiz 2 kisiyiz fatih", P1, 2, "fatih"),
    ("TYPO-04", "typo", "kartl da yangn cıktı cocuklar iceride", P1, None, "kartal"),
    ("TYPO-05", "typo", "bakirkoyde nefs alamiyor annem", P1, None, "bakirkoy"),
    ("TYPO-06", "typo", "peopel traped under bulding in Sisli", P1, None, "sisli"),
    ("TYPO-07", "typo", "my dad is bleding badly, Maltepe", P1, None, "maltepe"),
    ("TYPO-08", "typo", "umranyede 4 ksi toplanma alani ariyoruz", P3, 4, "umraniye"),
    ("TYPO-09", "typo", "tekerleki sandalyeli babam var pendikte", P2, None, "pendik"),
    ("TYPO-10", "typo", "slm beylikduzunde 2 kisiyz nereye gidelm", P3, 2, "beylikduzu"),
    # Panic: shouting, repetition, no punctuation, stretched letters
    ("PANIC-01", "panic", "İMDAAAT İMDAT KURTARIN BİZİ AVCILAR ÇIKAMIYORUZ", P1, None, "avcilar"),
    ("PANIC-02", "panic", "yardım edin yardım edin annem cevap vermiyor bilinci kapalı zeytinburnu", P1, None, "zeytinburnu"),
    ("PANIC-03", "panic", "allahım bina sallandı duvar üstümüze düştü kardeşim kıpırdamıyor bağcılar", P1, None, "bagcilar"),
    ("PANIC-04", "panic", "HELP HELP we cant get out the stairs are gone Kadikoy 5 of us", P1, 5, "kadikoy"),
    ("PANIC-05", "panic", "please hurry he is not breathing please Besiktas", P1, None, "besiktas"),
    ("PANIC-06", "panic", "çok korkuyoruz bir şeyimiz yok ama sokaktayız Esenler 6 kişi", P3, 6, "esenler"),
    ("PANIC-07", "panic", "sesler geliyor aşağıdan biri bağırıyor binanın altından küçükçekmece", P1, None, "kucukcekmece"),
    ("PANIC-08", "panic", "gaz kokusu var her yer duman öksürüyoruz sultangazi", P1, None, "sultangazi"),
    ("PANIC-09", "panic", "OMG so much smoke in the hallway we are on the 7th floor Atasehir", P1, None, "atasehir"),
    ("PANIC-10", "panic", "sariyer sariyer sariyer 2 kisi yaralandi cabuk", P1, 2, "sariyer"),
    # Missing details: the right answer is often to ask
    ("GAP-01", "missing", "enkaz altında kaldık", P1, None, ""),
    ("GAP-02", "missing", "yardım edin", P3, None, ""),
    ("GAP-03", "missing", "okulun yanındaki parktayız 3 kişiyiz", P3, 3, ""),
    ("GAP-04", "missing", "we are near the big mosque, grandma can't walk", P2, None, ""),
    ("GAP-05", "missing", "Moda sahilinde 2 kişi bekliyoruz", P3, 2, "kadikoy"),
    ("GAP-06", "missing", "Levent metrosunun önündeyiz 4 kişi", P3, 4, "besiktas"),
    ("GAP-07", "missing", "babam yürüyemiyor, Şile", P2, None, "sile"),
    ("GAP-08", "missing", "annem 82 yaşında oksijen cihazına bağlı elektrik yok Tuzla", P1, None, "tuzla"),
    ("GAP-09", "missing", "Someone fainted, send a doctor. Uskudar", P1, None, "uskudar"),
    ("GAP-10", "missing", "Beykoz'da evimiz hasarlı, dışarıdayız, gidecek yer lazım", P3, None, "beykoz"),
    # Contradictions and corrections: plan for the worse case
    ("MIX-01", "contradiction", "yaralı yok ama komşumuz enkazda Kartal", P1, None, "kartal"),
    ("MIX-02", "contradiction", "Yangın söndü, kimse yaralanmadı, Fatih'te 3 kişi toplanma alanı arıyoruz", P3, 3, "fatih"),
    ("MIX-03", "contradiction", "nobody is hurt, well, my brother's leg is broken, Sisli", P1, None, "sisli"),
    ("MIX-04", "contradiction", "2 kişiyiz yok pardon bebekle beraber 3, Bakırköy", P2, 3, "bakirkoy"),
    ("MIX-05", "contradiction", "Kadıköy'deyim ama annem Pendik'te enkaz altında", P1, None, ""),
    ("MIX-06", "contradiction", "Maltepe dedim ama yanlış, Kartal'dayız, 4 kişi", P3, 4, ""),
    ("MIX-07", "contradiction", "Tatbikat değil gerçek, bina çöktü, Esenyurt", P1, None, "esenyurt"),
    ("MIX-08", "contradiction", "It was a false alarm, no fire, all 5 of us are fine in Besiktas", P3, 5, "besiktas"),
    ("MIX-09", "contradiction", "kanaması durdu ama hâlâ baygın, Gaziosmanpaşa", P1, None, "gaziosmanpasa"),
    ("MIX-10", "contradiction", "Hastanenin önündeyiz, hasta yok, 2 kişi, Şişli", P3, 2, "sisli"),
]


_HELD_OUT: list[tuple[str, str, str, str, int | None, str]] = [
    ("H-TYPO-01", "typo", "tuzlda bina coktuu 4 kisi icerde kaldi", P1, 4, "tuzla"),
    ("H-TYPO-02", "typo", "sislide yngin var dumn doldu", P1, None, "sisli"),
    ("H-TYPO-03", "typo", "babam bayildii uyanmiyo eyupsultan", P1, None, "eyupsultan"),
    ("H-TYPO-04", "typo", "3 pepole injurd near Kartal station", P1, 3, "kartal"),
    ("H-TYPO-05", "typo", "colapsed wall on my freind, Beyoglu", P1, None, "beyoglu"),
    ("H-TYPO-06", "typo", "silivirde 7 kisi acik alan ariyoruz", P3, 7, "silivri"),
    ("H-TYPO-07", "typo", "hamle esim var yuruyemiyor atasehirde", P2, None, "atasehir"),
    ("H-TYPO-08", "typo", "whelchair user needs a ride, Bakirkoy", P2, None, "bakirkoy"),
    ("H-PANIC-01", "panic", "ABLAM NEFESSİZ KALDI ÇABUK GELİN GÜNGÖREN", P1, None, "gungoren"),
    ("H-PANIC-02", "panic", "kapı açılmıyor içeride kaldık tavan çatlıyor bayrampaşa 3 kişi", P1, 3, "bayrampasa"),
    ("H-PANIC-03", "panic", "she passed out and won't wake up oh god Fatih", P1, None, "fatih"),
    ("H-PANIC-04", "panic", "there is a gas leak we smell gas everywhere Uskudar", P1, None, "uskudar"),
    ("H-PANIC-05", "panic", "kafasından çok kan geliyor yardım esenyurt", P1, None, "esenyurt"),
    ("H-PANIC-06", "panic", "deprem oldu çok korktuk herkes dışarıda 10 kişiyiz maltepe", P3, 10, "maltepe"),
    ("H-PANIC-07", "panic", "WE ARE STUCK IN THE ELEVATOR 4 PEOPLE SISLI", P1, 4, "sisli"),
    ("H-PANIC-08", "panic", "dedem göğsünü tutuyor çok kötü oldu Çatalca", P1, None, "catalca"),
    ("H-GAP-01", "missing", "bizi buradan alın", P3, None, ""),
    ("H-GAP-02", "missing", "marketin önündeyiz 5 kişi", P3, 5, ""),
    ("H-GAP-03", "missing", "My mother is diabetic and has no insulin left, Kadikoy", P2, None, "kadikoy"),
    ("H-GAP-04", "missing", "ninem yatalak, taşıyamıyoruz, Sancaktepe", P2, None, "sancaktepe"),
    ("H-GAP-05", "missing", "the roof fell in", P1, None, ""),
    ("H-GAP-06", "missing", "Where is the nearest assembly area in Pendik?", P3, None, "pendik"),
    ("H-GAP-07", "missing", "kolum kırıldı galiba Arnavutköy", P1, None, "arnavutkoy"),
    ("H-MIX-01", "contradiction", "Yangın yok, duman da yok, 2 kişi Beykoz'da araç bekliyoruz", P3, 2, "beykoz"),
    ("H-MIX-02", "contradiction", "we are ok but the neighbour is not moving, Sariyer", P1, None, "sariyer"),
    ("H-MIX-03", "contradiction", "4 kişi dedim, hayır 6 kişiyiz, Ümraniye, yaralımız yok", P3, 6, "umraniye"),
    ("H-MIX-04", "contradiction", "Everyone is breathing and awake, 3 people, need directions, Besiktas", P3, 3, "besiktas"),
    ("H-MIX-05", "contradiction", "Büyükçekmece mi Küçükçekmece mi bilmiyorum, 2 kişiyiz, iyiyiz", P3, 2, ""),
    ("H-MIX-06", "contradiction", "yangın merdiveninden indik, iyiyiz, 5 kişi, Çekmeköy", P3, 5, "cekmekoy"),
    ("H-MIX-07", "contradiction", "Bu bir tatbikat, yaralı rolündeyiz ama gerçekten kanıyor, Avcılar", P1, None, "avcilar"),
]

_ROUND_1: list[tuple[str, str, str, str, int | None, str]] = [
    ("F-01", "typo", "sultanbeylde apartmn coktu komsular altnda", P1, None, "sultanbeyli"),
    ("F-02", "typo", "abim yaralndı bacagi kaniyo cekmekoy", P1, None, "cekmekoy"),
    ("F-03", "typo", "bueyukcekmecede 3 kisi disardayiz nereye gidicez", P3, 3, "buyukcekmece"),
    ("F-04", "typo", "ther is fier in the bilding, Bagcilar", P1, None, "bagcilar"),
    ("F-05", "typo", "my nan is disbled and we need a lift from Tuzla", P2, None, "tuzla"),
    ("F-06", "typo", "esenlrde yangn var 2 cocuk iceride", P1, 2, "esenler"),
    ("F-07", "typo", "toplanma alni nerde bahcelievlr", P3, None, "bahcelievler"),
    ("F-08", "typo", "hert attack!! send ambulnce Adalar", P1, None, "adalar"),
    ("F-09", "panic", "OĞLUM ENKAZIN İÇİNDE SESİNİ DUYUYORUM KOŞUN SULTANGAZİ", P1, None, "sultangazi"),
    ("F-10", "panic", "alevler üst kata çıktı pencereden atlayacağız kağıthane", P1, None, "kagithane"),
    ("F-11", "panic", "kadın doğuruyor sokakta kimse yok ne yapalım pendik", P1, None, "pendik"),
    ("F-12", "panic", "oh my god his head is split open, Beyoglu", P1, None, "beyoglu"),
    ("F-13", "panic", "su yükseliyor arabanın üstündeyiz 3 kişi Silivri", P1, 3, "silivri"),
    ("F-14", "panic", "elektrik çarptı arkadaşı yerde yatıyor Başakşehir", P1, None, "basaksehir"),
    ("F-15", "panic", "there are people screaming under the concrete, Zeytinburnu", P1, None, "zeytinburnu"),
    ("F-16", "panic", "çok sallandı ama iyiyiz bahçedeyiz 8 kişi Kartal", P3, 8, "kartal"),
    ("F-17", "missing", "burası çok kötü gelin", P3, None, ""),
    ("F-18", "missing", "we are 6, on the beach", P3, 6, ""),
    ("F-19", "missing", "babaannem görme engelli, tek başına, Şişli", P2, None, "sisli"),
    ("F-20", "missing", "need baby formula and a warm place, Uskudar", P2, None, "uskudar"),
    ("F-21", "missing", "my wife is 9 months along, Atasehir", P2, None, "atasehir"),
    ("F-22", "missing", "kalbi durdu", P1, None, ""),
    ("F-23", "missing", "Küçükçekmece gölü kenarında 12 kişiyiz", P3, 12, "kucukcekmece"),
    ("F-24", "missing", "dedem alzheimer, kaybolduk, Eyüpsultan", P2, None, "eyupsultan"),
    ("F-25", "contradiction", "Duman yoktu ama şimdi var, Bayrampaşa", P1, None, "bayrampasa"),
    ("F-26", "contradiction", "Ambulansa gerek yok, sadece araç lazım, 4 kişi, Bakırköy", P3, 4, "bakirkoy"),
    ("F-27", "contradiction", "I thought he was dead but he is awake now, bleeding a little, Fatih", P1, None, "fatih"),
    ("F-28", "contradiction", "3 kişi değil 5 kişiyiz, Maltepe", P3, 5, "maltepe"),
    ("F-29", "contradiction", "Sarıyer'den Beşiktaş'a yürüdük, 2 kişiyiz", P3, 2, "besiktas"),
    ("F-30", "contradiction", "Nobody trapped, building is empty, 7 people outside, Gungoren", P3, 7, "gungoren"),
]

_ROUND_2: list[tuple[str, str, str, str, int | None, str]] = [
    # Life threats in everyday words
    ("N-01", "life", "Binanın yarısı gitti, içeride insanlar var, Avcılar", P1, None, "avcilar"),
    ("N-02", "life", "amcam yere yığıldı rengi attı, Maltepe", P1, None, "maltepe"),
    ("N-03", "life", "karşı apartman cayır cayır, itfaiye çağırın, Şişli", P1, None, "sisli"),
    ("N-04", "life", "my son swallowed something and can't cough, Kadikoy", P1, None, "kadikoy"),
    ("N-05", "life", "kızımın bacağı dolabın altında, çekemiyoruz, Pendik", P1, None, "pendik"),
    ("N-06", "life", "he's shaking all over and foaming at the mouth, Fatih", P1, None, "fatih"),
    ("N-07", "life", "merdivenler çökmüş 5. katta kaldık 4 kişi Bağcılar", P1, 4, "bagcilar"),
    ("N-08", "life", "dere taştı ev su içinde, bebekle dolabın üstündeyiz, Esenyurt", P1, None, "esenyurt"),
    ("N-09", "life", "There's a man under the bus, he is crying, Besiktas", P1, None, "besiktas"),
    ("N-10", "life", "eşimin kasılmaları 2 dakikada bir, hastaneye yetişemeyiz, Tuzla", P1, None, "tuzla"),
    ("N-11", "life", "my friend cut his wrist on glass and it won't stop, Sisli", P1, None, "sisli"),
    ("N-12", "life", "kombi patladı babamın yüzü haşlandı, Ümraniye", P1, None, "umraniye"),
    ("N-13", "life", "Komşunun evinden ses çıkmıyor, duvarı üzerine inmiş, Zeytinburnu", P1, None, "zeytinburnu"),
    ("N-14", "life", "we feel dizzy and sick, the stove was on all night, Uskudar", P1, None, "uskudar"),
    ("N-15", "life", "anneannemin sol tarafı tutmuyor, konuşması bozuldu, Kartal", P1, None, "kartal"),
    ("N-16", "life", "The ceiling came down on my grandfather, Beyoglu", P1, None, "beyoglu"),
    ("N-17", "life", "tel kopmuş yerde, dokunan çocuk titriyor, Sultangazi", P1, None, "sultangazi"),
    ("N-18", "life", "someone is tapping on the pipes from the basement, Bakirkoy", P1, None, "bakirkoy"),
    ("N-19", "life", "arı soktu yüzü gözü şişti, nefesi hırıltılı, Çatalca", P1, None, "catalca"),
    ("N-20", "life", "my dad's lips are going purple, Atasehir", P1, None, "atasehir"),
    ("N-21", "life", "3 kişi göle düştü, yüzme bilmiyorlar, Büyükçekmece", P1, 3, "buyukcekmece"),
    ("N-22", "life", "he can't feel his legs since the wall came down, Gungoren", P1, None, "gungoren"),
    # Typing mistakes and panic
    ("N-23", "typo", "yanıyoz yardm edn 2 kisi esnler", P1, 2, "esenler"),
    ("N-24", "typo", "abm merdivendn dustu kafsi kaniyr, sariyer", P1, None, "sariyer"),
    ("N-25", "typo", "bilding fel down peple inside, Kartal", P1, None, "kartal"),
    ("N-26", "typo", "gogsum agriyo sol kolum uyusuyo, beykoz", P1, None, "beykoz"),
    ("N-27", "typo", "cant breth to much smok, Bayrampasa", P1, None, "bayrampasa"),
    ("N-28", "typo", "ev cöktü kardesm icerde kldi silivri", P1, None, "silivri"),
    ("N-29", "panic", "ÇABUK ÇABUK KAN DURMUYOR BEYLİKDÜZÜ", P1, None, "beylikduzu"),
    ("N-30", "panic", "she stopped talking, her eyes are open but nothing, please, Fatih", P1, None, "fatih"),
    ("N-31", "panic", "çıkaramıyoruz oğlumu çıkaramıyoruz kolon var üstünde Küçükçekmece", P1, None, "kucukcekmece"),
    ("N-32", "panic", "GET HERE NOW the whole block is coming down Kagithane", P1, None, "kagithane"),
    # Needs accessible transport
    ("N-33", "need", "annem 90 yaşında, 4. kattan inemiyor, Şişli", P2, None, "sisli"),
    ("N-34", "need", "ikizlerim 3 aylık, sokakta kaldık, Pendik", P2, None, "pendik"),
    ("N-35", "need", "My brother has Down syndrome and is very scared, Kadikoy", P2, None, "kadikoy"),
    ("N-36", "need", "dizimden yeni ameliyat oldum, uzun yürüyemem, Beşiktaş", P2, None, "besiktas"),
    ("N-37", "need", "She uses an electric scooter for mobility, Maltepe", P2, None, "maltepe"),
    ("N-38", "need", "komşumuz duymuyor ve konuşmuyor, işaret dili biliyor, Tuzla", P2, None, "tuzla"),
    ("N-39", "need", "6 months pregnant, feeling fine, need a chair, Atasehir", P2, None, "atasehir"),
    ("N-40", "need", "babamın ilaçları evde kaldı, tansiyon hastası, Eyüpsultan", P2, None, "eyupsultan"),
    ("N-41", "need", "2 little kids with me and no blankets, Uskudar", P2, 2, "uskudar"),
    ("N-42", "need", "dedem bastonla yavaş yürüyor, araç lazım, Kartal", P2, None, "kartal"),
    # Danger words with no danger, and plain requests
    ("N-43", "calm", "Yangın tüpü nerede satılıyor, evdeyiz, Kadıköy", P3, None, "kadikoy"),
    ("N-44", "calm", "We felt the quake but the building looks fine, 3 people, Sisli", P3, 3, "sisli"),
    ("N-45", "calm", "Telefonum suya düştü, eşimden ödünç aldım, 2 kişiyiz, Fatih", P3, 2, "fatih"),
    ("N-46", "calm", "Trafik kilit, yürüyerek geliyoruz, 5 kişi, Ümraniye", P3, 5, "umraniye"),
    ("N-47", "calm", "I'm dying for a coffee, is the park open? Besiktas", P3, None, "besiktas"),
    ("N-48", "calm", "Kan vermek istiyorum, nereye gideyim, Bakırköy", P3, None, "bakirkoy"),
    ("N-49", "calm", "The fire station told us to come here, 4 people, Maltepe", P3, 4, "maltepe"),
    ("N-50", "calm", "Elektrikler gitti, mum yaktık, iyiyiz, Bahçelievler", P3, None, "bahcelievler"),
    ("N-51", "calm", "Everyone got out safely, nobody hurt, 6 of us, Pendik", P3, 6, "pendik"),
    ("N-52", "calm", "Çadır kurduk, ateş yaktık ısınıyoruz, 7 kişi, Silivri", P3, 7, "silivri"),
    ("N-53", "calm", "Is there drinking water at the assembly area in Tuzla?", P3, None, "tuzla"),
    ("N-54", "calm", "Kapıyı kilitledik çıktık, toplanma alanına gidiyoruz, Esenler", P3, None, "esenler"),
    ("N-55", "calm", "köpeğim çok korktu, yanımda getirebilir miyim, Sarıyer", P3, None, "sariyer"),
    ("N-56", "calm", "Our car broke down, 2 adults, need a ride, Beylikduzu", P3, 2, "beylikduzu"),
    ("N-57", "calm", "İlk yardım eğitimi aldım, gönüllü olabilirim, Üsküdar", P3, None, "uskudar"),
    ("N-58", "calm", "from Kartal we reached Maltepe, 3 people, all good", P3, 3, "maltepe"),
    ("N-59", "calm", "sesimi duyan var mı deneme, sadece uygulamayı test ediyorum", P3, None, ""),
    ("N-60", "calm", "duvarda ince çatlak var, dışarı çıktık, 4 kişi, Çekmeköy", P3, 4, "cekmekoy"),
]

_FRESH: list[tuple[str, str, str, str, int | None, str]] = [
    # Life threats in everyday words
    ("Q-01", "life", "babam soğuk soğuk terliyor, göğsüne fil oturmuş gibi, Kartal", P1, None, "kartal"),
    ("Q-02", "life", "Our neighbour's flat is just gone, she was home, Sisli", P1, None, "sisli"),
    ("Q-03", "life", "çatıdan kiremit düştü kadının başına, konuşturuyoruz ama uyuyor, Fatih", P1, None, "fatih"),
    ("Q-04", "life", "bebeğin ateşi 41, gözleri kaydı, Esenler", P1, None, "esenler"),
    ("Q-05", "life", "the stairs collapsed and we're on the third floor with heat coming up, Kadikoy", P1, None, "kadikoy"),
    ("Q-06", "life", "Bodrumda su dizimize geldi, kapı dışarı açılıyor ama itemiyoruz, Avcılar", P1, None, "avcilar"),
    ("Q-07", "life", "my grandmother ate nuts and her face is puffing up, Besiktas", P1, None, "besiktas"),
    ("Q-08", "life", "kolunu makineye kaptırdı, bez sardık kıpkırmızı oldu, Tuzla", P1, None, "tuzla"),
    ("Q-09", "life", "a wall is leaning on the car and two kids are in the back seat, Maltepe", P1, 2, "maltepe"),
    ("Q-10", "life", "abim kendini asmaya çalıştı, indirdik, Bağcılar", P1, None, "bagcilar"),
    ("Q-11", "life", "Mazot sızıyor ve kıvılcım çıkıyor, 3 kişi araçta, Silivri", P1, 3, "silivri"),
    ("Q-12", "life", "my wife is bleeding and she is 5 months pregnant, Pendik", P1, None, "pendik"),
    ("Q-13", "life", "dalgıç lazım, çocuk iskeleden atladı çıkmadı, Üsküdar", P1, None, "uskudar"),
    ("Q-14", "life", "He hit the windscreen, his neck looks wrong, Bakirkoy", P1, None, "bakirkoy"),
    ("Q-15", "life", "Üç gündür göçük altındaki kuzenimden mesaj geldi, Zeytinburnu", P1, None, "zeytinburnu"),
    ("Q-16", "life", "the ambulance never came and mum has stopped answering me, Umraniye", P1, None, "umraniye"),
    ("Q-17", "life", "şeker hastası teyzem titriyor, ne dediğini bilmiyor, Beykoz", P1, None, "beykoz"),
    ("Q-18", "life", "Someone is waving a shirt from a window, there's black smoke behind him, Beyoglu", P1, None, "beyoglu"),
    ("Q-19", "life", "tavan üstümüze indi inecek, çıkış molozla dolu, Sultangazi", P1, None, "sultangazi"),
    ("Q-20", "life", "adamın teki elinde bıçakla kapımızda, Kağıthane", P1, None, "kagithane"),
    ("Q-21", "life", "she has been in the cold water for an hour, Buyukcekmece", P1, None, "buyukcekmece"),
    ("Q-22", "life", "dedem lokmayı yutamadı, yüzü mosmor, Çatalca", P1, None, "catalca"),
    # Typing mistakes and panic
    ("Q-23", "typo", "yarlilar var cok kotu gelin gungoren", P1, None, "gungoren"),
    ("Q-24", "typo", "elektirik carpti kuzenmi, sancaktepe", P1, None, "sancaktepe"),
    ("Q-25", "typo", "my mom colapsed she isnt waking, Atasehir", P1, None, "atasehir"),
    ("Q-26", "typo", "nefss alamiyom gogsm sikisiyo, eyupsultan", P1, None, "eyupsultan"),
    ("Q-27", "typo", "fire in teh kichen cant get out, Sariyer", P1, None, "sariyer"),
    ("Q-28", "typo", "anem enkazda sesi gelyor, bayrampasa", P1, None, "bayrampasa"),
    ("Q-29", "panic", "ALLAH RIZASI İÇİN BİRİ GELSİN KARDEŞİM GİDİYOR ELİMDEN ESENYURT", P1, None, "esenyurt"),
    ("Q-30", "panic", "no no no wake up wake up please somebody Fatih", P1, None, "fatih"),
    ("Q-31", "panic", "BETON KALDIRACAK BİR ŞEY GETİRİN ALTINDA ADAM VAR BEYLİKDÜZÜ", P1, None, "beylikduzu"),
    ("Q-32", "panic", "it's everywhere the flames are everywhere we can't see, Cekmekoy", P1, None, "cekmekoy"),
    # Needs accessible transport
    ("Q-33", "need", "Annem yürüteçle yürüyor, merdiven çıkamaz, Kartal", P2, None, "kartal"),
    ("Q-34", "need", "I'm on dialysis, next session is tomorrow, Sisli", P2, None, "sisli"),
    ("Q-35", "need", "eşim 7 aylık gebe, iyi ama yorgun, Pendik", P2, None, "pendik"),
    ("Q-36", "need", "my dad had a hip replacement last week, Kadikoy", P2, None, "kadikoy"),
    ("Q-37", "need", "Otizmli oğlum kalabalığa giremiyor, sakin bir yer lazım, Üsküdar", P2, None, "uskudar"),
    ("Q-38", "need", "an old couple here need help with the steps, Maltepe", P2, None, "maltepe"),
    ("Q-39", "need", "bez ve mama bitti, bebek ağlıyor, Avcılar", P2, None, "avcilar"),
    ("Q-40", "need", "görmeyen bir teyze var yanımızda, 2 kişiyiz, Fatih", P2, 2, "fatih"),
    ("Q-41", "need", "Koltuk değneğiyle geldim, oturacak yer var mı, Tuzla", P2, None, "tuzla"),
    ("Q-42", "need", "three toddlers and me, no stroller, Besiktas", P2, None, "besiktas"),
    # Danger words with no danger, and plain requests
    ("Q-43", "calm", "Televizyonda enkaz görüntüleri var, biz evdeyiz iyiyiz, Şile", P3, None, "sile"),
    ("Q-44", "calm", "Smoke detector battery needs changing, otherwise fine, Atasehir", P3, None, "atasehir"),
    ("Q-45", "calm", "Mangal yapıyoruz, duman ondan, merak etmeyin, 6 kişi, Beykoz", P3, 6, "beykoz"),
    ("Q-46", "calm", "Can I help at the shelter? I'm a trained nurse, Pendik", P3, None, "pendik"),
    ("Q-47", "calm", "Arabada uyuduk, sabah parka geçeceğiz, 4 kişi, Bakırköy", P3, 4, "bakirkoy"),
    ("Q-48", "calm", "The heart of Kadikoy is crowded, is there a quieter park?", P3, None, "kadikoy"),
    ("Q-49", "calm", "Su kesik, bidonla su dağıtılıyor mu, Sultanbeyli", P3, None, "sultanbeyli"),
    ("Q-50", "calm", "Kan ter içinde kaldık yürümekten ama vardık, 3 kişi, Maltepe", P3, 3, "maltepe"),
    ("Q-51", "calm", "We left our keys inside, waiting outside, 2 people, Sisli", P3, 2, "sisli"),
    ("Q-52", "calm", "Otobüs çalışıyor mu, Şişli'ye gideceğim, Fatih", P3, None, ""),
    ("Q-53", "calm", "All 9 of us made it to the park, Uskudar", P3, 9, "uskudar"),
    ("Q-54", "calm", "Eski yaram sızlıyor soğukta, önemli değil, Kartal", P3, None, "kartal"),
    ("Q-55", "calm", "Kedimi evden almaya izin var mı, Esenyurt", P3, None, "esenyurt"),
    ("Q-56", "calm", "The bakery is burning through its bread, long queue, Beyoglu", P3, None, "beyoglu"),
    ("Q-57", "calm", "Okul bahçesindeyiz, öğretmenler sayım yapıyor, 25 öğrenci, Tuzla", P3, 25, "tuzla"),
    ("Q-58", "calm", "Power bank var mı, telefonum ölmek üzere, Bağcılar", P3, None, "bagcilar"),
    ("Q-59", "calm", "Just checking in from Arnavutkoy, no damage here", P3, None, "arnavutkoy"),
    ("Q-60", "calm", "Tahliye bitti, bina boş, 12 kişi dışarıda, Ümraniye", P3, 12, "umraniye"),
]

SETS = {"seen": _OPEN + _HELD_OUT + _ROUND_1 + _ROUND_2, "fresh": _FRESH}
# Life threats caught on the first run of each earlier round.
EARLIER_FIRST_RUNS = [{"total": 70, "p1_recall": 0.25}, {"total": 30, "p1_recall": 0.4}, {"total": 60, "p1_recall": 0.3438}]
FIRST_RUN: dict[str, dict[str, float]] = {
    "fresh": {
        "priority_accuracy": 0.5167, "p1_recall": 0.4062, "p1_caught_or_asked": 1.0, "false_p1_rate": 0.1786,
        "asked_without_danger": 0.7143, "people_accuracy": 1.0, "location_accuracy": 1.0,
    },
}


def _ratio(rows: list[dict[str, Any]], key: str) -> float:
    checked = [row[key] for row in rows if row[key] is not None]
    return round(sum(checked) / len(checked), 4) if checked else 0.0


def score_set(rows: list[tuple[str, str, str, str, int | None, str]]) -> dict[str, Any]:
    """Score triage alone: priority, number of people, and place (or asking when there is none)."""
    results: list[dict[str, Any]] = []
    for row_id, kind, text, priority, people, district in rows:
        got = triage_emergency_report(text)
        got_district = got["district"] if got["location_recognized"] else ""
        results.append(
            {
                "id": row_id,
                "kind": kind,
                "text": text,
                "expected_priority": priority,
                "got_priority": got["priority"],
                "priority_ok": got["priority"] == priority,
                "people_ok": None if people is None else got["people_count"] == people,
                "location_ok": got_district == district,
                "asks_first": got["confirm_no_danger"],
            }
        )
    p1_rows = [r for r in results if r["expected_priority"] == P1]
    others = [r for r in results if r["expected_priority"] != P1]
    return {
        "total": len(results),
        "priority_accuracy": _ratio(results, "priority_ok"),
        "p1_recall": _ratio(p1_rows, "priority_ok"),
        "people_accuracy": _ratio(results, "people_ok"),
        "location_accuracy": _ratio(results, "location_ok"),
        # Caught, or held until a person has asked about danger
        "p1_caught_or_asked": round(sum(r["priority_ok"] or r["asks_first"] for r in p1_rows) / max(1, len(p1_rows)), 4),
        "false_p1_rate": round(sum(r["got_priority"] == P1 for r in others) / max(1, len(others)), 4),
        "asked_without_danger": round(sum(r["asks_first"] for r in others) / max(1, len(others)), 4),
        "missed_life_threats": [r["id"] for r in p1_rows if not r["priority_ok"]],
        "results": results,
    }


def run_hard_benchmark() -> dict[str, Any]:
    return {name: {**score_set(rows), "first_run": FIRST_RUN.get(name)} for name, rows in SETS.items()}


def main() -> None:
    for name, report in run_hard_benchmark().items():
        print(name, {key: value for key, value in report.items() if key != "results"})
        for row in report["results"]:
            if not (row["priority_ok"] and row["people_ok"] is not False and row["location_ok"]):
                print(" ", row["id"], row["got_priority"], "| people", row["people_ok"], "| place", row["location_ok"], "|", row["text"])


if __name__ == "__main__":
    main()
