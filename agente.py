import ollama
import os
import subprocess
import json
import time

# =====================================================================
# 1. HERRAMIENTAS REALES DEL SISTEMA (Lo que la IA puede ejecutar)
# =====================================================================

def leer_archivo(ruta: str) -> str:
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error al leer archivo: {str(e)}"

def escribir_archivo(ruta: str, contenido: str) -> str:
    try:
        with open(ruta, 'w', encoding='utf-8') as f:
            f.write(contenido)
        return f"Archivo '{ruta}' guardado con éxito."
    except Exception as e:
        return f"Error al escribir archivo: {str(e)}"

def ejecutar_comando(comando: str) -> str:
    try:
        resultado = subprocess.run(comando, shell=True, capture_output=True, text=True, timeout=60)
        salida = resultado.stdout if resultado.stdout else ""
        errores = resultado.stderr if resultado.stderr else ""
        return f"STDOUT:\n{salida}\nSTDERR:\n{errores}"
    except Exception as e:
        return f"Error de ejecución: {str(e)}"

def listar_archivos() -> str:
    try:
        return f"Archivos en este directorio: {', '.join(os.listdir('.'))}"
    except Exception as e:
        return f"Error al listar: {str(e)}"

# Mapeo de funciones
funciones_disponibles = {
    'listar_archivos': listar_archivos,
    'leer_archivo': leer_archivo,
    'escribir_archivo': escribir_archivo,
    'ejecutar_comando': ejecutar_comando
}

# =====================================================================
# 2. ESQUEMAS DE LAS HERRAMIENTAS (Lo que la IA analiza)
# =====================================================================

herramientas = [
    {
        'type': 'function',
        'function': {
            'name': 'listar_archivos',
            'description': 'Muestra ÚNICAMENTE los archivos del directorio de trabajo actual (la carpeta local del script). NO sirve para buscar imágenes o archivos en todo el disco duro o en otras carpetas.',
            'parameters': {'type': 'object', 'properties': {}}
        }
    },
    {
        'type': 'function',
        'function': {
            'name': 'leer_archivo',
            'description': 'Lee el contenido de un archivo de texto o código específico.',
            'parameters': {
                'type': 'object',
                'properties': {'ruta': {'type': 'string', 'description': 'Nombre o ruta del archivo'}},
                'required': ['ruta']
            }
        }
    },
    {
        'type': 'function',
        'function': {
            'name': 'escribir_archivo',
            'description': 'Crea o sobrescribe un archivo con código o texto nuevo.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'ruta': {'type': 'string', 'description': 'Nombre del archivo a crear'},
                    'contenido': {'type': 'string', 'description': 'Contenido completo que se escribirá'}
                },
                'required': ['ruta', 'contenido']
            }
        }
    },
    {
        'type': 'function',
        'function': {
            'name': 'ejecutar_comando',
            'description': 'Ejecuta comandos de consola en el sistema operativo local. Utilízalo para correr scripts de Python que hayas programado para realizar tareas complejas (como buscar imágenes, contar extensiones o escanear directorios del sistema).',
            'parameters': {
                'type': 'object',
                'properties': {'comando': {'type': 'string', 'description': 'Comando de consola a correr'}},
                'required': ['comando']
            }
        }
    }
]

# =====================================================================
# 3. EXTRACTOR ROBUSTO DE BLOQUES JSON (BALANCEADOR DE LLAVES)
# =====================================================================

def extraer_acciones_de_texto(texto: str):
    """
    Escanea el texto y extrae de forma segura bloques encerrados entre llaves {}
    manejando anidamiento básico sin importar saltos de línea.
    """
    acciones_detectadas = []
    stack = []
    inicio = -1
    
    # Recorrer la cadena buscando llaves balanceadas
    for i, char in enumerate(texto):
        if char == '{':
            if len(stack) == 0:
                inicio = i
            stack.append(char)
        elif char == '}':
            if len(stack) > 0:
                stack.pop()
                if len(stack) == 0 and inicio != -1:
                    # Bloque potencial encontrado
                    bloque_candidato = text = texto[inicio:i+1]
                    try:
                        datos = json.loads(bloque_candidato)
                        nombre = datos.get('name') or datos.get('funcion') or datos.get('function')
                        args = datos.get('arguments') or datos.get('argumentos') or datos
                        
                        if nombre and nombre in funciones_disponibles:
                            if isinstance(args, dict) and 'arguments' in args:
                                args = args['arguments']
                            acciones_detectadas.append((nombre, args))
                    except json.JSONDecodeError:
                        pass # No era un JSON válido, continuamos
                    inicio = -1
                    
    return acciones_detectadas

