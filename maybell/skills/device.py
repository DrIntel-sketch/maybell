"""
device.py - FEATURE 2: phone status and control.

    "what's my battery"     "turn on the flashlight"     "wifi status"

These use the Termux:API commands. Each prints JSON (or nothing), and we go
through termux.run_json / termux.run so failures are handled in ONE place.
Each skill must still handle "the command failed" - phones are unreliable.
"""
from __future__ import annotations

import re

from maybell import termux
from maybell.registry import skill

NO_API = "I couldn't reach the phone. Is the Termux API app installed?"


@skill(r"\bbattery\b")
def battery(match, ctx):
    data = termux.run_json(["termux-battery-status"])
    if data is None or "percentage" not in data:
        return NO_API
    percent = data["percentage"]
    status = str(data.get("status", "")).upper()
    if status == "CHARGING":
        return f"Your battery is at {percent} percent and charging."
    if status == "FULL":
        return "Your battery is full."
    return f"Your battery is at {percent} percent."


@skill(r"\b(?:flashlight|torch)\b")
def flashlight(match, ctx):
    state = re.search(r"\b(on|off)\b", match.string)
    if state is None:
        return "Say turn on the flashlight, or turn off the flashlight."
    result = termux.run(["termux-torch", state.group(1)])
    if not result.ok:
        return "I couldn't control the flashlight."
    return f"Flashlight {state.group(1)}."


def describe_signal(rssi: int) -> str:
    """Wi-Fi strength is measured in dBm: closer to 0 = stronger."""
    if rssi >= -55:
        return "excellent"
    if rssi >= -67:
        return "good"
    if rssi >= -80:
        return "fair"
    return "weak"


@skill(r"\bwi-?fi\b")
def wifi(match, ctx):
    data = termux.run_json(["termux-wifi-connectioninfo"])
    if data is None:
        return NO_API
    if data.get("supplicant_state") != "COMPLETED":     # Android's word for "connected"
        return "You are not connected to Wi-Fi."
    ssid = str(data.get("ssid", "")).strip('"')
    signal = describe_signal(int(data.get("rssi", -100)))
    if ssid in ("", "<unknown ssid>"):
        # Android hides the network name unless Termux:API has location permission.
        return f"You are connected to Wi-Fi with {signal} signal. Android is hiding the network name."
    return f"You are connected to {ssid} with {signal} signal."
