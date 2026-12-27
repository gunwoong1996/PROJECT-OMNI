"""Korean calendar seasons and lightweight Seoul weather (no credentials)."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from urllib.parse import urlencode
from urllib.request import urlopen
import json
from .core import KST

CITY = "서울"
# Fixed public city reference, never device location or IP geolocation.
URL = "https://api.open-meteo.com/v1/forecast?" + urlencode({
    "latitude": 37.5665, "longitude": 126.9780,
    "current": "temperature_2m,weather_code",
    "timezone": "Asia/Seoul", "temperature_unit": "celsius",
})
REFRESH_SECONDS = 15 * 60
RETRY_SECONDS = 5 * 60

def season(month):
    if month in (3, 4, 5): return "봄"
    if month in (6, 7, 8): return "여름"
    if month in (9, 10, 11): return "가을"
    if month in (12, 1, 2): return "겨울"
    raise ValueError("invalid month")

def description(code):
    if code == 0: return "맑음"
    if code in (1, 2): return "구름 조금"
    if code == 3: return "흐림"
    if code in (45, 48): return "안개"
    if code in (51, 53, 55, 56, 57): return "이슬비"
    if code in (61, 63, 65, 66, 67, 80, 81, 82): return "비"
    if code in (71, 73, 75, 77, 85, 86): return "눈"
    if code in (95, 96, 99): return "뇌우"
    return "날씨 정보 없음"

@dataclass(frozen=True)
class Weather:
    temperature: float
    code: int
    observed: datetime

    def fresh(self, now):
        age = now - self.observed
        return -timedelta(minutes=15) <= age <= timedelta(minutes=90)

    def label(self):
        return f"{CITY} {self.temperature:.1f}°C · {description(self.code)} · {self.observed:%H:%M} 기준"

def fetch():
    with urlopen(URL, timeout=8) as response:
        data = json.loads(response.read(65536))
    current = data["current"]
    temp = float(current["temperature_2m"])
    if not isfinite(temp) or not -70 <= temp <= 70:
        raise ValueError("invalid temperature")
    stamp = datetime.fromisoformat(current["time"])
    stamp = stamp.replace(tzinfo=KST) if stamp.tzinfo is None else stamp.astimezone(KST)
    return Weather(temp, int(current["weather_code"]), stamp)
