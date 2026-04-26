import subprocess
import time
import os
import re
from datetime import datetime

# Configuración
CYCLE_TIME = 120  # segundos
SENSORS = {
    8: "5m",
    9: "60m"
}

PARAMS = ["OX", "TEMP", "SAL", "PH"]

# Rangos
RANGES = {
    "OX": (5, 20),
    "TEMP": (8, 18),
    "PH": (6.5, 8.5),
    "SAL": (25, 40)
}

# Estado de sensores
sensor_data = {
    8: {},
    9: {}
}

last_update = {
    8: {},
    9: {}
}

start_cycle = time.time()


def clear():
    os.system("clear")


def get_status(param, value, last_time):
    now = time.time()

    if param not in last_time:
        return "⚪ ESPERANDO"

    if now - last_time[param] > CYCLE_TIME:
        return "🔴 SIN RESPUESTA"

    if value == 0:
        return "🔴 VALOR 0"

    if param in RANGES:
        low, high = RANGES[param]
        if value < low or value > high:
            return "🟡 FUERA RANGO"

    return "🟢 OK"


def render():
    clear()
    now = time.time()
    elapsed = int(now - start_cycle)

    print("========================================")
    print("   DIAGNÓSTICO OPC - TEKFISH")
    print("========================================")
    print(f"CICLO: {elapsed}s / {CYCLE_TIME}s")
    print("")

    for sensor_id, depth in SENSORS.items():
        print(f" SENSOR {depth} (ID {sensor_id})")
        print("----------------------------------------")

        for param in PARAMS:
            value = sensor_data[sensor_id].get(param, "--")
            status = get_status(param, value, last_update[sensor_id])

            print(f" {param:<5} {str(value):<10} {status}")

        print("")

    print("Ctrl+C para salir")


# Ejecutar journalctl
cmd = ["journalctl", "-u", "tekfish-opc.service", "--follow", "-n", "0"]
process = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)

try:
    for line in process.stdout:
        if "{'center':" in line:
            try:
                data_str = line.split("]: ")[1]
                data = eval(data_str)

                sensor = data["sensor"]
                param = data["medicion"]["type"]
                value = float(data["medicion"]["value"])

                if sensor in sensor_data:
                    sensor_data[sensor][param] = value
                    last_update[sensor][param] = time.time()

                # reset ciclo si pasan 2 min
                if time.time() - start_cycle > CYCLE_TIME:
                    start_cycle = time.time()
                    for s in sensor_data:
                        sensor_data[s] = {}
                        last_update[s] = {}

                render()

            except Exception as e:
                pass

except KeyboardInterrupt:
    print("\nSaliendo...")