"""Config flow — zero-question create; everything tunable lives in options."""

from __future__ import annotations

import json

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    OPT_TURN_CREDENTIAL,
    OPT_TURN_HOST,
    OPT_TURN_LAN_HOST,
    OPT_TURN_STUN,
    OPT_TURN_TLS,
    OPT_TURN_USERNAME,
    DEFAULT_ALLOW_DROP_IN,
    DEFAULT_ANSWER_DASHBOARD,
    DEFAULT_LOCAL_PREVIEW_ASPECT,
    DEFAULT_LOCAL_PREVIEW_POSITION,
    DEFAULT_MIRROR_LOCAL,
    DEFAULT_RING_TIMEOUT,
    DEFAULT_SHOW_LOCAL_PREVIEW,
    DEFAULT_TURN_STUN,
    DEFAULT_TURN_TLS,
    DEFAULT_VIDEO_BITRATE,
    DEFAULT_VIDEO_CODEC,
    DEFAULT_VIDEO_HEIGHT,
    DEFAULT_VIDEO_WIDTH,
    DOMAIN,
    OPT_ALLOW_DROP_IN,
    OPT_ANSWER_DASHBOARD,
    OPT_CALLER_PREVIEW_URL,
    OPT_ICE_SERVERS,
    OPT_LOCAL_PREVIEW_ASPECT,
    OPT_LOCAL_PREVIEW_POSITION,
    OPT_MIRROR_LOCAL,
    OPT_PERSON_NOTIFY_MAP,
    OPT_RING_TIMEOUT,
    OPT_SHOW_LOCAL_PREVIEW,
    OPT_VIDEO_BITRATE,
    OPT_VIDEO_CODEC,
    OPT_VIDEO_HEIGHT,
    OPT_VIDEO_WIDTH,
    VIDEO_CODECS,
)


class VideocallConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        # single_config_entry in manifest guards duplicates; no fields to ask.
        return self.async_create_entry(title="Video Call", data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return VideocallOptionsFlow()


def _prefill(key, source, default=""):
    """Pre-fill an editable text field via suggested_value — NOT default.

    A default= re-applies the previous value when the box is emptied, so the
    field could never be CLEARED (e.g. you could never remove a configured TURN
    server); suggested_value lets a blank submission persist as blank.
    """
    return vol.Optional(key, description={"suggested_value": source.get(key, default)})


def _dropdown(options):
    return SelectSelector(
        SelectSelectorConfig(
            options=options,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


class VideocallOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        # menu = the closest thing to buttons a config flow offers. Common config
        # lives in Settings; the error-prone raw-JSON overrides live in Advanced
        # (a typo there silently breaks calls, so keep it out of the way).
        return self.async_show_menu(
            step_id="init",
            menu_options=["settings", "media", "preview", "advanced", "prune"],
        )

    async def async_step_prune(self, user_input=None):
        from . import async_prune_offline_endpoints

        count = async_prune_offline_endpoints(self.hass)
        return self.async_abort(
            reason="pruned", description_placeholders={"count": str(count)}
        )

    def _save(self, user_input: dict):
        # options is ONE dict shared across steps — MERGE so saving Settings
        # never wipes the Advanced JSON (and vice-versa).
        return self.async_create_entry(
            title="", data={**self.config_entry.options, **user_input}
        )

    async def async_step_settings(self, user_input=None):
        if user_input is not None:
            # the credential is never pre-filled, so blank = keep the stored one
            if not user_input.get(OPT_TURN_CREDENTIAL):
                user_input.pop(OPT_TURN_CREDENTIAL, None)
            return self._save(user_input)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                # simple TURN config (preferred) — composed into ICE server-side.
                # Text fields pre-fill via suggested_value so they can be CLEARED
                # (emptying turn_host disables TURN; default= would re-save it).
                _prefill(OPT_TURN_HOST, opts): str,
                _prefill(OPT_TURN_USERNAME, opts): str,
                # secret: masked input, not echoed back into the form
                vol.Optional(OPT_TURN_CREDENTIAL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                _prefill(OPT_TURN_LAN_HOST, opts): str,
                vol.Optional(
                    OPT_TURN_TLS,
                    default=opts.get(OPT_TURN_TLS, DEFAULT_TURN_TLS),
                ): bool,
                # coturn (and most self-hosted TURN) answers STUN on the same
                # port — one checkbox instead of hand-writing stun: JSON.
                vol.Optional(
                    OPT_TURN_STUN,
                    default=opts.get(OPT_TURN_STUN, DEFAULT_TURN_STUN),
                ): bool,
                vol.Optional(
                    OPT_RING_TIMEOUT,
                    default=opts.get(OPT_RING_TIMEOUT, DEFAULT_RING_TIMEOUT),
                ): vol.All(int, vol.Range(min=5, max=300)),
                vol.Optional(
                    OPT_ALLOW_DROP_IN,
                    default=opts.get(OPT_ALLOW_DROP_IN, DEFAULT_ALLOW_DROP_IN),
                ): bool,
                _prefill(OPT_ANSWER_DASHBOARD, opts, DEFAULT_ANSWER_DASHBOARD): str,
                # caller preview relay (fork): empty = feature off
                _prefill(OPT_CALLER_PREVIEW_URL, opts): str,
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema)

    async def async_step_media(self, user_input=None):
        errors = {}
        if user_input is not None:
            bitrate_mbps = user_input[OPT_VIDEO_BITRATE]
            if bitrate_mbps != 0 and bitrate_mbps < 0.1:
                errors[OPT_VIDEO_BITRATE] = "bitrate_too_low"
            else:
                options = dict(user_input)
                options[OPT_VIDEO_BITRATE] = round(bitrate_mbps * 1_000_000)
                return self._save(options)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    OPT_VIDEO_CODEC,
                    default=opts.get(OPT_VIDEO_CODEC, DEFAULT_VIDEO_CODEC),
                ): _dropdown(list(VIDEO_CODECS)),
                vol.Optional(
                    OPT_VIDEO_WIDTH,
                    default=opts.get(OPT_VIDEO_WIDTH, DEFAULT_VIDEO_WIDTH),
                ): vol.All(int, vol.Range(min=160, max=7680)),
                vol.Optional(
                    OPT_VIDEO_HEIGHT,
                    default=opts.get(OPT_VIDEO_HEIGHT, DEFAULT_VIDEO_HEIGHT),
                ): vol.All(int, vol.Range(min=120, max=4320)),
                vol.Optional(
                    OPT_VIDEO_BITRATE,
                    default=opts.get(OPT_VIDEO_BITRATE, DEFAULT_VIDEO_BITRATE)
                    / 1_000_000,
                ): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
            }
        )
        return self.async_show_form(
            step_id="media", data_schema=schema, errors=errors
        )

    async def async_step_preview(self, user_input=None):
        if user_input is not None:
            return self._save(user_input)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    OPT_MIRROR_LOCAL,
                    default=opts.get(OPT_MIRROR_LOCAL, DEFAULT_MIRROR_LOCAL),
                ): bool,
                vol.Optional(
                    OPT_SHOW_LOCAL_PREVIEW,
                    default=opts.get(
                        OPT_SHOW_LOCAL_PREVIEW, DEFAULT_SHOW_LOCAL_PREVIEW
                    ),
                ): bool,
                vol.Optional(
                    OPT_LOCAL_PREVIEW_ASPECT,
                    default=opts.get(
                        OPT_LOCAL_PREVIEW_ASPECT, DEFAULT_LOCAL_PREVIEW_ASPECT
                    ),
                ): _dropdown(
                    [
                        SelectOptionDict(value="auto", label="Auto"),
                        SelectOptionDict(value="portrait", label="Portrait"),
                        SelectOptionDict(value="landscape", label="Landscape"),
                    ]
                ),
                vol.Optional(
                    OPT_LOCAL_PREVIEW_POSITION,
                    default=opts.get(
                        OPT_LOCAL_PREVIEW_POSITION, DEFAULT_LOCAL_PREVIEW_POSITION
                    ),
                ): _dropdown(
                    [
                        SelectOptionDict(value="top_left", label="Top left"),
                        SelectOptionDict(value="top_right", label="Top right"),
                        SelectOptionDict(value="bottom_left", label="Bottom left"),
                        SelectOptionDict(value="bottom_right", label="Bottom right"),
                    ]
                ),
            }
        )
        return self.async_show_form(step_id="preview", data_schema=schema)

    async def async_step_advanced(self, user_input=None):
        # Raw-JSON overrides / troubleshooting only — most people never touch
        # these (the TURN fields + "Use TURN for STUN" cover normal setups).
        errors = {}
        if user_input is not None:
            # Require valid JSON AND the right container type — a valid-JSON
            # scalar like null/5 would otherwise save and later crash the
            # consumer (ice_servers wants a list, person_notify_map a dict).
            for key, empty, expected in (
                (OPT_ICE_SERVERS, "[]", list),
                (OPT_PERSON_NOTIFY_MAP, "{}", dict),
            ):
                try:
                    parsed = json.loads(user_input.get(key) or empty)
                except ValueError:
                    errors[key] = "invalid_json"
                else:
                    if not isinstance(parsed, expected):
                        errors[key] = "invalid_json"
                    # secrets live only in the masked Settings field — this box
                    # is echoed back in plain text every time it's opened.
                    elif expected is list and any(
                        isinstance(s, dict) and "credential" in s for s in parsed
                    ):
                        errors[key] = "credential_in_json"
            if not errors:
                return self._save(user_input)

        # on an error re-render, keep the just-typed (invalid) values so the typo
        # is fixable in place; on first render pre-fill from saved options.
        src = user_input if user_input is not None else self.config_entry.options
        multiline = TextSelector(TextSelectorConfig(multiline=True))
        schema = vol.Schema(
            {
                # raw RTCIceServer[] override. Blank → default STUN (or the
                # "Use TURN for STUN" checkbox) + your TURN; [] → no defaults.
                _prefill(OPT_ICE_SERVERS, src): multiline,
                _prefill(OPT_PERSON_NOTIFY_MAP, src, "{}"): multiline,
            }
        )
        return self.async_show_form(
            step_id="advanced", data_schema=schema, errors=errors
        )
