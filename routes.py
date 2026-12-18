"""Offline model of a reverse SSH tunnel supervisor. No network access."""
from dataclasses import dataclass
from enum import Enum


class Result(Enum):
    READY = "ready"
    UNREACHABLE = "unreachable"
    IDENTITY_ERROR = "identity error"
    FORWARD_FAILED = "forward failed"


@dataclass(frozen=True)
class Decision:
    action: str
    route: str = ""


def decide(active, tailscale, lan):
    """Call after a health check. READY includes a round trip through the tunnel."""
    paths = {"Tailscale": tailscale, "LAN": lan}
    if active and active not in paths:
        raise ValueError("unknown route")
    order = [active] if active else []
    order.extend(name for name in paths if name != active)
    for name in order:
        result = paths[name]
        if result is Result.READY:
            return Decision("keep" if active == name else "connect", name)
        if result is not Result.UNREACHABLE:
            return Decision("stop", name)
    return Decision("retry")


if __name__ == "__main__":
    ready, down = Result.READY, Result.UNREACHABLE
    active = ""
    for event, overlay, local in [
        ("Home", ready, ready),
        ("Overlay offline", down, ready),
        ("Overlay restored", ready, ready),
        ("Away from home", ready, down),
        ("No internet", down, down),
        ("Internet restored", ready, down),
        ("Identity mismatch", Result.IDENTITY_ERROR, ready),
    ]:
        decision = decide(active, overlay, local)
        print(f"{event:<20} {decision.action} {decision.route}".rstrip())
        if decision.action == "stop":
            break
        active = decision.route
