"""Constants for Denon Remote."""

DOMAIN = "denon_remote"
DEFAULT_PORT = 23
DEFAULT_WAIT = 0.5
CONNECT_TIMEOUT = 3

CHANNELS = ["FL", "FR", "C", "SW", "SL", "SR"]

# Surround modes offered in the dropdown (Denon MS command values).
# Which of these your model supports is unverified.
SURROUND_MODES = [
    "STEREO",
    "DIRECT",
    "PURE DIRECT",
    "DOLBY DIGITAL",
    "DTS SURROUND",
    "MCH STEREO",
]

SERVICE_COMMAND = "command"
SERVICE_SET_CHANNEL_LEVEL = "set_channel_level"
SERVICE_SET_BALANCE = "set_balance"
