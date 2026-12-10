"""Install UrDash and configure credentials in HA's integration options."""

import re

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .provider import DEFAULT_MODEL, responses_url


class UrDashConfigFlow(ConfigFlow, domain="urdash"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="UrDash", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ProviderOptions()


class ProviderOptions(OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        options = self.config_entry.options
        errors = {}
        saved_base_url = options.get("base_url", "")
        saved_model = options.get("model", DEFAULT_MODEL)
        if user_input is not None:
            if user_input["provider"] == "deterministic":
                return self.async_create_entry(data={"provider": "deterministic"})
            secret = user_input.get("api_key", "").strip() or options.get("api_key")
            model = user_input["model"].strip()
            base_url = user_input.get("base_url", "").strip()
            if not secret or not re.fullmatch(r"[!-~]{1,512}", secret):
                errors["api_key"] = "invalid_key"
            if not model or len(model) > 512 or not model.isprintable():
                errors["model"] = "invalid_model"
            else:
                saved_model = model
            try:
                responses_url(base_url)
            except ValueError:
                errors["base_url"] = "invalid_base_url"
            else:
                saved_base_url = base_url
            if not errors:
                return self.async_create_entry(
                    data={
                        "provider": "openai",
                        "model": model,
                        "api_key": secret,
                        "base_url": base_url,
                    }
                )
        schema = vol.Schema(
            {
                vol.Required(
                    "provider", default=options.get("provider", "deterministic")
                ): vol.In(("deterministic", "openai")),
                vol.Required("model", default=saved_model): TextSelector(),
                vol.Optional(
                    "base_url", description={"suggested_value": saved_base_url}
                ): str,
                vol.Optional("api_key"): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
