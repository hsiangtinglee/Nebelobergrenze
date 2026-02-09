from datetime import datetime
import requests

def fetch_point(lat, lon, start, end, model="meteoswiss_icon_ch2"):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "Europe/Zurich",
        "start_date": start,
        "end_date": end,

        # 指定 MeteoSwiss 模型（瑞士霧海情境較適合）
        "models": model,

        # 用直射日照來判斷「是不是在霧上」
        "hourly": "direct_radiation,sunshine_duration,cloud_cover_low,cloud_base",
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def best_sun_hour(data):
    elev = data.get("elevation")
    hourly = data.get("hourly", {})

    times = hourly.get("time", [])
    dr    = hourly.get("direct_radiation", [])
    sd = hourly.get("sunshine_duration", []) 
    low   = hourly.get("cloud_cover_low", [])
    base  = hourly.get("cloud_base", [])

    best = None
    for t, d, l, b in zip(times, dr, low, base):
        if d is None:
            continue
        if (best is None) or (d > best["direct_radiation"]):
            # 🌥️ 判斷是否「無低雲」
            if l == 0:
                cloud_base_display = "無低雲"
                cloud_base_asl_display = "無低雲"
            else:
                cloud_base_display = b
                cloud_base_asl_display = (
                    elev + b if (elev is not None and b is not None) else None
                )

            best = {
                "time": t,
                "direct_radiation": d,
                "cloud_cover_low": l,
                "cloud_base": cloud_base_display,
                "cloud_base_asl": cloud_base_asl_display,
                "elevation": elev,
            }

    return best

locations = {
    "Bern": (46.9480, 7.4474),
    "Gurten": (46.9169, 7.4447),
    "Bantiger": (46.9756, 7.5292),
    "Beatenberg": (46.6980, 7.7940),
    "Harder Kulm": (46.6982, 7.8549),
    "Niederhorn": (46.7108, 7.7733),
}

start = "2026-02-09"
end   = "2026-02-09"

SUN_THRESHOLD = 100
model = "meteoswiss_icon_ch2"

results = []

for name, (lat, lon) in locations.items():
    data = fetch_point(lat, lon, start, end, model=model)
    best = best_sun_hour(data)
    if best is not None:
        best["place"] = name
    print(f"\n== {name} ==")
    print("elevation (m):", best["elevation"])
    print("best time 直射日照最大的那一個小時:", best["time"])
    print("max direct_radiation 最強直射日照數值 (W/m²):", best["direct_radiation"])
    print("cloud_cover_low 低雲覆蓋(%):", best["cloud_cover_low"])
    print("cloud_base (m AGL) 雲底距離地面的高度（公尺）:", best["cloud_base"])
    print("cloud_base_asl (m ASL) 雲底海拔高度(公尺）:", best["cloud_base_asl"])

    results.append((name, best))

from datetime import datetime

weekday_map = {
    "Monday": "星期一",
    "Tuesday": "星期二",
    "Wednesday": "星期三",
    "Thursday": "星期四",
    "Friday": "星期五",
    "Saturday": "星期六",
    "Sunday": "星期日",
}

if results:
    sample_time = results[0][1]["time"]
    dt = datetime.fromisoformat(sample_time)
    date_str = dt.strftime("%Y-%m-%d")
    weekday_zh = weekday_map[dt.strftime("%A")]
else:
    date_str = "未知日期"
    weekday_zh = ""


# 用「哪個點達到直射日照門檻」推估霧上界高度（下限）
sunny = [
    (place_name, best_result)
    for place_name, best_result in results
    if best_result["direct_radiation"] is not None
       and best_result["direct_radiation"] >= SUN_THRESHOLD
]

print("\n==============================")
print(f"📅 {date_str}（{weekday_zh}）")
print("🌫️ / ☀️ 霧上海拔判斷（依地點）\n")

for place_name, best_result in results:
    dr = best_result["direct_radiation"]
    if dr is not None and dr >= SUN_THRESHOLD:
        status = "☀️ 有太陽（在霧上）"
    else:
        status = "🌫️ 霧中 / 無直射太陽"
    print(f"{place_name}: {status}")

print("\n------------------------------")

if not sunny:
    print("❌ 今天沒有任何地點達到直射日照門檻。")
    print("你可以把 SUN_THRESHOLD 調低（例如 50），或把日期區間拉長到包含更多白天。")
else:
    # 由低到高排序（用海拔）
    sunny_sorted = sorted(
        sunny,
        key=lambda x: (x[1]["elevation"] if x[1]["elevation"] is not None else 10**9)
    )
    lowest_name, lowest_best = sunny_sorted[0]

    print("☀️ 在霧上的地點（由低到高）：")
    for name, b in sunny_sorted:
        print(f"  ☀️ {name}（{b['elevation']} m）")

    print("\n📏 推估霧上界高度（下限）≈")
    print(f"👉 {lowest_best['elevation']} m（從 {lowest_name} 開始有太陽）")
