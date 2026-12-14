#!/usr/bin/env python3
"""gitignore-generator: crea un .gitignore segun los lenguajes detectados en un proyecto.

Solo usa la libreria estandar. Las plantillas van incluidas en el propio
script, asi que funciona sin conexion a internet.
"""

import argparse
import os
import sys
from typing import Dict, Iterable, List, Optional, Set

__version__ = "1.0.0"

# Carpetas que nunca se recorren al detectar lenguajes.
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    "env", "target", "build", "dist", "bin", "obj", ".idea", ".vscode",
    "vendor", ".gradle", ".next", ".nuxt", ".tox", ".mypy_cache",
}

# Plantillas: nombre -> lineas del .gitignore.
TEMPLATES: Dict[str, List[str]] = {
    "python": [
        "__pycache__/", "*.py[cod]", "*$py.class", "*.egg-info/", ".eggs/",
        "build/", "dist/", ".venv/", "venv/", "env/", ".pytest_cache/",
        ".mypy_cache/", ".tox/", ".coverage", "htmlcov/", ".ipynb_checkpoints/",
    ],
    "node": [
        "node_modules/", "npm-debug.log*", "yarn-debug.log*", "yarn-error.log*",
        "pnpm-debug.log*", ".npm/", ".yarn/cache/", "dist/", "build/",
        "coverage/", ".next/", ".nuxt/", ".cache/", "*.tsbuildinfo",
    ],
    "java": [
        "*.class", "*.jar", "*.war", "*.ear", "*.log", "target/", ".gradle/",
        "build/", "out/", "hs_err_pid*",
    ],
    "go": [
        "*.exe", "*.exe~", "*.dll", "*.so", "*.dylib", "*.test", "*.out",
        "vendor/", "go.work",
    ],
    "rust": ["target/", "**/*.rs.bk", "*.pdb"],
    "c-cpp": [
        "*.o", "*.obj", "*.a", "*.lib", "*.so", "*.dll", "*.dylib", "*.exe",
        "*.out", "*.d", "build/", "cmake-build-*/", "CMakeFiles/",
        "CMakeCache.txt",
    ],
    "csharp": [
        "bin/", "obj/", "*.user", "*.suo", "*.userprefs", ".vs/",
        "*.nupkg", "packages/", "TestResults/",
    ],
    "php": ["vendor/", "composer.phar", ".phpunit.result.cache"],
    "ruby": [
        "*.gem", ".bundle/", "vendor/bundle/", "log/", "tmp/", "coverage/",
        ".byebug_history",
    ],
    "dart": [".dart_tool/", ".packages", "build/", ".flutter-plugins",
             ".flutter-plugins-dependencies"],
    "terraform": [".terraform/", "*.tfstate", "*.tfstate.*", "crash.log",
                  "*.tfvars", ".terraform.lock.hcl"],
    # Plantillas generales, siempre utiles.
    "os": [".DS_Store", "Thumbs.db", "desktop.ini", "ehthumbs.db", "*~"],
    "editors": [".idea/", ".vscode/", "*.swp", "*.swo", "*.sublime-workspace"],
    "secrets": [".env", ".env.*", "!.env.example", "*.pem", "*.key", "*.pfx",
                "id_rsa*", "*.log"],
}

DEFAULT_EXTRAS = ["os", "editors", "secrets"]

