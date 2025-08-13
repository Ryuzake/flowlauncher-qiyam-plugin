import sys
import json
import urllib.request, urllib.parse
from datetime import datetime, timedelta


def get_json(url):
    """Fetch JSON from URL without requests module."""
    with urllib.request.urlopen(url) as response:
        return json.loads(response.read().decode())


def get_location():
    """Get location based on IP."""
    data = get_json("https://ipapi.co/json/")
    return data["latitude"], data["longitude"], data.get("city", "Unknown")


def get_prayer_times(city):
    """Fetch Maghrib & Fajr times for given city."""
    api_url = f"https://api.aladhan.com/v1/timingsByAddress?address={urllib.parse.quote(city)}&method=2"
    data = get_json(api_url)
    timings = data["data"]["timings"]
    return timings["Maghrib"], timings["Fajr"]


def calculate_thirds(maghrib_str, fajr_str):
    """Calculate start time for each third of the night."""
    today = datetime.now().date()
    maghrib = datetime.strptime(maghrib_str, "%H:%M").replace(
        year=today.year, month=today.month, day=today.day
    )
    fajr = datetime.strptime(fajr_str, "%H:%M").replace(
        year=today.year, month=today.month, day=today.day
    )

    if fajr <= maghrib:
        fajr += timedelta(days=1)

    night_minutes = (fajr - maghrib).total_seconds() / 60
    third_minutes = night_minutes / 3

    first_start = maghrib
    second_start = maghrib + timedelta(minutes=third_minutes)
    third_start = maghrib + timedelta(minutes=2 * third_minutes)

    return (first_start, second_start, third_start, fajr)


def get_current_third(first, second, third, fajr):
    """Return which third we are in now."""
    now = datetime.now()
    if first <= now < second:
        return 1
    elif second <= now < third:
        return 2
    elif third <= now < fajr:
        return 3
    else:
        return 0  # before maghrib or after fajr


def flow_output(results):
    """Output in Flow Launcher JSON-RPC format."""
    print(json.dumps({"result": results}))


def main():
    try:
        _, _, city = get_location()
        maghrib, fajr = get_prayer_times(city)
        first, second, third, fajr_time = calculate_thirds(maghrib, fajr)

        current = get_current_third(first, second, third, fajr_time)

        results = [
            {
                "Title": f"Location: {city}",
                "SubTitle": "Based on your current IP location",
                "IcoPath": "icons/location.png",
            },
            {
                "Title": f"{'⭐ ' if current == 1 else ''}First third starts: {first.strftime('%I:%M %p')}",
                "SubTitle": "From Maghrib to second third",
                "IcoPath": "icons/first_third.png",
            },
            {
                "Title": f"{'⭐ ' if current == 2 else ''}Second third starts: {second.strftime('%I:%M %p')}",
                "SubTitle": "From here until last third",
                "IcoPath": "icons/second_third.png",
            },
            {
                "Title": f"{'⭐ ' if current == 3 else ''}Third third starts (Qiyam): {third.strftime('%I:%M %p')}",
                "SubTitle": "Best time for Qiyam al-Layl",
                "IcoPath": "icons/qiyam.png",
            },
            {
                "Title": f"Fajr: {fajr_time.strftime('%I:%M %p')}",
                "SubTitle": "End of the night",
                "IcoPath": "icons/fajr.png",
            },
        ]
        flow_output(results)

    except Exception as e:
        flow_output(
            [{"Title": "Error", "SubTitle": str(e), "IcoPath": "icons/error.png"}]
        )


if __name__ == "__main__":
    main()
