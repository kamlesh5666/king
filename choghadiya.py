"""ચોઘડિયા દર્શક (Choghadiya Viewer) - Gondal, Gujarat."""

import math
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import ttk

# Gondal, Gujarat (latitude, longitude, timezone offset from UTC in hours)
LATITUDE = 21.9612
LONGITUDE = 70.7939
TZ_OFFSET = 5.5  # IST

# Day choghadiya cycle order and their status
CYCLE = ["ઉદ્વેગ", "ચલ / ચર", "લાભ", "અમૃત", "કાળ", "શુભ", "રોગ"]
STATUS = {
    "અમૃત": "સૌથી ઉત્તમ",
    "શુભ": "શુભ (સારો સમય)",
    "લાભ": "શુભ (લાભદાયી)",
    "ચલ / ચર": "સામાન્ય / શુભ",
    "રોગ": "અશુભ",
    "ઉદ્વેગ": "અશુભ",
    "કાળ": "અશુભ",
}
# First day choghadiya for each weekday (Python: Monday=0 ... Sunday=6)
FIRST_OF_DAY = {
    0: "અમૃત",     # સોમવાર
    1: "રોગ",      # મંગળવાર
    2: "લાભ",      # બુધવાર
    3: "શુભ",      # ગુરુવાર
    4: "ચલ / ચર",  # શુક્રવાર
    5: "કાળ",      # શનિવાર
    6: "ઉદ્વેગ",    # રવિવાર
}


def sun_times(day, lat=LATITUDE, lon=LONGITUDE, tz=TZ_OFFSET):
    """Return (sunrise, sunset) as datetimes in local time (NOAA approximation)."""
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
    ha = math.degrees(math.acos(
        math.cos(math.radians(90.833)) / (math.cos(lat_r) * math.cos(decl))
        - math.tan(lat_r) * math.tan(decl)
    ))
    midnight = datetime(day.year, day.month, day.day)
    sunrise_min = 720 - 4 * (lon + ha) - eqtime + tz * 60
    sunset_min = 720 - 4 * (lon - ha) - eqtime + tz * 60
    return (midnight + timedelta(minutes=sunrise_min),
            midnight + timedelta(minutes=sunset_min))


def day_choghadiya(day):
    """Return list of (start, end, name) for the 8 day choghadiyas."""
    sunrise, sunset = sun_times(day)
    part = (sunset - sunrise) / 8
    idx = CYCLE.index(FIRST_OF_DAY[day.weekday()])
    result = []
    for i in range(8):
        start = sunrise + part * i
        result.append((start, start + part, CYCLE[(idx + i) % 7]))
    return result


class ChoghadiyaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ચોઘડિયા દર્શક (Choghadiya Viewer)")
        self.root.geometry("520x450")
        self.root.config(bg="#f4f6f9")

        # Title Label
        title_label = tk.Label(
            root,
            text="આજના દિવસના ચોઘડિયા",
            font=("Arial", 16, "bold"),
            bg="#f4f6f9",
            fg="#2c3e50",
        )
        title_label.pack(pady=10)

        # Date & Location info (text is set in load_choghadiya_data)
        self.info_label = tk.Label(
            root,
            font=("Arial", 11),
            bg="#f4f6f9",
            fg="#555555",
        )
        self.info_label.pack(pady=5)

        # Frame for Table
        frame = ttk.Frame(root)
        frame.pack(pady=10, fill=tk.BOTH, expand=True, padx=20)

        # Treeview (Table) setup
        columns = ("Time", "Choghadiya", "Status")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        self.tree.heading("Time", text="સમય")
        self.tree.heading("Choghadiya", text="ચોઘડિયા")
        self.tree.heading("Status", text="પ્રકાર / સ્થિતિ")

        self.tree.column("Time", width=150, anchor=tk.CENTER)
        self.tree.column("Choghadiya", width=120, anchor=tk.CENTER)
        self.tree.column("Status", width=150, anchor=tk.CENTER)

        # Highlight the currently running choghadiya
        self.tree.tag_configure("current", background="#d5f5e3")

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Scrollbar
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Refresh Button
        btn = tk.Button(
            root,
            text="માહિતી અપડેટ કરો",
            command=self.load_choghadiya_data,
            bg="#27ae60",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=5,
        )
        btn.pack(pady=10)

        # Load Data
        self.load_choghadiya_data()

    def load_choghadiya_data(self):
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        now = datetime.now()
        today = now.date()
        self.info_label.config(
            text=f"તારીખ: {today.strftime('%d-%m-%Y')} | સ્થળ: ગોંડલ, ગુજરાત"
        )

        for start, end, name in day_choghadiya(today):
            time_range = f"{start.strftime('%H:%M')} - {end.strftime('%H:%M')}"
            tags = ("current",) if start <= now < end else ()
            self.tree.insert("", tk.END, values=(time_range, name, STATUS[name]), tags=tags)


if __name__ == "__main__":
    root = tk.Tk()
    app = ChoghadiyaApp(root)
    root.mainloop()
