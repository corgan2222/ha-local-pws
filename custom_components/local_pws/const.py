"""Constants for the Local Weather Station integration."""

from datetime import timedelta

DOMAIN = "local_pws"

CONF_WU_ID = "wunderground_id"
CONF_WU_KEY = "wunderground_key"
CONF_WC_ID = "weathercloud_id"
CONF_WC_KEY = "weathercloud_key"
CONF_FORECAST_ENTITY = "forecast_entity"

DEFAULT_PORT = 80

# Measured: Wunderground uploads every minute, Weathercloud only every 12 minutes.
STALE_AFTER = timedelta(minutes=30)
