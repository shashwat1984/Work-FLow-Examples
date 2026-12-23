"""Read-only network diagnostics. In production these call your NMS and ticketing APIs."""


class NetworkTools:
    def __init__(self, data: dict) -> None:
        self._data = data
        self.actions = {
            "check_alarms": "Active alarms at a site. target = site ID",
            "check_power": "Power state of a site. target = site ID",
            "check_link": "State of a transmission link. target = link ID",
            "recent_changes": "Changes made in the last 24 hours. target = site or link ID",
        }

    def run(self, action: str, target: str) -> str:
        if action not in self.actions:
            return f"ERROR: unknown action {action}"
        found = self._data[action].get(target)
        return found if found else f"ERROR: nothing found for {target}"
