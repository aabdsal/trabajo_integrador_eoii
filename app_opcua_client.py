import argparse
import random
import time

from asyncua.sync import Client

NAMESPACE_URI = "urn:freeopcua:python:server"
PERIODO_SEC = 0.5


def run_opcua_client(port=4840, num_iter=360) -> list:
    client = Client(f"opc.tcp://127.0.0.1:{port}/freeopcua/server/")
    estados = []

    client.connect()
    try:
        namespace_idx = client.get_namespace_index(NAMESPACE_URI)
        objects = client.nodes.objects
        robot = objects.get_child([f"{namespace_idx}:Robot1"])
        temperatura = objects.get_child(
            [f"{namespace_idx}:PlantaIndustrial", f"{namespace_idx}:Temperatura"]
        )
        variables_robot = {
            nombre: robot.get_child([f"{namespace_idx}:{nombre}"])
            for nombre in ("R1Pos_x", "R1Pos_y", "Bateria", "TempMotor", "Estado")
        }

        estado_anterior = None
        ciclo = 0
        while num_iter == 0 or ciclo < num_iter:
            temp_amb = round(random.uniform(18.0, 28.0), 2)
            temperatura.write_value(temp_amb)

            valores = {
                nombre: var.read_value() for nombre, var in variables_robot.items()
            }
            estado = str(valores["Estado"])
            estados.append(estado)

            marca_alarma = " [ALARMA]" if estado.startswith("ALARM_") else ""
            print(
                f"Robot1 -> Pos=({valores['R1Pos_x']}, {valores['R1Pos_y']}) "
                f"Bat={valores['Bateria']}% TempMotor={valores['TempMotor']}°C "
                f"Estado={estado}{marca_alarma} | TempAmb={temp_amb}°C"
            )

            if estado_anterior is not None and estado != estado_anterior:
                print(
                    f"Cambio de estado en Robot1: {estado_anterior} -> {estado}{marca_alarma}"
                )

            estado_anterior = estado
            ciclo += 1
            time.sleep(PERIODO_SEC)
    except KeyboardInterrupt:
        print("\nCliente OPC UA detenido por el usuario.")
    finally:
        client.disconnect()

    return estados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Cliente OPC UA de Robot1 y PlantaIndustrial (EOII)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=4840,
        help="Puerto OPC UA",
    )
    parser.add_argument(
        "--num-iter",
        type=int,
        default=360,
        help="Número de ciclos de lectura (0 = sin fin)",
    )

    args = parser.parse_args()

    estados = run_opcua_client(port=args.port, num_iter=args.num_iter)
    print(f"Total estados registrados: {len(estados)}")
