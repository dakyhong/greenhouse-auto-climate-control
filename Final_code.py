# Import the E84 I2C API, a delay function, and the BMP280 I2C driver.
from machine import I2C, Pin
from utime import sleep
from bmp280_i2c import BMP280I2C

# Configure the E84's 3.3 V I2C header: P17_0 is SCL and P17_1 is SDA.
# These pins have board pull-ups; power the sensor from 3.3 V, not 5 V.
# 400 kHz selects fast-mode I2C.
i2c0 = I2C(scl="P17_0", sda="P17_1", freq=400000)

# Scan the bus for responding 7-bit I2C addresses. A BMP280 uses 0x76 when
# SDO is low and 0x77 when SDO is high; prefer 0x77 if both are present.
i2c_devices = i2c0.scan()
print("I2C devices:", [hex(address) for address in i2c_devices])
if 0x77 in i2c_devices:
    bmp280_address = 0x77
elif 0x76 in i2c_devices:
    bmp280_address = 0x76
else:
    # Stop here rather than letting sensor initialization fail with an I2C error.
    raise OSError("BMP280 not found at 0x76 or 0x77; check wiring and 3.3V power")

# Create the I2C-specific driver with the detected address and active bus.
bmp280_i2c = BMP280I2C(bmp280_address, i2c0)

# Set these to the E84 GPIO identifiers chosen during wiring.
FAN_A_PIN = "P16_0"
FAN_B_PIN = "P16_1"
LED_BLUE_BELOW_PIN = "P16_2"
LED_GREEN_IN_RANGE_PIN = "P16_3"
LED_RED_ABOVE_PIN = "P16_4"

TEMP_MIN_C = 21.5
TEMP_MAX_C = 22.0

# Assumes active-high MOSFET inputs and LEDs. Swap these values for active-low wiring.
OUTPUT_ON = 1
OUTPUT_OFF = 0

output_pin_ids = (
    FAN_A_PIN,
    FAN_B_PIN,
    LED_BLUE_BELOW_PIN,
    LED_GREEN_IN_RANGE_PIN,
    LED_RED_ABOVE_PIN,
)
if any(pin_id is None for pin_id in output_pin_ids):
    raise ValueError("Set all five output pin identifiers before running")

fan_a = Pin(FAN_A_PIN, Pin.OUT)
fan_b = Pin(FAN_B_PIN, Pin.OUT)
led_blue_below = Pin(LED_BLUE_BELOW_PIN, Pin.OUT)
led_green_in_range = Pin(LED_GREEN_IN_RANGE_PIN, Pin.OUT)
led_red_above = Pin(LED_RED_ABOVE_PIN, Pin.OUT)

outputs = (fan_a, fan_b, led_blue_below, led_green_in_range, led_red_above)
for output in outputs:
    output.value(OUTPUT_OFF)


def update_outputs(temperature_c):
    for output in outputs:
        output.value(OUTPUT_OFF)

    if temperature_c < TEMP_MIN_C:
        fan_a.value(OUTPUT_ON)
        led_blue_below.value(OUTPUT_ON)
        print("\nBELOW RANGE. HEATING SYSTEM ACTIVATED")
    elif temperature_c > TEMP_MAX_C:
        fan_b.value(OUTPUT_ON)
        led_red_above.value(OUTPUT_ON)
        print("\nABOVE RANGE. COOLING SYSTEM ACTIVATED")
    else:
        led_green_in_range.value(OUTPUT_ON)
        print("\nTEMPERATURE WITHIN RANGE")


# Read the compensated temperature continuously and print it once per second.
while True:
    readout = bmp280_i2c.measurements
    update_outputs(readout["t"])
    print(f"Temperature: {round(readout['t'], 2)} °C")
    sleep(1)