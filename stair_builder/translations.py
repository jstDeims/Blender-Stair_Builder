import bpy

# Keeps Blender's own translations of common words from overriding ours.
CONTEXT = "StairBuilder"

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
    "Shape keys no longer match the steps": "Las claves de forma ya no coinciden con los escalones",
    "Tread": "Huella",
    "Riser": "Contrahuella",
    "Total height": "Altura total",
    "Changing a value discards mesh edits": "Cambiar un valor borra los retoques",
    "Handles": "Gizmos",
    "Which handles to show in the viewport": "Qué gizmos se ven en la vista",
    "Only the handles of the stair": "Solo los gizmos de la escalera",
    "Only the handles of the railing": "Solo los gizmos de la baranda",
    "All": "Todos",
    "Every handle": "Todos los gizmos",
    "Add Railing": "Añadir baranda",
    "Remove Railing": "Quitar baranda",
    "Add or remove the railings of the stair": "Añade o quita las barandas de la escalera",
    "Top Offset": "Offset superior",
    "Raises or lowers the top of the base and what stands on it, keeping the start in place": "Sube o baja la parte de arriba de la base y lo que sostiene, sin mover el arranque",
    "Start Extension": "Extensión inicial",
    "How far the rails reach before the first post": "Cuánto sobresalen los palos antes del primer poste",
    "End Extension": "Extensión final",
    "How far the rails reach beyond the last post": "Cuánto sobresalen los palos tras el último poste",
    "Concentric": "Concéntrica",
    "Steps in rings around a center: a corner, or all the way round":
        "Escalones en anillos alrededor de un centro: una esquina, o una vuelta completa",
    "Angle": "Ángulo",
    "Space the stair covers around the center. All the way round it has no railings":
        "Espacio que abarca la escalera alrededor del centro. En vuelta completa no tiene barandas",
    "Full Turn": "Vuelta completa",
    "Go all the way round, 360 degrees, without railings. Turn it off to go back":
        "Da la vuelta completa, 360 grados, sin barandas. Desactívalo para volver atrás",
    "Thickness of the vertical posts, up to that of the base":
        "Grosor de los postes verticales, hasta el de la base",
    "Subdivisions": "Subdivisiones",
    "Faces of the corner: more make it rounder": "Caras de la esquina: más la hacen más redonda",
    "Invert Corner": "Invertir esquina",
    "Climb from the corner towards the walls": "Se sube desde el rincón hacia las paredes",
    "Extend Side A": "Alargar lado A",
    "Straight stretch of the first side": "Tramo recto del primer lado",
    "Extend Side B": "Alargar lado B",
    "Straight stretch of the second side": "Tramo recto del segundo lado",
    "Center Size": "Tamaño del centro",
    "Start Depth": "Bajar inicio",
    "How far the start face goes below the ground": "Cuánto baja la pared inicial por debajo del suelo",
    "Symmetric Margins": "Márgenes simétricos",
    "Give the end wall the same size as the start margin, never less than the offset": "Da a la pared final la misma medida que el margen inicial, nunca menos que el offset",
    "Railing": "Baranda",
    "Add railings on the sides": "Añade barandas a los lados",
    "Left Side": "Lado izquierdo",
    "Railing on the left, going up": "Baranda a la izquierda, subiendo",
    "Right Side": "Lado derecho",
    "Railing on the right, going up": "Baranda a la derecha, subiendo",
    "Railing Base": "Base de la baranda",
    "Shape of the top of the base": "Forma de arriba de la base",
    "Ramp": "Rampa",
    "Base with a sloped top": "Base con la parte de arriba en rampa",
    "Base that follows the steps": "Base que sigue los escalones",
    "Base Underside": "Debajo de la base",
    "Shape below the railing base": "Forma bajo la base de la baranda",
    "Base Thickness": "Grosor de la base",
    "Thickness of the railing base": "Grosor de la base de la baranda",
    "Base Offset": "Offset de la base",
    "Raises the base above the steps, or lowers it below": "Sube la base por encima de los escalones, o la baja por debajo",
    "Base Depth": "Fondo de la base",
    "How far the base reaches below the steps": "Cuánto baja la base por debajo de los escalones",
    "Post Thickness": "Grosor de los postes",
    "Rail Thickness": "Grosor de los pasamanos",
    "Thickness of the horizontal rails": "Grosor de los palos horizontales",
    "Railing Height": "Altura de la baranda",
    "Height of the top rail above the base": "Altura del palo superior sobre la base",
    "Rails": "Barandas horizontales",
    "Number of horizontal rails": "Cantidad de palos horizontales",
    "Posts": "Postes",
    "Number of vertical posts on each side": "Cantidad de palos verticales por lado",
    "Segments": "Segmentos",
    "Divisions of the railing along the whole stair": "Divisiones de la baranda a lo largo de toda la escalera",
    "Section Vertices": "Vértices de la sección",
    "4 makes square bars, more makes them round": "4 hace palos cuadrados, más los hace redondos",
    "Custom Heights": "Alturas personalizadas",
    "Set the height of each rail": "Ajusta la altura de cada palo",
    "Height of this rail above the base": "Altura de este palo sobre la base",
    "Rail 1": "Baranda 1",
    "Rail 2": "Baranda 2",
    "Rail 3": "Baranda 3",
    "Rail 4": "Baranda 4",
    "Rail 5": "Baranda 5",
    "Rail 6": "Baranda 6",
    "Rail 7": "Baranda 7",
    "Rail 8": "Baranda 8",
    "A full turn has no railings": "Una vuelta completa no tiene barandas",
    "Dimensions": "Medidas",
    "Base and Margins": "Base y márgenes",
    "Mesh": "Malla",
    "Presets": "Predefinidas",
    "Stair Preset": "Escalera predefinida",
    "Preset": "Predefinida",
    "Give the stair the values of a ready-made one": "Da a la escalera los valores de una ya hecha",
    "Interior": "Interior",
    "Exterior": "Exterior",
    "Spiral": "Caracol",
    "Corner": "Esquina",
    "Round Platform": "Plataforma redonda",
    "Straight stair between floors, with railings on both sides": "Escalera recta entre pisos, con barandas a ambos lados",
    "Wide, low steps on a solid base, without railings": "Escalones anchos y bajos sobre base sólida, sin barandas",
    "One turn around a center column, with a railing on the outside": "Una vuelta alrededor de una columna central, con baranda por fuera",
    "Gentle arc with railings on both sides": "Arco suave con barandas a ambos lados",
    "Steps around a corner, 90 degrees": "Escalones alrededor de una esquina, 90 grados",
    "Steps all the way round a center, without railings": "Escalones que dan la vuelta completa a un centro, sin barandas",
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
