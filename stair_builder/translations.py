import bpy

from .properties import CONTEXT

SPANISH = {
    "Stair": "Escalera",
    "Stairs": "Escaleras",
    "Add Stair": "Crear escalera",
    "Add an editable stair at the 3D cursor": "Crea una escalera editable en el cursor 3D",
    "Make Regular Mesh": "Convertir en malla",
    "Remove the stair parameters and keep a regular mesh":
        "Quita los parámetros de la escalera y deja una malla normal",
    "Reset Stair": "Restablecer escalera",
    "Leave the stair as it was created: shape, measurements, position and rotation":
        "Deja la escalera como se creó: forma, medidas, posición y rotación",
    "Length": "Longitud",
    "Total horizontal run of the stair": "Recorrido horizontal total de la escalera",
    "Height": "Altura",
    "Total rise of the steps": "Altura total de los escalones",
    "Width": "Ancho",
    "Total width of the stair": "Ancho total de la escalera",
    "Offset": "Offset",
    "Thickness of the base, or distance to the ground":
        "Grosor de la base, o distancia hasta el suelo",
    "Steps": "Escalones",
    "Number of steps": "Cantidad de escalones",
    "Base Type": "Tipo de base",
    "Shape below the steps": "Forma bajo los escalones",
    "Sloped Slab": "Losa inclinada",
    "Smooth ramp below the steps": "Rampa lisa bajo los escalones",
    "Inverted Steps": "Escalonada invertida",
    "Inverted copy of the steps below": "Copia invertida de los escalones por debajo",
    "Solid Base": "Base maciza",
    "Raised stair filled down to the ground": "Escalera elevada y rellena hasta el suelo",
    "Start Margin": "Margen inicial",
    "Horizontal flat base before the ramp starts":
        "Base plana horizontal antes de que empiece la rampa",
    "End Margin": "Margen final",
    "Vertical wall below the top of the far end":
        "Pared vertical bajo la parte superior del extremo final",
    "Shape": "Forma",
    "Path followed by the stair": "Recorrido que sigue la escalera",
    "Flat": "Plana",
    "Straight stair": "Escalera recta",
    "Curved": "Curva",
    "Arc between a start and an end point": "Arco entre un punto inicial y uno final",
    "Circular": "Circular",
    "Spiral around a center": "Espiral alrededor de un centro",
    "Curvature": "Curvatura",
    "How far the middle moves to the side. Negative curves the other way":
        "Cuánto se desplaza el medio hacia un lado. En negativo curva al otro lado",
    "Center Distance": "Separación del centro",
    "Distance from the center to the inner edge of the steps":
        "Distancia del centro al borde interior de los escalones",
    "Start Angle": "Ángulo inicial",
    "Where the stair starts around the center":
        "Dónde empieza la escalera alrededor del centro",
    "Turns": "Vueltas",
    "Number of turns, keeping the distance between them":
        "Cantidad de vueltas, manteniendo la distancia entre ellas",
    "Turn Distance": "Distancia entre ciclos",
    "Height between one turn and the next": "Altura entre una vuelta y la siguiente",
    "Reverse Direction": "Invertir giro",
    "Go up clockwise": "Sube en el sentido de las agujas del reloj",
    "Center Column": "Columna central",
    "Add a column in the center": "Añade una columna en el centro",
    "Column Radius": "Radio de la columna",
    "Radius of the column. It can go through the stair":
        "Radio de la columna. Puede atravesar la escalera",
    "Fill to Stairs": "Llenar hasta la escalera",
    "Make the column reach the inner edge of the steps":
        "La columna llega hasta el borde interior de los escalones",
    "Smoothness": "Suavidad",
    "Sections of each step. 1 makes straight edges":
        "Tramos de cada escalón. 1 deja bordes rectos",
    "Turns touch each other": "Las vueltas se tocan",
    "Start Direction": "Dirección inicial",
    "Turns the direction the stair leaves its start":
        "Gira la dirección con la que la escalera sale del inicio",
    "End Direction": "Dirección final",
    "Turns the direction the stair arrives at its end":
        "Gira la dirección con la que la escalera llega al final",
    "Direction limited by the width": "Dirección limitada por el ancho",
    "Column Vertices": "Vértices de la columna",
    "Vertices around the column": "Vértices alrededor de la columna",
    "Column Top": "Columna arriba",
    "How far the column rises above the stair. Negative ends it lower":
        "Cuánto sube la columna por encima de la escalera. En negativo termina más abajo",
    "Column Bottom": "Columna abajo",
    "How far the column goes below the stair. Negative starts it higher":
        "Cuánto baja la columna por debajo de la escalera. En negativo empieza más arriba",
    "Bezier Mode": "Modo Bezier",
    "Shape the curve with a handle at each end": "Da forma a la curva con un manejador en cada extremo",
    "Start Handle": "Manejador inicial",
    "From the start point to its control point": "Del punto inicial a su punto de control",
    "End Handle": "Manejador final",
    "From the end point to its control point": "Del punto final a su punto de control",
    "The curve crosses itself": "La curva se cruza consigo misma",
    "Tread": "Huella",
    "Riser": "Contrahuella",
    "Total height": "Altura total",
    "Changing a value discards mesh edits": "Cambiar un valor borra los retoques",
}


def _table():
    # Operator names are looked up in the "Operator" context, the rest in "*".
    entries = {}
    for source, target in SPANISH.items():
        entries[("*", source)] = target
        entries[("Operator", source)] = target
        entries[(CONTEXT, source)] = target
    return {locale: entries for locale in bpy.app.translations.locales
            if locale == "es" or locale.startswith("es_")}


def register():
    bpy.app.translations.register(__package__, _table())


def unregister():
    bpy.app.translations.unregister(__package__)
