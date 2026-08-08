# HomeAssistant - Blauberg S21 Custom Component

# What This Is

This is a custom component to allows you to control and monitor your Blauberg S21 HVAC system locally.

# Installation and Configuration

## Manual install
Copy `custom_components` folder from this repository to `/config` of your Home Assistant instalation.

To configure this integration, go to Home Assistant web interface Configuration -> Integrations and then press "+" button and select "Blauberg S21".

When you are done with configuration you should see your device in Settings -> Devices & Services

# Manual Fan Speed

In addition to the preset fan speeds exposed as the climate entity's fan modes
(Low/Medium/High, or numbered presets 1-5 on devices configured for more than
3 levels), this fork adds a `number.<device>_manual_fan_speed` entity that
lets you set a continuous 0-100% fan speed.

This only has an effect once the climate entity's fan mode is set to
"Custom" — that switches the device into its manual speed mode, in which the
device uses this percentage instead of a preset. Selecting any other fan
mode makes the device ignore this value again.

# Development

See [underlying pybls21 library](https://github.com/jvitkauskas/pybls21)
