"""VSX-527 key families and local display names."""

from .receiver import INPUTS, SOURCES

# The VSX-527 ControlApp uses mode groups. These are momentary keys.
MODES = {
    "Auto / Direct": "0005SR",
    "Standard / ALC": "0010SR",
    "Advanced Surround": "0100SR",
}
CURSOR = {
    "up": "CUP", "down": "CDN", "left": "CLE", "right": "CRI",
    "enter": "CEN", "back": "CRT", "menu": "HM",
}
AVR_KEYS = {
    "status": "STS", "audio": "ATA", "channel": "CLC",
}
NETWORK = {
    "play": "10NW", "pause": "11NW", "stop": "20NW",
    "previous": "12NW", "next": "13NW", "rewind": "14NW", "forward": "15NW",
    "display": "18NW", "repeat": "34NW", "shuffle": "35NW",
    "up": "26NW", "down": "27NW", "right": "28NW", "left": "29NW",
    "enter": "30NW", "back": "31NW", "menu": "36NW",
    "program": "32NW", "clear": "33NW", "edit": "37NW", "class": "38NW",
    **{str(i): f"{i:02}NW" for i in range(10)},
}
USB = {
    "play": "00IP", "pause": "01IP", "stop": "02IP",
    "previous": "03IP", "next": "04IP", "rewind": "05IP", "forward": "06IP",
    "repeat": "07IP", "shuffle": "08IP", "display": "09IP",
    "control": "10IP", "up": "13IP", "down": "14IP", "right": "15IP",
    "left": "16IP", "enter": "17IP", "back": "18IP", "menu": "19IP",
    "ipod_direct": "20IP",
}
ADAPTER = {
    "play": "10BT", "pause": "11BT", "stop": "12BT",
    "previous": "13BT", "next": "14BT", "rewind": "15BT", "forward": "16BT",
    "repeat": "17BT", "shuffle": "18BT", "display": "19BT",
    "up": "21BT", "down": "22BT", "right": "23BT", "left": "24BT",
    "enter": "25BT", "back": "26BT", "menu": "27BT", "retriever": "28BT",
}
TUNER = {
    "fm": "00TN", "am": "01TN", "preset_next": "TPI", "preset_previous": "TPD",
    "tune_up": "TFI", "tune_down": "TFD", "mpx": "05TN", "display": "06TN",
    "search": "07TN", "edit": "02TN", "enter": "03TN", "back": "04TN",
    "direct_access": "TAC", **{str(i): f"{i}TP" for i in range(10)},
}


def keys_for(source):
    """Return a fresh allowlist for a physical input, independent of aliases."""
    keys = MODES | AVR_KEYS | CURSOR
    if source in ("NETRADIO", "MEDIA SERVER", "FAVORITES"):
        keys.update(NETWORK)
    elif source == "iPod/USB":
        keys.update(USB)
    elif source == "ADAPTER":
        keys.update(ADAPTER)
    elif source == "TUNER":
        keys.update(TUNER)
    return keys


def rename(aliases, source, value):
    """Reset blank names and keep legacy source identifiers unambiguous."""
    if source not in SOURCES:
        raise ValueError("Unknown input")
    label = value.strip() or source
    reserved = {name.casefold() for name in INPUTS.values() if name != source}
    reserved.update(name.casefold() for key, name in aliases.items() if key != source)
    if len(label) > 40 or not label.isprintable() or label.casefold() in reserved | {
        "unavailable", "unknown"
    }:
        raise ValueError("Invalid input name")
    updated = aliases.copy()
    if label == source:
        updated.pop(source, None)
    else:
        updated[source] = label
    return updated
