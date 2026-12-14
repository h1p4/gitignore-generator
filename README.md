# gitignore-generator

Herramienta de línea de comandos que **genera un `.gitignore`** a partir de los lenguajes que detecta en tu proyecto. Funciona sin conexión: las plantillas van incluidas en el script y solo usa la librería estándar de Python.

## Qué hace

- Recorre la carpeta del proyecto y detecta lenguajes por extensión (`.py`, `.ts`, `.go`…) y por archivos marcador (`package.json`, `Cargo.toml`, `pom.xml`…).
- Ignora carpetas de dependencias o compilación (`node_modules`, `.venv`, `target`, `build`…) al detectar.
- Combina las plantillas sin reglas repetidas y añade siempre reglas útiles para sistema operativo, editores y secretos (`.env`, `*.pem`, `*.key`…).
- Puede **fusionar** con un `.gitignore` existente añadiendo solo lo que falta, o mostrar el resultado sin escribir nada.

Lenguajes soportados: Python, Node/JavaScript/TypeScript, Java/Kotlin, Go, Rust, C/C++, C#, PHP, Ruby, Dart/Flutter y Terraform.

## Instalación

Requiere Python 3.8 o superior. No hay dependencias externas.

```bash
git clone https://github.com/h1p4/gitignore-generator.git
cd gitignore-generator
python gitignore_gen.py --help
```

## Uso

```bash
# Detecta lenguajes en la carpeta actual y crea .gitignore
python gitignore_gen.py

# Sobre otra carpeta, solo mostrando el resultado por pantalla
python gitignore_gen.py ruta/a/mi-proyecto --stdout

# Añade a un .gitignore existente solo las reglas que falten
python gitignore_gen.py ruta/a/mi-proyecto --merge

# Sobrescribe el .gitignore existente
python gitignore_gen.py ruta/a/mi-proyecto --force

# Elegir plantillas a mano, sin detección ni extras
python gitignore_gen.py --no-detect --no-extras --lang python --lang node --stdout

# Ver las plantillas disponibles
python gitignore_gen.py --list
```

Ejemplo de salida:

```
$ python gitignore_gen.py mi-proyecto --stdout
Lenguajes detectados: node, python
# Generado por gitignore-generator

# --- node ---
node_modules/
npm-debug.log*
...
```

### Opciones

| Opción | Descripción |
|---|---|
| `path` | Carpeta del proyecto (por defecto, la actual). |
| `-l, --lang NOMBRE` | Añade una plantilla a mano (se puede repetir). |
| `--no-detect` | No detecta lenguajes; usa solo `--lang`. |
| `--no-extras` | No incluye las plantillas `os`, `editors` y `secrets`. |
| `--stdout` | Imprime el resultado en vez de escribir el archivo. |
| `--merge` | Añade solo las reglas que falten al `.gitignore` existente. |
| `--force` | Sobrescribe un `.gitignore` existente. |
| `--list` | Lista las plantillas disponibles. |

Si ya existe un `.gitignore` y no pasas `--merge` ni `--force`, la herramienta no lo toca y termina con error.

## Tests

Los tests usan directorios temporales y no acceden a la red:

```bash
python -m unittest discover -s tests -v
```

## Licencia

MIT. Ver [LICENSE](LICENSE).