# Reglas de deteccion: lenguaje -> (extensiones, archivos marcador).
DETECTION_RULES: Dict[str, Dict[str, Set[str]]] = {
    "python": {"ext": {".py", ".pyw", ".ipynb"},
               "files": {"requirements.txt", "pyproject.toml", "setup.py",
                         "Pipfile"}},
    "node": {"ext": {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue"},
             "files": {"package.json"}},
    "java": {"ext": {".java", ".kt", ".kts"},
             "files": {"pom.xml", "build.gradle", "build.gradle.kts"}},
    "go": {"ext": {".go"}, "files": {"go.mod"}},
    "rust": {"ext": {".rs"}, "files": {"Cargo.toml"}},
    "c-cpp": {"ext": {".c", ".h", ".cpp", ".hpp", ".cc", ".cxx"},
              "files": {"CMakeLists.txt", "Makefile"}},
    "csharp": {"ext": {".cs", ".csproj", ".sln", ".fs"}, "files": set()},
    "php": {"ext": {".php"}, "files": {"composer.json"}},
    "ruby": {"ext": {".rb"}, "files": {"Gemfile", "Rakefile"}},
    "dart": {"ext": {".dart"}, "files": {"pubspec.yaml"}},
    "terraform": {"ext": {".tf", ".tfvars"}, "files": set()},
}

HEADER = "# Generado por gitignore-generator"


def detect_languages(root: str, max_files: int = 20000) -> List[str]:
    """Recorre `root` y devuelve los lenguajes detectados, ordenados.

    Ignora carpetas tipicas de dependencias o compilacion y deja de leer
    tras `max_files` archivos para no tardar en proyectos enormes.
    """
    if not os.path.isdir(root):
        raise NotADirectoryError(f"No es una carpeta: {root}")

    ext_map: Dict[str, str] = {}
    file_map: Dict[str, str] = {}
    for lang, rule in DETECTION_RULES.items():
        for ext in rule["ext"]:
            ext_map[ext] = lang
        for name in rule["files"]:
            file_map[name] = lang

    found: Set[str] = set()
    seen = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            seen += 1
            if name in file_map:
                found.add(file_map[name])
            ext = os.path.splitext(name)[1].lower()
            if ext in ext_map:
                found.add(ext_map[ext])
            if seen >= max_files:
                return sorted(found)
    return sorted(found)


def build_gitignore(languages: Iterable[str],
                    extras: Iterable[str] = DEFAULT_EXTRAS) -> str:
    """Construye el contenido del .gitignore sin lineas repetidas."""
    sections: List[str] = [HEADER]
    seen: Set[str] = set()
    ordered: List[str] = []
    for name in list(languages) + list(extras):
        if name not in TEMPLATES:
            raise ValueError(f"Plantilla desconocida: {name}")
        if name not in ordered:
            ordered.append(name)

    for name in ordered:
        lines = [ln for ln in TEMPLATES[name] if ln not in seen]
        if not lines:
            continue
        seen.update(lines)
        sections.append("")
        sections.append(f"# --- {name} ---")
        sections.extend(lines)
    return "\n".join(sections) + "\n"


def merge_gitignore(existing: str, generated: str) -> str:
    """Anade al contenido existente solo las reglas que aun no tiene."""
    present = {ln.strip() for ln in existing.splitlines() if ln.strip()}
    new_lines: List[str] = []
    for ln in generated.splitlines():
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped not in present:
            new_lines.append(stripped)
            present.add(stripped)
    if not new_lines:
        return existing
    result = existing
    if result and not result.endswith("\n"):
        result += "\n"
    if result:
        result += "\n"
    result += HEADER + " (reglas anadidas)\n" + "\n".join(new_lines) + "\n"
    return result


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="gitignore_gen",
        description="Genera un .gitignore segun los lenguajes detectados "
                    "en un proyecto.",
    )
    parser.add_argument("path", nargs="?", default=".",
                        help="carpeta del proyecto (por defecto: la actual)")
    parser.add_argument("-l", "--lang", action="append", default=[],
                        metavar="NOMBRE",
                        help="anade una plantilla a mano (se puede repetir)")
    parser.add_argument("--no-detect", action="store_true",
                        help="no detectar lenguajes, usar solo --lang")
    parser.add_argument("--no-extras", action="store_true",
                        help="no incluir las plantillas os/editors/secrets")
    parser.add_argument("--list", action="store_true",
                        help="muestra las plantillas disponibles y sale")
    parser.add_argument("--stdout", action="store_true",
                        help="imprime el resultado en vez de escribir el archivo")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--merge", action="store_true",
                       help="anade solo las reglas que falten al .gitignore "
                            "existente")
    group.add_argument("--force", action="store_true",
                       help="sobrescribe un .gitignore existente")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)

    if args.list:
        for name in sorted(TEMPLATES):
            tag = " (extra)" if name in DEFAULT_EXTRAS else ""
            print(f"{name}{tag}")
        return 0

    unknown = [n for n in args.lang if n not in TEMPLATES]
    if unknown:
        print(f"Error: plantilla desconocida: {', '.join(unknown)}. "
              "Usa --list para ver las disponibles.", file=sys.stderr)
        return 2

    try:
        detected = [] if args.no_detect else detect_languages(args.path)
    except (NotADirectoryError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    languages = detected + [n for n in args.lang if n not in detected]
    extras = [] if args.no_extras else DEFAULT_EXTRAS
    if not languages and not extras:
        print("Error: no se detecto ningun lenguaje y no hay plantillas que "
              "usar. Prueba con --lang.", file=sys.stderr)
        return 1

    content = build_gitignore(languages, extras)
    if detected:
        print(f"Lenguajes detectados: {', '.join(detected)}", file=sys.stderr)
    else:
        print("No se detectaron lenguajes.", file=sys.stderr)

    if args.stdout:
        sys.stdout.write(content)
        return 0

    target = os.path.join(args.path, ".gitignore")
    try:
        if os.path.exists(target):
            if args.merge:
                with open(target, "r", encoding="utf-8") as fh:
                    existing = fh.read()
                merged = merge_gitignore(existing, content)
                if merged == existing:
                    print("El .gitignore ya tenia todas las reglas.",
                          file=sys.stderr)
                    return 0
                content = merged
            elif not args.force:
                print(f"Error: {target} ya existe. Usa --merge o --force.",
                      file=sys.stderr)
                return 1
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    except OSError as exc:
        print(f"Error al escribir {target}: {exc}", file=sys.stderr)
        return 1

    print(f"Escrito: {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
