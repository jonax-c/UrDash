"""Disposable local HA entities. No device, camera input or external service."""

from io import BytesIO

from homeassistant.components.camera import DATA_COMPONENT as CAMERAS
from homeassistant.components.camera import Camera
from homeassistant.components.media_player import (
    DATA_COMPONENT as PLAYERS,
)
from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerState,
)
from homeassistant.components.media_player import (
    MediaPlayerEntityFeature as Feature,
)
from homeassistant.util.dt import utcnow
from PIL import Image, ImageDraw


class Timeline(MediaPlayerEntity):
    _attr_name = "UrDash Timeline"
    _attr_should_poll = False
    _attr_media_title = "本機測試 · 03:00"
    _attr_media_duration = 180
    _attr_media_position = 24
    _attr_state = MediaPlayerState.PAUSED
    _attr_supported_features = Feature.SEEK | Feature.PLAY | Feature.PAUSE

    async def async_media_seek(self, position):
        self._attr_media_position = int(position)
        self._attr_media_position_updated_at = utcnow()
        self.async_write_ha_state()

    async def async_media_play(self):
        if self.state == MediaPlayerState.PAUSED:
            self._attr_state = MediaPlayerState.PLAYING
            await self.async_media_seek(self.media_position % 180)

    async def async_media_pause(self):
        if self.state == MediaPlayerState.PLAYING:
            elapsed = (utcnow() - self.media_position_updated_at).total_seconds()
            self._attr_state = MediaPlayerState.PAUSED
            await self.async_media_seek(min(self.media_position + elapsed, 180))


class LiveRadio(MediaPlayerEntity):
    _attr_name = "UrDash Radio"
    _attr_should_poll = False
    _attr_media_title = "模擬直播 · 不支援定位"
    _attr_state = MediaPlayerState.PLAYING


class Pattern(Camera):
    _attr_name = "UrDash Test Pattern"
    _attr_should_poll = False
    _attr_frame_interval = 0.5

    def __init__(self):
        super().__init__()
        self.clients = 0
        self.index = 0

    @property
    def extra_state_attributes(self):
        return {"active_clients": self.clients}

    async def handle_async_mjpeg_stream(self, request):
        self.clients += 1
        self.async_write_ha_state()
        try:
            return await super().handle_async_mjpeg_stream(request)
        finally:
            self.clients -= 1
            self.async_write_ha_state()

    async def async_camera_image(self, width=None, height=None):
        self.index += 1
        return await self.hass.async_add_executor_job(self.frame, self.index)

    @staticmethod
    def frame(index):
        image = Image.new("RGB", (480, 270), "#101c30")
        draw = ImageDraw.Draw(image)
        for i, fill in enumerate(
            ("#ace7dc", "#eda460", "#8599ff", "#ef708b", "#4868a0")
        ):
            draw.rectangle((24 + i * 88, 28, 104 + i * 88, 150), fill)
        x = 26 + 12 * (index % 34)
        draw.rectangle((x, 161, x + 24, 177), "#ffffff")
        draw.text(
            (24, 197),
            f"UrDash   /   SYNTHETIC    {index:06}",
            fill="white",
            font_size=24,
        )
        with BytesIO() as stream:
            image.save(stream, format="JPEG")
            return stream.getvalue()


async def async_setup(hass, config):
    await hass.data[PLAYERS].async_add_entities([Timeline(), LiveRadio()])
    await hass.data[CAMERAS].async_add_entities([Pattern()])
    return True
