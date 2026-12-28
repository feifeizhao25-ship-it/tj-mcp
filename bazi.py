"""BaZi (Four Pillars) tools for the TianJi MCP server.

Engine: lunar-python — the same library family as the svc-bazi backend
(lunar-python) and the lunar-javascript vendored on the TianJi free chart
page. Year pillar by the exact Li Chun moment, month pillar by solar-term
moments, sect=2 (23:00-23:59 keeps the current day's day pillar).

Birth clock time is first corrected to true solar time by longitude
(ported from backends/svc-bazi/src/true_solar.py in tianji-railway,
railway-tj branch): correction = (longitude - 120) * 4 minutes. This is a
longitude correction only — it does NOT include the equation of time
(about +/-16 minutes), so it is not full astronomical true solar time.
"""

import json
from datetime import datetime, timedelta

from lunar_python import Solar

# True solar time: longitude correction only (see module docstring).
# Reference longitude for China Standard Time is 120 degrees east.
_REFERENCE_LONGITUDE = 120.0


def true_solar_correction_minutes(longitude):
    """Longitude correction in minutes: (longitude - 120) * 4.

    Returns 0.0 when longitude is None (no correction applied).
    """
    if longitude is None:
        return 0.0
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("longitude must be between -180 and 180 degrees")
    return (longitude - _REFERENCE_LONGITUDE) * 4.0


def apply_true_solar_time(clock_time, longitude=None):
    """Apply the longitude correction to a clock time.

    Returns (corrected_time, correction_minutes).
    """
    minutes = true_solar_correction_minutes(longitude)
    return clock_time + timedelta(minutes=minutes), minutes


_BAZI_WUXING = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土", "己": "土",
    "庚": "金", "辛": "金", "壬": "水", "癸": "水", "子": "水", "丑": "土",
    "寅": "木", "卯": "木", "辰": "土", "巳": "火", "午": "火", "未": "土",
    "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# Common birth-city longitudes (degrees east). Pass longitude directly for
# a city that is not listed here; longitude wins when both are given.
BAZI_CITY_LONGITUDE = {
    "北京": 116.40, "上海": 121.47, "广州": 113.27, "深圳": 114.06,
    "成都": 104.07, "重庆": 106.55, "武汉": 114.30, "西安": 108.94,
    "南京": 118.80, "杭州": 120.21, "天津": 117.20, "苏州": 120.62,
    "哈尔滨": 126.53, "沈阳": 123.43, "乌鲁木齐": 87.62, "拉萨": 91.13,
    "昆明": 102.71, "台北": 121.56, "香港": 114.17,
}


def _wuxing_counts(pillars):
    counts = {"木": 0, "火": 0, "土": 0, "金": 0, "水": 0}
    for pillar in pillars.values():
        for ch in pillar:
            counts[_BAZI_WUXING[ch]] += 1
    return counts


def register_bazi_tools(mcp):
    @mcp.tool
    def compute_bazi_chart(
        year: int,
        month: int,
        day: int,
        hour: int = 12,
        minute: int = 0,
        longitude: float | None = None,
        city: str | None = None,
        gender: str | None = None,
    ) -> str:
        """Compute a BaZi (Four Pillars) chart from birth date and time.

        Uses lunar-python (same engine family as the svc-bazi backend and the
        lunar-javascript on the TianJi free chart page): year pillar by the
        exact Li Chun moment, month pillar by solar-term moments, sect=2
        (23:00-23:59 keeps the current day's day pillar). The birth clock
        time is first corrected to true solar time by longitude:
        (longitude - 120) x 4 minutes; the equation of time (about +/-16
        minutes) is NOT included. Pass longitude directly, or a city name
        in Chinese (e.g. 北京 116.40, 上海 121.47, 成都 104.07); longitude
        wins when both are given. If neither is given the clock time is
        used as-is. gender ("male"/"female") is optional and does not
        change the four pillars.
        """
        if gender is not None and gender not in ("male", "female"):
            raise ValueError("gender must be 'male' or 'female' if given")
        if longitude is None and city is not None:
            key = city.strip()
            if key not in BAZI_CITY_LONGITUDE:
                raise ValueError(
                    "unknown city '%s'; pass longitude directly" % city
                )
            longitude = BAZI_CITY_LONGITUDE[key]
        if longitude is not None:
            longitude = float(longitude)
        clock_time = datetime(year, month, day, hour, minute)
        corrected, correction = apply_true_solar_time(clock_time, longitude)
        lunar = Solar.fromYmdHms(
            corrected.year, corrected.month, corrected.day,
            corrected.hour, corrected.minute, corrected.second,
        ).getLunar()
        eight = lunar.getEightChar()
        pillars = {
            "year": eight.getYear(),
            "month": eight.getMonth(),
            "day": eight.getDay(),
            "time": eight.getTime(),
        }
        day_master = pillars["day"][0]
        return json.dumps({
            "tool": "compute_bazi_chart",
            "engine": "lunar-python",
            "sect": 2,
            "method": (
                "Year pillar by the exact Li Chun moment; month pillar by "
                "solar-term moments; sect=2 (23:00-23:59 keeps the current "
                "day's day pillar)."
            ),
            "birth": {
                "date": "%04d-%02d-%02d" % (year, month, day),
                "time": "%02d:%02d" % (hour, minute),
                "clock_time": clock_time.strftime("%Y-%m-%d %H:%M:%S"),
                "city": city,
                "gender": gender,
            },
            "longitude": longitude,
            "true_solar_correction_minutes": correction,
            "true_solar_time": corrected.strftime("%Y-%m-%d %H:%M:%S"),
            "true_solar_note": (
                "Longitude correction only: (longitude - 120) x 4 minutes. "
                "Equation of time (about +/-16 minutes) is NOT included."
            ),
            "pillars": pillars,
            "four_pillars": "%s %s %s %s" % (
                pillars["year"], pillars["month"],
                pillars["day"], pillars["time"],
            ),
            "day_master": day_master,
            "day_master_wuxing": _BAZI_WUXING[day_master],
            "wuxing_counts": _wuxing_counts(pillars),
        }, ensure_ascii=False)

    return compute_bazi_chart
