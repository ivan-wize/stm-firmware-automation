# Sprout firmware drift detected - results

**23/25 passed**, 2 failed.

## ❌ boot: system identity is reported  (FAIL, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `system matches schema` - system: missing fields ['free_heap']; wrong types: uptime_ms (want int, got str) | `['firmware', 'hw_rev', 'uid', 'uptime_ms']` | **Fail** |
| `system.firmware exists` | `sprout-fw 0.4.1` | Pass |
| `system.free_heap > 0` - path not found |  | **Fail** |

## ✅ sensor: air temperature reads back an injected value  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.air_temp matches schema` | `schema ok` | Pass |
| `sensor.air_temp.value == 23.5` | `23.5` | Pass |
| `sensor.air_temp.unit == "C"` | `C` | Pass |
| `sensor.air_temp.ok == true` | `True` | Pass |

## ✅ actuator: fan enables to a running state at full level  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.fan.state == "running"` | `running` | Pass |
| `actuator.fan.enabled == true` | `True` | Pass |
| `actuator.fan.level within 5% of 100` | `100` | Pass |

## ✅ actuator: heater disables on command  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.heater.state == "idle"` | `idle` | Pass |
| `actuator.heater.enabled == false` | `False` | Pass |

## ✅ fault: over-temperature latches and trips the heater  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.over_temp matches schema` | `schema ok` | Pass |
| `fault.over_temp.active == true` | `True` | Pass |
| `fault.over_temp.code == "E03"` | `E03` | Pass |
| `actuator.heater.enabled == false` | `False` | Pass |
| `climate.state == "fault"` | `fault` | Pass |

## ✅ fault: reservoir empty stops the pump  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.reservoir_empty.active == true` | `True` | Pass |
| `actuator.pump.enabled == false` | `False` | Pass |

## ✅ fault: grow-light with no measured lux faults and shuts off  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.light_fault.active == true` | `True` | Pass |
| `actuator.grow_light.enabled == false` | `False` | Pass |

## ✅ fault: a stale sensor raises sensor_timeout  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.sensor_timeout.active == true` | `True` | Pass |

## ✅ sensor.air_temp: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.air_temp matches schema` | `schema ok` | Pass |

## ✅ sensor.air_humidity: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.air_humidity matches schema` | `schema ok` | Pass |

## ✅ sensor.soil_moisture: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.soil_moisture matches schema` | `schema ok` | Pass |

## ✅ sensor.light_lux: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.light_lux matches schema` | `schema ok` | Pass |

## ✅ sensor.reservoir_level: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.reservoir_level matches schema` | `schema ok` | Pass |

## ✅ sensor.co2_ppm: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `sensor.co2_ppm matches schema` | `schema ok` | Pass |

## ✅ actuator.grow_light: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.grow_light matches schema` | `schema ok` | Pass |

## ✅ actuator.mister: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.mister matches schema` | `schema ok` | Pass |

## ✅ actuator.fan: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.fan matches schema` | `schema ok` | Pass |

## ✅ actuator.pump: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.pump matches schema` | `schema ok` | Pass |

## ✅ actuator.heater: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `actuator.heater matches schema` | `schema ok` | Pass |

## ✅ fault.reservoir_empty: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.reservoir_empty matches schema` | `schema ok` | Pass |

## ✅ fault.sensor_timeout: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.sensor_timeout matches schema` | `schema ok` | Pass |

## ✅ fault.over_temp: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.over_temp matches schema` | `schema ok` | Pass |

## ✅ fault.light_fault: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `fault.light_fault matches schema` | `schema ok` | Pass |

## ✅ climate: schema  (PASS, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `climate matches schema` | `schema ok` | Pass |

## ❌ system: schema  (FAIL, 0 ms)

| Check | Observed | Result |
|-------|----------|--------|
| `system matches schema` - system: missing fields ['free_heap']; wrong types: uptime_ms (want int, got str) | `['firmware', 'hw_rev', 'uid', 'uptime_ms']` | **Fail** |

