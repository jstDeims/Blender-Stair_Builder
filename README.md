# Stair Builder

Add-on para Blender que crea escaleras editables: planas, curvas y circulares.
*Blender add-on for editable flat, curved and circular stairs (English and Spanish interface).*

## Qué hace

- Controles en la vista 3D para cambiar medidas y cantidad de escalones, además del panel.
- Tres formas: plana, curva (arco o modo Bezier) y circular, con columna central opcional.
- Tipos de base: losa inclinada, escalonada invertida y base maciza (esta última no en la circular).
- La escalera se puede seguir editando siempre, o convertirse en una malla normal.
- Botón para restablecer la escalera, compatible con deshacer y rehacer.

## Instalación

1. Descarga `stair_builder-1.10.2.zip` desde **Releases** (no el "Source code").
2. En Blender: **Editar > Preferencias > Obtener extensiones**, menú de la flecha arriba a la derecha, **Instalar desde disco**.

## Uso

Crea una escalera con **Shift+A > Malla > Escalera**, o desde la barra lateral (tecla N), pestaña **Stairs**.

## Compatibilidad

Probado en Blender 5.3.1. El manifiesto permite desde la 4.2, pero las versiones anteriores a la 5.3 no se han probado.

## Desarrollo

Pruebas sin ventana (`blender` es la ruta del ejecutable):

```bash
blender --background --factory-startup --python-exit-code 1 --python tests/test_stairs.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_shapes.py
```

`tests/run_undo.sh` ejecuta las pruebas de deshacer y rehacer en Windows con Git Bash.

## Licencia

GPL-3.0-or-later. Ver [LICENSE](LICENSE).