# =====================================================================
# 4. BUCLE DE AGENTE AUTÓNOMO
# =====================================================================

historial_mensajes = [
    {
        'role': 'system',
        'content': (
            "Eres un asistente de desarrollo autónomo avanzado (estilo Claude Code). Tu objetivo es resolver la tarea por completo.\n"
            "Tienes herramientas para listar, leer, escribir archivos y ejecutar comandos.\n"
            "REGLA CRÍTICA DE BÚSQUEDA: La herramienta 'listar_archivos' SOLO ve la carpeta de trabajo actual. "
            "Si el usuario te pide buscar imágenes, contar archivos en la PC o realizar operaciones complejas en el disco, "
            "tienes PROHIBIDO usar 'listar_archivos'. En su lugar, debes escribir un script de Python personalizado utilizando "
            "'escribir_archivo' (por ejemplo, importando os para recorrer carpetas) y luego ejecutarlo con 'ejecutar_comando' "
            "para leer su resultado de consola.\n"
            "Si un comando falla, analiza el error, corrige tu lógica y vuelve a intentar. "
            "Devuelve tus llamadas a herramientas EXCLUSIVAMENTE en formato JSON limpio."
        )
    }
]

print("="*60)
print(" 🤖 BIENVENIDO A CLAUDE-CODE LOCAL PRO 2.0 (QWEN-3B) ")
print(" Escribe 'salir' para terminar la sesión.")
print("="*60)

ejecucion_autonoma = False

while True:
    if not ejecucion_autonoma:
        usuario = input("\n⌨️  ClaudeLocal > ")
        if usuario.lower() == 'salir':
            break
        historial_mensajes.append({'role': 'user', 'content': usuario})
    
    # Petición al modelo local
    respuesta = ollama.chat(model='qwen2.5-coder:3b', messages=historial_mensajes, tools=herramientas)
    
    acciones = []
    
    # Paso A: Intentar leer las herramientas detectadas nativamente por Ollama
    if respuesta.message.tool_calls:
        for llamada in respuesta.message.tool_calls:
            acciones.append((llamada.function.name, llamada.function.arguments))
            
    # Paso B: Usar extractor robusto si la IA imprimió texto o JSON libre
    if not acciones and respuesta.message.content:
        acciones = extraer_acciones_de_texto(respuesta.message.content)

    # Si no hay acciones que ejecutar, es una respuesta conversacional final
    if not acciones:
        print(f"\n💬 IA: {respuesta.message.content}")
        historial_mensajes.append({'role': 'assistant', 'content': respuesta.message.content})
        ejecucion_autonoma = False
        continue

    # Si hay acciones, entramos en modo ejecución autónoma de vuelta al bucle
    ejecucion_autonoma = True
    
    for nombre_funcion, argumentos in acciones:
        print(f"\n⚙️  [Agente] Ejecutando: {nombre_funcion}({argumentos})")
        time.sleep(0.5)
        
        try:
            if nombre_funcion == 'listar_archivos':
                resultado_accion = funciones_disponibles[nombre_funcion]()
            else:
                # Filtrar parámetros válidos para evitar errores de argumentos inesperados
                params = {k: v for k, v in argumentos.items() if k in ['ruta', 'contenido', 'comando']}
                resultado_accion = funciones_disponibles[nombre_funcion](**params)
        except Exception as e:
            resultado_accion = f"Error al ejecutar la herramienta en Python: {str(e)}"
            
        print(f"📦 [Sistema]: {resultado_accion}")
        
        # Enviar el resultado real al modelo para que siga razonando
        historial_mensajes.append({
            'role': 'user', 
            'content': f"[SISTEMA] Resultado de ejecutar {nombre_funcion}:\n{resultado_accion}"
        })