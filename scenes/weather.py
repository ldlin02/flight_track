import urllib.request
import datetime
import time
import json
from math import ceil
from functools import lru_cache
from rgbmatrix import graphics
from utilities.animator import Animator
from setup import colours, fonts, frames
from config import WEATHER_LOCATION
import sys
from config import LOCATION_HOME

# Attempt to load config data
try:
    from config import OPENWEATHER_API_KEY

except (ModuleNotFoundError, NameError, ImportError):
    # If there's no config data
    OPENWEATHER_API_KEY = "62bbce5684148a4ae25790ae046a1625"

try:
    from config import TEMPERATURE_UNITS

except (ModuleNotFoundError, NameError, ImportError):
    # If there's no config data
    TEMPERATURE_UNITS = "metric"

if TEMPERATURE_UNITS != "metric" and TEMPERATURE_UNITS != "imperial":
    TEMPERATURE_UNITS = "metric"

# Weather API
WEATHER_API_URL = "https://taps-aff.co.uk/api/"
OPENWEATHER_API_URL = "https://api.openweathermap.org/data/2.5/"
WEATHER_RETRIES = 3


# Scene Setup
TEMPERATURE_REFRESH_SECONDS = 600
TEMPERATURE_FONT = fonts.small
TEMPERATURE_POSITION = (1, 22)


# Cache grabbing weather data
class WeatherError(Exception):
    """Raised when weather data cannot be retrieved after all retries."""
    pass


def grab_current_temperature_openweather(location, apikey, units):
    current_temp = None
    retries = WEATHER_RETRIES

    while retries:
        try:
            request = urllib.request.Request(
                OPENWEATHER_API_URL
                + "weather?lat=37.421651&lon=-122.15905951220887"
                + "&appid="
                + apikey
                + "&units="
                + units
            )
            request2 = urllib.request.Request(
                OPENWEATHER_API_URL
                + "forecast/daily?lat=37.421651&lon=-122.15905951220887&cnt=1"
                + "&appid="
                + apikey
            )
            raw_data = urllib.request.urlopen(request, timeout=3).read()
            raw_data_2 = urllib.request.urlopen(request2, timeout=3).read()
            content = json.loads(raw_data.decode("utf-8"))
            content2 = json.loads(raw_data_2.decode("utf-8"))
            current_temp = content["main"]["temp"]
            min_temp = content2["list"][0]["temp"]["min"]-273.15
            max_temp = content2["list"][0]["temp"]["max"]-273.15
            break
        except Exception as e:
            retries -= 1
            print("weather fetch failed")
    else:
        raise WeatherError(
            f"Failed to fetch current temperature for '{location}' "
            f"after {WEATHER_RETRIES} retries"
        )

    return current_temp, min_temp, max_temp


class WeatherScene(object):
    def __init__(self):
        super().__init__()
        self._last_temperature = None
        self._last_temperature_str = None

        # Attempt to grab the current temperature using OPENWEATHER if a key
        # is provided otherwise fallback on the taps-aff service
        self._temperature_providers = [
            lambda: grab_current_temperature_openweather(
                LOCATION_HOME, OPENWEATHER_API_KEY, TEMPERATURE_UNITS
            )
        ]


    @Animator.KeyFrame.add(frames.PER_SECOND * 1)
    def temperature(self, count):

        if len(self._data):
            # Don't draw if there's plane data
            return

        if not (count % TEMPERATURE_REFRESH_SECONDS):
            self.current_temperature = None
            self.minimum_temperature = None
            self.maximum_temperature = None
            for temperature in self._temperature_providers:
                try:
                    self.current_temperature,self.min_temperature,self.max_temperature = temperature()
                    break
                except WeatherError:
                    continue

        if self._last_temperature_str is not None:
            # Undraw old temperature
            _ = graphics.DrawText(
                self.canvas,
                TEMPERATURE_FONT,
                TEMPERATURE_POSITION[0],
                TEMPERATURE_POSITION[1],
                colours.BLACK,
                self._last_temperature_str,
            )

        if self.current_temperature:
            temp_str = f"{round(self.current_temperature)}°"
            range_str = f"|{round(self.min_temperature)}°-{round(self.max_temperature)}°"
            # Draw temperature
            _ = graphics.DrawText(
                self.canvas,
                TEMPERATURE_FONT,
                TEMPERATURE_POSITION[0],
                TEMPERATURE_POSITION[1],
                colours.ORANGE,
                temp_str,
            )

            _ = graphics.DrawText(
                self.canvas,
                TEMPERATURE_FONT,
                TEMPERATURE_POSITION[0]+15,
                TEMPERATURE_POSITION[1],
                colours.ORANGE_DARK,
                range_str,
            )

            self._last_temperature = self.current_temperature
            self._last_temperature_str = temp_str+range_str
