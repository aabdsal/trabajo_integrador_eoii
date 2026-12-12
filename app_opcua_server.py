import argparse

from asyncua.sync import Server

NAMESPACE_URI = "urn:freeopcua:python:server"

def run_opcua_server(port=4840, runtime_sec=0):
    
    server = Server()
    server.set_endpoint(f"opc.tcp://localhost:{port}/freeopcua/server/")

    idx = server.register_namespace(NAMESPACE_URI)
    robObj = server.nodes.objects.add_object(idx, "Robot1")
    
    rob1_posx = robObj.add_variable(idx, "R1Pos_x", 0.0)
    rob1_posy = robObj.add_variable(idx, "R1Pos_y", 0.0)
    rob1_bateria = robObj.add_variable(idx, "Bateria", 100.0)
    rob1_tempMotor = robObj.add_variable(idx, "TempMotor", 0.0)
    rob1_estado = robObj.add_variable(idx, "Estado", "SIN_DATOS")

    rob1_posx.set_writable()
    rob1_posy.set_writable()
    rob1_bateria.set_writable()
    rob1_tempMotor.set_writable()
    rob1_estado.set_writable()

    plantaObj = server.nodes.objects.add_object(idx, "PlantaIndustrial")
    planta_temp = plantaObj.add_variable(idx, "Temperatura", 20.0)
    planta_temp.set_writable()

    server.start()

    try:
        print("Servidor OPCUA en ejecución...")
        while True:
            if runtime_sec > 0:
                import time

                time.sleep(runtime_sec)
                break
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor TCP concurrente de control (EOII)"
    )
    parser.add_argument("--port", type=int, default=4840, help="Puerto OPCUA")
    parser.add_argument(
        "--runtime",
        type=int,
        default=0,
        help="Tiempo de ejecución en segundos, 0 para ejecutar indefinidamente",
    )
    args = parser.parse_args()
    run_opcua_server(port=args.port, runtime_sec=args.runtime)
