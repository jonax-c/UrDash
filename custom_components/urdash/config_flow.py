"""Install UrDash and configure credentials in HA's integration options."""

import re
from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .contract import Problem
from .provider import DEFAULT_MODEL, OpenAIProvider, responses_url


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
    def __init__(self):
        self._pending = None
        self._test_result = None

    async def async_step_init(self, user_input=None):
        options = (
            self._pending if self._pending is not None else self.config_entry.options
        )
        errors = {}
        provider = options.get("provider", "deterministic")
        shown_base_url = options.get("base_url", "")
        shown_model = options.get("model", DEFAULT_MODEL)
        if user_input is not None:
            provider = user_input["provider"]
            if provider == "deterministic":
                self._pending = {"provider": provider}
                return self._review()
            secret = (
                user_input.get("api_key", "").strip()
                or options.get("api_key")
                or self.config_entry.options.get("api_key")
            )
            model = user_input["model"].strip()
            base_url = user_input.get("base_url", "").strip()
            if not secret or not re.fullmatch(r"[!-~]{1,512}", secret):
                errors["api_key"] = "invalid_key"
            if not model or len(model) > 512 or not model.isprintable():
                errors["model"] = "invalid_model"
            else:
                shown_model = model
            try:
                target = urlsplit(responses_url(base_url))
                # A blank key may reuse a credential only at its original origin.
                if secret and not user_input.get("api_key", "").strip():
                    source = (
                        options if options.get("api_key") else self.config_entry.options
                    )
                    previous = urlsplit(responses_url(source.get("base_url", "")))
                    if previous[:2] != target[:2]:
                        errors["api_key"] = "new_origin"
            except ValueError:
                errors["base_url"] = "invalid_base_url"
            else:
                shown_base_url = base_url
            if not errors:
                self._pending = {
                    "provider": provider,
                    "model": model,
                    "api_key": secret,
                    "base_url": base_url,
                }
                return self._review()
        schema = vol.Schema(
            {
                vol.Required("provider", default=provider): vol.In(
                    ("deterministic", "openai")
                ),
                vol.Required("model", default=shown_model): TextSelector(),
                vol.Optional(
                    "base_url", description={"suggested_value": shown_base_url}
                ): str,
                vol.Optional("api_key"): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=schema, errors=errors, last_step=False
        )

    def _review(self, result=None):
        choices = ["save", "edit"]
        if self._pending["provider"] == "openai":
            choices.insert(0, "test_connection")
        return self.async_show_menu(
            step_id="review" if result is None else "test_result",
            menu_options=choices,
            description_placeholders={"result": result} if result is not None else None,
        )

    async def async_step_review(self, user_input=None):
        return self._review()

    async def async_step_test_result(self, user_input=None):
        return self._review(self._test_result)

    async def async_step_edit(self, user_input=None):
        return await self.async_step_init()

    async def async_step_save(self, user_input=None):
        data, self._pending = self._pending, None
        return self.async_create_entry(data=data)

    async def async_step_test_connection(self, user_input=None):
        options = self._pending
        provider = OpenAIProvider(
            async_get_clientsession(self.hass),
            options["api_key"],
            options["model"],
            options["base_url"],
        )
        try:
            await provider.test_connection()
        except Problem as error:
            self._test_result = str(error)
        else:
            self._test_result = "Connection successful. The selected model returned a valid Structured Outputs response."
        return await self.async_step_test_result()
