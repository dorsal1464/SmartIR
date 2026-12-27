[![](https://img.shields.io/github/v/release/smartHomeHub/SmartIR.svg?style=flat-square)](https://github.com/smartHomeHub/SmartIR/releases/latest) [![](https://img.shields.io/badge/Home%20Assistant-Marketplace-blue.svg?style=flat-square)](#marketplace-home-assistant-202611) [![Open your Home Assistant instance and open a repository inside the Home Assistant Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=smartHomeHub&repository=SmartIR&category=integration)

> ### ⚠️ Warning  
> You are free to fork, modify, and use the code in this repository in accordance with the applicable open-source license.  
>  
> **However, the name "SmartIR" must not be used in any capacity**, especially for promoting, rebranding, or distributing your own fork or derivative works.  
>  
> Please respect this guideline to preserve the original project's identity.

## Overview
SmartIR is a custom integration for controlling **climate devices**, **media players**, **fans** and **lights** via infrared controllers.<br>
SmartIR currently supports the following controllers:
* [Broadlink](https://www.home-assistant.io/integrations/broadlink/)
* [Xiaomi IR Remote (ChuangmiIr)](https://www.home-assistant.io/integrations/remote.xiaomi_miio/)
* [LOOK.in Remote](http://look-in.club/devices/remote)
* [ESPHome User-defined service for remote transmitter](https://esphome.io/components/api.html#user-defined-services)
* [MQTT Publish service](https://www.home-assistant.io/docs/mqtt/service/)

More than 120 climate devices are currently supported out-of-the-box, mainly for the Broadlink controller, thanks to our awesome community.<br><br>
Don't forget to **star** the repository if you had fun!<br><br>


## Installation
SmartIR 1.18.5 requires **Home Assistant 2026.11.0 or newer**. This minimum is checked when SmartIR starts. Restart Home Assistant after upgrading SmartIR.

### *Marketplace (Home Assistant 2026.11+)*
Home Assistant 2026.11 and newer includes the Marketplace under **Settings > Marketplace**. Once SmartIR is listed in the catalog, search for SmartIR and select **Install**.

Until then, add SmartIR as a custom repository:
1. Go to **Settings > Marketplace** and select **Add from link**. Connect your GitHub account if prompted.
2. Enter `https://github.com/smartHomeHub/SmartIR` and select **Add**.
3. Open SmartIR, select **Install**, and restart Home Assistant when prompted.

The Marketplace preserves local codebooks stored in `custom_components/smartir/codes/` during updates. For installations managed by the Marketplace, turn off SmartIR's own updater in `configuration.yaml` so the two update mechanisms do not conflict:
```yaml
smartir:
  check_updates: false
```

### *Manual*
**(1)** Place the `custom_components` folder in your configuration directory (or add its contents to an existing `custom_components` folder).
It should look similar to this:
```
<config directory>/
|-- custom_components/
|   |-- smartir/
|       |-- __init__.py
|       |-- climate.py
|       |-- fan.py
|       |-- light.py
|       |-- media_player.py
|       |-- etc...
```
**(2)** Add the following to your configuration.yaml file.
```yaml
smartir:
```

SmartIR automatically detects updates after each HA startup and asks you to install them. It also has a mechanism that prevents you from updating if the last SmartIR version is incompatible with your HA instance. You can disable this feature by setting SmartIR as follows:
```yaml
smartir:
  check_updates: false
```

If you would like to get updates from the rc branch (Release Candidate), configure SmartIR as follows:
```yaml
smartir:
  update_branch: rc
```

**(3)** Configure a platform.

### *HACS (Home Assistant 2026.10 and older)*
If you are still using Home Assistant 2026.10 or older with HACS, add SmartIR as a [custom repository](https://hacs.xyz/docs/faq/custom_repositories/). In this case, it is recommended that you turn off automatic updates, as above.
<br><br>


## Platform setup instructions
Click on the links below for instructions on how to configure each platform.
* [Climate platform](/docs/CLIMATE.md)
* [Media Player platform](/docs/MEDIA_PLAYER.md)
* [Fan platform](/docs/FAN.md)
* [Light platform](/docs/LIGHT.md)
* [Codebook JSON format](/docs/CODE_FORMAT.md)
<br><br>

## See also
* [Discussion about SmartIR Climate (Home Assistant Community)](https://community.home-assistant.io/t/smartir-control-your-climate-tv-and-fan-devices-via-ir-rf-controllers/)
