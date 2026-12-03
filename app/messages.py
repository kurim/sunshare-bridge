"""Status and error texts the bridge shows in the web UI.

The backend does not build sentences for the UI: it sends a `Msg` (a key plus parameters and a level),
and the React app translates it (`msg.<key>` in frontend/src/i18n/*.ts). The English text here is what
appears in logs and in API error texts (`curl`); tests/test_messages.py makes sure every key exists in
every language file with the same {placeholders}.
"""
from __future__ import annotations

from typing import Any

# level: "info" (neutral), "ok", "warn" (nothing wrong, but no action taken / simulated), "error"
LEVELS = ("info", "ok", "warn", "error")

EN: dict[str, str] = {
    # debug log (Debug page)
    "dbg.meter": "Meter sample: {w} W",
    "dbg.meter_missing": "No meter sample for {s} s – failsafe",
    "dbg.adopted": "Device output is {actual} W, not the {was} W set here – adopted",
    "dbg.config": "Settings changed: {what}",
    "dbg.pv_reserve_on": "Forecast {kwh} kWh < {limit} kWh – battery floor raised to {min} %",
    "dbg.pv_reserve_off": "Forecast reserve off – battery floor {min} %",
    # controller phase
    "phase.unknown": "SOC/PV unknown",
    "phase.schedule_off": "Schedule off – plain zero feed-in",
    "phase.night_min": "Night: SOC {soc} % ≤ {min} % – no output",
    "phase.night_out": "Night: output up to {w} W (SOC {soc} %)",
    "phase.day_recharge": "Day: SOC {soc} % ≤ {min} % – no output, PV recharges the battery",
    "phase.day_full": "Day: battery full ({soc} %) – PV pass-through, {trickle} W kept back for the battery",
    "phase.day_charging": "Day: battery charging (reserve {reserve} W, SOC {soc} %)",
    "phase.day_cover_load": "Day: covering grid load (charge reserve rests), PV surplus → battery (export guard {guard} W, SOC {soc} %)",
    # last controller action
    "act.params_updated": "Parameters updated",
    "act.enabled": "Enabled (previous output: {w} W)",
    "act.restored": "Output restored to {w} W",
    "act.restore_failed": "FAILED to restore the output to {w} W",
    "act.skip_interval": "skipped: minimum interval",
    "act.skip_output_unknown": "skipped: current output unknown",
    "act.skip_no_inverter": "skipped: no fresh inverter power",
    "act.skip_soc_pv_unknown": "skipped: SOC or PV power unknown",
    "act.ok_deadband": "ok: meter {meter} W within the deadband",
    "act.wait_output": "waiting: inverter delivers {inv} W of the {w} W set, although PV/battery could supply more",
    "act.ok_limit": "ok: meter {meter} W, inverter at its limit ({inv} W)",
    "act.ok_unchanged": "ok: setpoint {w} W unchanged",
    "act.dry_run": "DRY RUN: would set {w} W ({why})",
    "act.set": "set: {w} W ({why})",
    "act.set_failed": "FAILED to set {w} W ({why})",
    "act.export_guard": "feed-in {meter} W at the meter – charge reserve raised {old} → {new} W",
    "act.export_guard_relax": "no feed-in for a while – charge reserve eased {old} → {new} W",
    "act.export_guard_import": "import {meter} W at the meter – export-guard raise eased {old} → {new} W",
    "why.control": "meter {meter} W, inverter {inv} W, limit {cap} W",
    "why.control_fast": "meter {meter} W, inverter {inv} W, limit {cap} W – reduced without waiting for the interval",
    "why.failsafe": "meter value stale, failsafe",
    "why.pv_drop": "PV {pv} W below the output, limit {cap} W – reduced without waiting for the meter",
    # device limits (main account)
    "dev.guest": "Guest account: NIGHT_MIN_SOC is enforced by the bridge",
    "dev.unreadable": "Device limits not readable",
    "dev.already": "Device: discharge stop already {soc} %",
    "dev.would_write": "Controller off / dry run: would write discharge stop {old} → {new} % to the device",
    "dev.soc_set": "Device: discharge stop {old} → {new} % set",
    "dev.soc_failed": "FAILED to set the discharge stop to {new} %",
    "dev.country_set": "Device: feed-in limit (countryMaxPower) {w} W set",
    "dev.country_failed": "FAILED to set countryMaxPower to {w} W",
    # rejected settings
    "err.unknown_param": "unknown parameter {key}",
    "err.invalid_value": "{key}: invalid value {value}",
    "err.range": "{key}: must be between {lo} and {hi}",
    "err.release_over_full": "CHARGE_RELEASE_SOC must not exceed CHARGE_FULL_SOC",
    "err.unknown_device_param": "unknown device parameter {keys}",
    "err.country_range": "COUNTRY_MAX_POWER: must be a number between 0 and 2000",
    "err.country_main_only": "COUNTRY_MAX_POWER can only be changed with the main account (SUNSHARE_USER_GUEST=FALSE)",
    "err.country_needs_live": "Writing COUNTRY_MAX_POWER needs the controller enabled and out of dry run",
    # Sunshare cloud login
    "login.failed": "Sunshare login failed: {msg}",
    "login.unreachable": "Sunshare login: server not reachable ({reason})",
    "login.no_token": "Sunshare login: no access token in the response",
    # PV yield forecast (pvnode)
    "pvf.auth": "pvnode rejected the API key or site ID (HTTP {status})",
    "pvf.rate_limit": "pvnode request limit reached – the last forecast stays shown",
    "pvf.http": "pvnode answered with HTTP {status}",
    "pvf.network": "pvnode not reachable ({reason})",
    "pvf.invalid": "pvnode response contained no usable forecast",
}


class Msg:
    """A translatable message: `Msg("act.set", "ok", w=150, why=Msg("why.failsafe"))` (key and level are positional)."""

    __slots__ = ("key", "params", "level")

    def __init__(self, key: str, level: str = "info", /, **params: Any) -> None:  # positional-only: params may be named "key"
        if key not in EN:
            raise KeyError(f"unknown message key {key!r}")
        if level not in LEVELS:
            raise ValueError(f"unknown message level {level!r}")
        self.key, self.level, self.params = key, level, params

    def __str__(self) -> str:
        return EN[self.key].format(**{k: str(v) for k, v in self.params.items()})

    def __repr__(self) -> str:
        return f"Msg({self.key!r}, {self.level!r}, {self.params!r})"

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "level": self.level,
            "params": {k: v.to_dict() if isinstance(v, Msg) else v for k, v in self.params.items()},
        }


class MsgError(ValueError):
    """A rejected request whose reason the UI can show in the user's language."""

    def __init__(self, msg: Msg) -> None:
        super().__init__(str(msg))
        self.msg = msg
