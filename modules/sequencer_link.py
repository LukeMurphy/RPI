"""
Tiny localhost UDP channel so a player process can call back to sequencer.v2.py.

The sequencer binds a socket on a free port and passes that port to each player
it launches via `-sequencerPort`. The player fires short text messages at it
(e.g. "key:2"); the sequencer decides what to do with them.

UDP is fire-and-forget: if the sequencer isn't there, the player carries on.
"""

import socket

from modules.configuration import pieceLogger

SEQUENCER_HOST = "127.0.0.1"


def open_listener(timeout=1.0):
    """Sequencer side: bind to a free localhost port. Returns (socket, port)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((SEQUENCER_HOST, 0))
    sock.settimeout(timeout)
    return sock, sock.getsockname()[1]


def receive(sock):
    """Sequencer side: wait up to the socket timeout for one message. Returns str or None."""
    try:
        data, _ = sock.recvfrom(1024)
        return data.decode("utf-8", errors="ignore").strip()
    except socket.timeout:
        return None


def notify_sequencer(config, message):
    """Player side: send a message to the sequencer that launched this player, if any."""
    port = getattr(config, "sequencerPort", None)
    if not port:
        return False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.sendto(message.encode("utf-8"), (SEQUENCER_HOST, int(port)))
        return True
    except Exception as e:
        pieceLogger(f" >> could not reach sequencer on port {port}: {e}", 1)
        return False
