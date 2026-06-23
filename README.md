# Agente Local de IA (Ollama + Tool Calling)

Script en Python que implementa un agente conversacional autonomo utilizando la API de Ollama con capacidad de llamada a funciones (tool calling) para interactuar con el sistema operativo local.

## Descripcion

El agente procesa peticiones en lenguaje natural y decide de forma autonoma invocar funciones para realizar tareas en la maquina local.

## Herramientas Disponibles

1. `listar_archivos()`: Muestra el contenido del directorio actual.
2. `leer_archivo(ruta)`: Lee y devuelve el contenido de un archivo especifico.
3. `escribir_archivo(ruta, contenido)`: Crea o sobrescribe un archivo local.
4. `ejecutar_comando(comando)`: Ejecuta comandos de consola en el sistema local.

## Configuracion

1. Instala Ollama localmente y descarga un modelo compatible (ej. llama3):
   ```bash
   ollama run llama3
   ```
2. Instala la biblioteca oficial:
   ```bash
   pip install ollama
   ```
3. Ejecuta el script:
   ```bash
   python agente.py
   ```
