"""Shot list for the elevator film (single source of truth: scenes, captions, panel).
Plain Python, no Blender import, so ffmpeg/panel tools can use it too."""

FPS = 30
ACCENT_HEX = "#F2B705"   # safety yellow

# (seconds, short title, narration, key word)
SHOTS = [
    (2.0, "Halatlar kopuyor", "50 katlı binada asansör halatı koparsa ne olur?", "koparsa"),
    (2.5, "Cam kule", "Bu bina yaklaşık 175 metre yüksekliğinde.", "175"),
    (2.5, "Röntgen: kuyu", "İçinde, en tepede tek bir kabin asılı.", "kabin"),
    (2.5, "Kabin tavanı", "Onu yalnızca çelik halatlar tutuyor.", "halatlar"),
    (2.0, "Tek halat kopuyor", "Peki bir halat koparsa?", "koparsa"),
    (2.5, "Diğerleri tutuyor", "Neredeyse hiçbir şey olmaz.", "hiçbir"),
    (2.5, "Halatları say", "Çünkü asansörlerde genelde dört ila sekiz halat vardır.", "sekiz"),
    (2.5, "Tek halat yeter", "Her biri tek başına kabini taşıyabilir.", "tek"),
    (2.0, "Hepsi kopuyor", "Ama hepsi aynı anda koparsa?", "hepsi"),
    (2.5, "İçeriden düşüş", "Kabin serbest düşüşe geçer.", "serbest"),
    (2.5, "Hız artıyor", "Kimse durdurmasa, üç saniyede saatte yüz kilometreyi geçer.", "yüz"),
    (3.0, "Hız regülatörü", "Ama tepede sessiz bir bekçi var: hız regülatörü.", "regülatörü"),
    (2.0, "Ağırlıklar açılıyor", "Hız artınca ağırlıkları dışarı savrulur.", "savrulur"),
    (2.0, "Sarı halat kilitlenir", "Ve ince sarı halatı anında kilitler.", "kilitler"),
    (3.0, "Fren takozları", "Halat, kabinin altındaki fren takozlarını raylara sıkıştırır.", "fren"),
    (2.5, "Kayarak durur", "Kabin birkaç metre içinde kayarak durur.", "durur"),
    (2.5, "İçeride sessizlik", "Sen daha ne olduğunu anlamadan biter.", "biter"),
    (2.5, "Kuyunun dibi", "Peki frenler de çalışmazsa?", "frenler"),
    (2.5, "Tamponlar", "Dipteki tamponlar yalnızca yavaş çarpmalar içindir.", "yavaş"),
    (2.5, "Zıplamak işe yaramaz", "Son anda zıplamak da seni kurtarmaz.", "zıplamak"),
    (3.0, "En güvenli yer", "Bu yüzden asansörler binanın en güvenli yerlerindendir.", "güvenli"),
    (3.0, "1945", "Ama 1945'te bir asansör 75 kat boyunca düştü.", "75"),
    (2.5, "Halat ve hava", "Dipte biriken halat ve sıkışan hava onu yavaşlattı.", "hava"),
    (3.0, "Hayatta kaldı", "İçindeki kadın hayatta kaldı.", "hayatta"),
]


def frames(i):
    """Frame count of shot i (1-based)."""
    return round(SHOTS[i - 1][0] * FPS)
