"""ચોઘડિયા દર્શક (Choghadiya Viewer) with Rahu Kaal and user-added cities."""

import json
import math
import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import messagebox, ttk

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
CITIES_FILE = Path(__file__).with_name("cities.json")

SAFFRON = "#FF9933"   # auspicious (શુભ)
RED = "#D32F2F"       # inauspicious (અશુભ)

# name: (latitude, longitude, timezone offset from UTC in hours)
DEFAULT_CITIES = {
    "ગોંડલ": (21.9612, 70.7939, 5.5),
    "રાજકોટ": (22.3039, 70.8022, 5.5),
    "અમદાવાદ": (23.0225, 72.5714, 5.5),
    "ગાંધીનગર": (23.2156, 72.6369, 5.5),
    "સુરત": (21.1702, 72.8311, 5.5),
    "વડોદરા": (22.3072, 73.1812, 5.5),
    "જામનગર": (22.4707, 70.0577, 5.5),
    "ભાવનગર": (21.7645, 72.1519, 5.5),
    "જૂનાગઢ": (21.5222, 70.4579, 5.5),
    "મુંબઈ": (19.0760, 72.8777, 5.5),
    "દિલ્હી": (28.6139, 77.2090, 5.5),
}
DEFAULT_CITY = "ગોંડલ"

# ---------------------------------------------------------------------------
# Choghadiya / Rahu Kaal rules
# ---------------------------------------------------------------------------
# Day choghadiya cycle order
CYCLE = ["ઉદ્વેગ", "ચલ / ચર", "લાભ", "અમૃત", "કાળ", "શુભ", "રોગ"]

# name: (description, is_auspicious)
CHOGHADIYA_INFO = {
    "અમૃત": ("સૌથી ઉત્તમ", True),
    "શુભ": ("શુભ (સારો સમય)", True),
    "લાભ": ("શુભ (લાભદાયી)", True),
    "ચલ / ચર": ("સામાન્ય / શુભ", True),
    "રોગ": ("અશુભ", False),
    "ઉદ્વેગ": ("અશુભ", False),
    "કાળ": ("અશુભ", False),
}

# Python weekday(): Monday=0 ... Sunday=6
WEEKDAY_NAMES = ["સોમવાર", "મંગળવાર", "બુધવાર", "ગુરુવાર", "શુક્રવાર", "શનિવાર", "રવિવાર"]
FIRST_OF_DAY = ["અમૃત", "રોગ", "લાભ", "શુભ", "ચલ / ચર", "કાળ", "ઉદ્વેગ"]
# Which 1/8th part of the day (1-based) is Rahu Kaal
RAHU_KAAL_PART = [2, 7, 5, 6, 4, 3, 8]


def sun_times(day, lat, lon, tz):
    """Return (sunrise, sunset) as local datetimes (NOAA approximation, ~1-2 min)."""
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1)
    eqtime = 229.18 * (
        0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
        - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g)
    )
    decl = (
        0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
        - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
        - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    )
    lat_r = math.radians(lat)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(lat_r) * math.cos(decl))
              - math.tan(lat_r) * math.tan(decl))
    ha = math.degrees(math.acos(max(-1.0, min(1.0, cos_ha))))
    midnight = datetime(day.year, day.month, day.day)
    sunrise = midnight + timedelta(minutes=720 - 4 * (lon + ha) - eqtime + tz * 60)
    sunset = midnight + timedelta(minutes=720 - 4 * (lon - ha) - eqtime + tz * 60)
    return sunrise, sunset


def day_choghadiya(day, sunrise, sunset):
    """Return list of (start, end, name) for the 8 day choghadiyas."""
    part = (sunset - sunrise) / 8
    idx = CYCLE.index(FIRST_OF_DAY[day.weekday()])
    return [
        (sunrise + part * i, sunrise + part * (i + 1), CYCLE[(idx + i) % 7])
        for i in range(8)
    ]


def rahu_kaal(day, sunrise, sunset):
    """Return (start, end) of Rahu Kaal for the day."""
    part = (sunset - sunrise) / 8
    n = RAHU_KAAL_PART[day.weekday()] - 1
    return sunrise + part * n, sunrise + part * (n + 1)


# ---------------------------------------------------------------------------
# City storage
# ---------------------------------------------------------------------------
def load_cities():
    """Load cities from cities.json, falling back to defaults."""
    cities = dict(DEFAULT_CITIES)
    selected = DEFAULT_CITY
    if CITIES_FILE.exists():
        try:
            data = json.loads(CITIES_FILE.read_text(encoding="utf-8"))
            for name, vals in data.get("cities", {}).items():
                cities[name] = tuple(float(v) for v in vals)
            selected = data.get("selected", selected)
        except (ValueError, OSError, TypeError):
            pass  # corrupt file -> use defaults
    if selected not in cities:
        selected = DEFAULT_CITY
    return cities, selected


