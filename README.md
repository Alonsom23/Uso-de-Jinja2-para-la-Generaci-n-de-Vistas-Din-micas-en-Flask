# Uso de Jinja2 para la Generación de Vistas Dinámicas en Flask

Este proyecto es una aplicación web para la gestión de una biblioteca personal, desarrollada con **Flask** para el backend y **KeyDB** (compatible con Redis) como base de datos en memoria. La aplicación utiliza extensivamente el motor de plantillas **Jinja2** para la generación dinámica de contenido HTML, asegurando una clara separación entre la lógica de la aplicación y la presentación visual.

## Características Principales

* **Interfaz Web Completa**: Permite la gestión de libros a través de una interfaz de usuario basada en navegador.
* **CRUD (Crear, Leer, Actualizar, Eliminar)**:
    * **Agregar Libro**: Formulario HTML para añadir nuevos libros.
    * **Listar Libros**: Muestra todos los libros en una tabla dinámica.
    * **Buscar Libros**: Permite filtrar libros por título, autor o género.
    * **Actualizar Libro**: Formulario pre-rellenado para modificar detalles de libros existentes.
    * **Eliminar Libro**: Proceso de eliminación con una **página de confirmación** para evitar borrados accidentales.
* **Almacenamiento en Memoria**: Utiliza **KeyDB** (o Redis) mediante `redis-py` para operaciones de alta velocidad.
* **Serialización JSON**: Los datos de cada libro se almacenan en KeyDB como objetos JSON serializados.
* **Integración Completa con Jinja2**:
    * **Herencia de Plantillas**: Uso de `base.html` para un diseño consistente.
    * **Contenido Dinámico**: Generación de tablas, formularios y mensajes utilizando variables (`{{ ... }}`), bucles (`{% for ... %}`) y condicionales (`{% if ... %}`).
* **Mensajes Flash**: Notificaciones visuales (éxito, error, información) para el usuario.
* **Estilo Básico con Bootstrap**: Uso de Bootstrap 5 para un diseño responsivo y moderno.

## Requisitos del Sistema

* **Python 3.x**
* **KeyDB Server** (o Redis Server compatible): Debe estar ejecutándose.
* **Dependencias de Python**: Listadas en `requirements.txt`.

## Instalación y Configuración de KeyDB (Local)

1.  **Descarga KeyDB Server**:
    * Accede a las [releases de KeyDB en GitHub](https://github.com/EQ-Alpha/KeyDB/releases).
    * Descarga el archivo ZIP para tu sistema operativo (ej. `KeyDB_Windows_x64.zip` para Windows).
2.  **Descomprime**:
    * Extrae el contenido del ZIP en una ubicación de fácil acceso (ej. `C:\KeyDB`).
3.  **Ejecuta el Servidor**:
    * Abre una terminal (CMD o PowerShell).
    * Navega a la carpeta donde descomprimiste KeyDB (ej. `cd C:\KeyDB`).
    * Inicia el servidor:
        ```bash
        keydb.exe keydb.conf
        ```
        Mantén esta terminal abierta mientras uses la aplicación. KeyDB opera por defecto en el puerto `6379`.

## Configuración del Proyecto Python

1.  **Clona el Repositorio** (o descarga los archivos de la carpeta `tar7`).
2.  **Abre la Carpeta `tar7` en Visual Studio Code.**
3.  **Crea y Activa un Entorno Virtual**:
    ```bash
    python -m venv venv
    # Para Windows PowerShell:
    .\venv\Scripts\Activate
    # Para Windows CMD:
    # venv\Scripts\activate
    ```
4.  **Instala las Dependencias de Python**:
    ```bash
    pip install -r requirements.txt
    ```
    Esto instalará `Flask`, `redis`, `python-dotenv`, y otras librerías necesarias.

5.  **Configura el Archivo `.env`**:
    * En la raíz de la carpeta `tar7`, crea un archivo llamado `.env` (con el punto inicial).
    * Añade el siguiente contenido, **ajustando si es necesario** los valores de host, puerto y contraseña para tu configuración de KeyDB:
        ```env
        FLASK_APP=app.py
        FLASK_ENV=development
        SECRET_KEY=TU_CLAVE_SECRETA_ALEATORIA_PARA_FLASK # ¡CAMBIA ESTO EN PRODUCCIÓN!
        KEYDB_HOST=localhost
        KEYDB_PORT=6379
        # Si KeyDB tiene una contraseña, descomenta y usa:
        # KEYDB_PASSWORD=tu_contraseña_de_keydb
        ```
        **Nota**: La `SECRET_KEY` es vital para la seguridad de Flask (sesiones y mensajes `flash`). **¡En un entorno de producción, debe ser una cadena aleatoria y muy compleja!**

## Cómo Ejecutar la Aplicación Web

1.  **Asegúrate de que tu servidor KeyDB esté ejecutándose** en su propia ventana de terminal.
2.  **Abre una nueva terminal** en VS Code y navega a la **raíz de la carpeta `tar7`**.
3.  **Activa tu entorno virtual** (`(venv)`) si aún no lo está.
4.  **Inicia la aplicación Flask**:
    ```bash
    flask run
    ```
5.  Abre tu navegador web y navega a la URL que aparecerá en la terminal (usualmente `http://127.0.0.1:5000/`).

## Estructura de Datos de los Libros en KeyDB

Cada libro se almacena como un par clave-valor en KeyDB:
* **Clave**: `libro:<ID_único_UUID>` (ejemplo: `libro:a1b2c3d4-e5f6-7890-1234-567890abcdef`).
* **Valor**: Un objeto JSON serializado que representa el libro, incluyendo su `id` único.

**Ejemplo de un documento JSON de libro:**

```json
{
    "id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "titulo": "El Nombre del Viento",
    "autor": "Patrick Rothfuss",
    "genero": "Fantasía",
    "leido": true
}