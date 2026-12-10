# Smart home: turn off TV and lights at 2:30 PM

## Home Assistant
Use [`turn_off_tv_and_lights_2_30pm.yaml`](turn_off_tv_and_lights_2_30pm.yaml).
Set your TV's entity ID, paste it into `automations.yaml`, and reload automations.
It turns off the TV, then every light (`entity_id: all`), daily at 14:30.

Some TVs can't be switched off over the network once idle (for example, an LG TV without
"Mobile TV On", or a Samsung TV without SmartThings). If the TV doesn't respond, put it on a
smart plug and use the `switch.turn_off` block instead.

## Google Home app
1. **Automations** > **+ Add** > **Household** (or **Personal**).
2. **Add starter** > **Time of day** > set **2:30 PM**, choose the days.
3. **Add action** > **Adjust home devices** > select the TV and all lights > **Turn off**.
4. **Save**.

## Amazon Alexa app
1. **More** > **Routines** > **+**.
2. **When this happens** > **Schedule** > **At time** > **2:30 PM**, set **Repeat**.
3. **Add action** > **Smart Home** > **All Devices** > pick the TV > **Power off**.
   Repeat for the lights, or choose a light group > **Power off**.
4. **Save**.

## SmartThings app
1. **Routines** > **+** > **If**: **Time of day** > **2:30 PM**.
2. **Then**: **Control devices** > select the TV and lights > **Off**.
3. **Save**.