def save_cities(cities, selected):
    data = {"selected": selected, "cities": {k: list(v) for k, v in cities.items()}}
    try:
        CITIES_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                               encoding="utf-8")
    except OSError as exc:
        messagebox.showwarning("સાચવવામાં ભૂલ", f"શહેરો સાચવી શકાયા નહીં:\n{exc}")


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
class AddCityDialog(tk.Toplevel):
    """Small dialog to add a new city with its coordinates."""

    def __init__(self, parent, on_save):
        super().__init__(parent)
        self.title("નવું શહેર ઉમેરો")
        self.resizable(False, False)
        self.config(bg="#f4f6f9", padx=15, pady=15)
        self.on_save = on_save
        self.transient(parent)
        self.grab_set()

        fields = [
            ("શહેરનું નામ:", ""),
            ("અક્ષાંશ (Latitude):", ""),
            ("રેખાંશ (Longitude):", ""),
            ("ટાઇમઝોન (UTC +):", "5.5"),
        ]
        self.entries = []
        for row, (label, default) in enumerate(fields):
            tk.Label(self, text=label, bg="#f4f6f9", font=("Arial", 10)).grid(
                row=row, column=0, sticky="w", pady=4)
            entry = ttk.Entry(self, width=22)
            entry.insert(0, default)
            entry.grid(row=row, column=1, pady=4, padx=(8, 0))
            self.entries.append(entry)

        tk.Label(self, text="ઉદા.: ગોંડલ → 21.9612, 70.7939 (Google Maps માંથી મેળવો)",
                 bg="#f4f6f9", fg="#777777", font=("Arial", 9)).grid(
            row=4, column=0, columnspan=2, pady=(6, 10))

        btns = tk.Frame(self, bg="#f4f6f9")
        btns.grid(row=5, column=0, columnspan=2)
        tk.Button(btns, text="સાચવો", command=self.save, bg="#27ae60", fg="white",
                  font=("Arial", 10, "bold"), padx=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="રદ કરો", command=self.destroy,
                  font=("Arial", 10), padx=12).pack(side=tk.LEFT, padx=5)

        self.entries[0].focus_set()
        self.bind("<Return>", lambda _e: self.save())
        self.bind("<Escape>", lambda _e: self.destroy())

    def save(self):
        name = self.entries[0].get().strip()
        try:
            lat = float(self.entries[1].get())
            lon = float(self.entries[2].get())
            tz = float(self.entries[3].get())
        except ValueError:
            messagebox.showerror("ભૂલ", "અક્ષાંશ, રેખાંશ અને ટાઇમઝોન સંખ્યામાં લખો.", parent=self)
            return
        if not name:
            messagebox.showerror("ભૂલ", "શહેરનું નામ લખો.", parent=self)
            return
        if not (-66 <= lat <= 66 and -180 <= lon <= 180 and -12 <= tz <= 14):
            messagebox.showerror(
                "ભૂલ", "અક્ષાંશ -66 થી 66, રેખાંશ -180 થી 180 અને ટાઇમઝોન -12 થી 14 વચ્ચે હોવો જોઈએ.",
                parent=self)
            return
        self.on_save(name, (lat, lon, tz))
        self.destroy()


class ChoghadiyaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ચોઘડિયા દર્શક (Choghadiya Viewer)")
        self.root.geometry("600x580")
        self.root.minsize(560, 540)
        self.root.config(bg="#f4f6f9")

        self.cities, selected = load_cities()

        # 'clam' theme so row colours also show on Windows/macOS
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=30, font=("Arial", 11))
        style.configure("Treeview.Heading", font=("Arial", 11, "bold"))

        # Title Label
        tk.Label(root, text="આજના દિવસના ચોઘડિયા", font=("Arial", 16, "bold"),
                 bg="#f4f6f9", fg="#2c3e50").pack(pady=(10, 5))

        # City selector row
        city_row = tk.Frame(root, bg="#f4f6f9")
        city_row.pack(pady=5)
        tk.Label(city_row, text="શહેર:", font=("Arial", 11, "bold"),
                 bg="#f4f6f9").pack(side=tk.LEFT)
        self.city_var = tk.StringVar(value=selected)
        self.city_box = ttk.Combobox(city_row, textvariable=self.city_var,
                                     state="readonly", width=18, font=("Arial", 11))
        self.city_box.pack(side=tk.LEFT, padx=6)
        self.city_box.bind("<<ComboboxSelected>>", self.on_city_change)
        tk.Button(city_row, text="+ શહેર ઉમેરો", command=self.open_add_city,
                  bg="#2980b9", fg="white", font=("Arial", 10, "bold"),
                  padx=8).pack(side=tk.LEFT, padx=4)
        tk.Button(city_row, text="− કાઢો", command=self.remove_city,
                  bg="#7f8c8d", fg="white", font=("Arial", 10, "bold"),
                  padx=8).pack(side=tk.LEFT, padx=4)
        self.refresh_city_list()

        # Date / weekday / sunrise info
        self.info_label = tk.Label(root, font=("Arial", 11), bg="#f4f6f9", fg="#555555")
        self.info_label.pack(pady=5)

        # Frame for Table
        frame = ttk.Frame(root)
        frame.pack(pady=5, fill=tk.BOTH, expand=True, padx=20)

        columns = ("Time", "Choghadiya", "Status")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        self.tree.heading("Time", text="સમય")
        self.tree.heading("Choghadiya", text="ચોઘડિયા")
        self.tree.heading("Status", text="પ્રકાર / સ્થિતિ")
        self.tree.column("Time", width=170, anchor=tk.CENTER)
        self.tree.column("Choghadiya", width=130, anchor=tk.CENTER)
        self.tree.column("Status", width=170, anchor=tk.CENTER)

        # Row colours: saffron = auspicious, red = inauspicious
        self.tree.tag_configure("good", background=SAFFRON, foreground="#3e2000")
        self.tree.tag_configure("bad", background=RED, foreground="white")
        self.tree.tag_configure("current", font=("Arial", 11, "bold"))

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Rahu Kaal banner
        self.rahu_label = tk.Label(root, font=("Arial", 13, "bold"), bg=RED,
                                   fg="white", padx=12, pady=6)
        self.rahu_label.pack(pady=(10, 4), padx=20, fill=tk.X)

        # Legend
        legend = tk.Frame(root, bg="#f4f6f9")
        legend.pack(pady=2)
        tk.Label(legend, text="  શુભ  ", bg=SAFFRON, fg="#3e2000",
                 font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        tk.Label(legend, text="  અશુભ  ", bg=RED, fg="white",
                 font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        tk.Label(legend, text="▶ = હાલનું ચોઘડિયું", bg="#f4f6f9", fg="#555555",
                 font=("Arial", 10)).pack(side=tk.LEFT, padx=5)

        # Refresh Button
        tk.Button(root, text="માહિતી અપડેટ કરો", command=self.load_choghadiya_data,
                  bg="#27ae60", fg="white", font=("Arial", 10, "bold"),
                  padx=10, pady=5).pack(pady=10)

        self.load_choghadiya_data()

    # ----- city handling -------------------------------------------------
    def refresh_city_list(self):
        self.city_box["values"] = list(self.cities.keys())

    def on_city_change(self, _event=None):
        save_cities(self.cities, self.city_var.get())
        self.load_choghadiya_data()

    def open_add_city(self):
        AddCityDialog(self.root, self.add_city)

    def add_city(self, name, values):
        if name in self.cities and not messagebox.askyesno(
                "શહેર પહેલેથી છે", f"'{name}' પહેલેથી છે. બદલવું છે?"):
            return
        self.cities[name] = values
        self.refresh_city_list()
        self.city_var.set(name)
        self.on_city_change()

    def remove_city(self):
        name = self.city_var.get()
        if len(self.cities) <= 1:
            messagebox.showinfo("માહિતી", "ઓછામાં ઓછું એક શહેર રાખવું જરૂરી છે.")
            return
        if not messagebox.askyesno("ખાતરી કરો", f"'{name}' યાદીમાંથી કાઢવું છે?"):
            return
        del self.cities[name]
        self.refresh_city_list()
        self.city_var.set(next(iter(self.cities)))
        self.on_city_change()

    # ----- data ----------------------------------------------------------
    def load_choghadiya_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        city = self.city_var.get()
        lat, lon, tz = self.cities[city]
        now = datetime.now()
        today = now.date()
        sunrise, sunset = sun_times(today, lat, lon, tz)

        self.info_label.config(
            text=(f"તારીખ: {today.strftime('%d-%m-%Y')} ({WEEKDAY_NAMES[today.weekday()]})"
                  f" | સ્થળ: {city}\n"
                  f"સૂર્યોદય: {sunrise.strftime('%H:%M')} | સૂર્યાસ્ત: {sunset.strftime('%H:%M')}")
        )

        for start, end, name in day_choghadiya(today, sunrise, sunset):
            status, good = CHOGHADIYA_INFO[name]
            time_range = f"{start.strftime('%H:%M')} - {end.strftime('%H:%M')}"
            tags = ["good" if good else "bad"]
            if start <= now < end:
                time_range = "▶ " + time_range
                tags.append("current")
            self.tree.insert("", tk.END, values=(time_range, name, status), tags=tags)

        r_start, r_end = rahu_kaal(today, sunrise, sunset)
        running = "  (હાલ ચાલુ છે)" if r_start <= now < r_end else ""
        self.rahu_label.config(
            text=f"⚠ રાહુ કાળ: {r_start.strftime('%H:%M')} - {r_end.strftime('%H:%M')}{running}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = ChoghadiyaApp(root)
    root.mainloop()
