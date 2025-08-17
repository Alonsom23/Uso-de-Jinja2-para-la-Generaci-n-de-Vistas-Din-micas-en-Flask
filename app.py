from flask import Flask, render_template, request, redirect, url_for, flash
from database import get_redis_client, close_db_connection # Importa las funciones de conexión
import json
import uuid # Para generar IDs únicos para los libros
import os
from redis.exceptions import RedisError

app = Flask(__name__)
# Configura la clave secreta de Flask, fundamental para sesiones y mensajes flash.
# La obtiene del .env o usa un valor por defecto (¡cambiar en producción!)
app.secret_key = os.getenv("SECRET_KEY", "super_secret_key_default") 

# Prefijo para las claves de los libros en KeyDB (ej: "libro:ID_UUID")
BOOK_KEY_PREFIX = "libro:"

# --- Funciones de Lógica de Negocio (CRUD) que interactúan con KeyDB ---
# Estas funciones son llamadas por las rutas de Flask.

def _add_book_to_db(titulo: str, autor: str, genero: str = None, leido: bool = False):
    """Agrega un nuevo libro a KeyDB como un objeto JSON serializado."""
    r = get_redis_client()
    if r is None:
        return None # No hay conexión a DB

    book_id = str(uuid.uuid4()) # Genera un ID único universal
    key = f"{BOOK_KEY_PREFIX}{book_id}"

    book_data = {
        "id": book_id, # Incluye el ID también dentro del documento JSON
        "titulo": titulo,
        "autor": autor,
        "genero": genero,
        "leido": leido
    }

    try:
        # Serializa el diccionario a una cadena JSON y lo almacena en KeyDB
        r.set(key, json.dumps(book_data))
        return book_data # Devuelve el libro agregado si fue exitoso
    except RedisError as e:
        flash(f"Error al agregar libro: {e}", "danger")
        return None

def _get_all_books_from_db():
    """Obtiene todos los libros de KeyDB, deserializando el JSON."""
    r = get_redis_client()
    if r is None:
        return []

    books = []
    try:
        # Usa SCAN para iterar sobre todas las claves que comienzan con BOOK_KEY_PREFIX
        for key in r.scan_iter(f"{BOOK_KEY_PREFIX}*"):
            book_json = r.get(key) # Obtiene la cadena JSON
            if book_json:
                try:
                    books.append(json.loads(book_json)) # Deserializa a diccionario Python
                except json.JSONDecodeError:
                    flash(f"Advertencia: No se pudo decodificar el JSON para la clave {key}.", "warning")
                    continue
        # Opcional: ordena los libros por título antes de devolverlos
        books.sort(key=lambda x: x.get('titulo', '').lower())
        return books
    except RedisError as e:
        flash(f"Error al obtener libros: {e}", "danger")
        return []

def _get_book_by_id_from_db(book_id: str):
    """Obtiene un libro específico de KeyDB por su ID."""
    r = get_redis_client()
    if r is None:
        return None

    key = f"{BOOK_KEY_PREFIX}{book_id}"
    try:
        book_json = r.get(key)
        if book_json:
            return json.loads(book_json) # Deserializa y devuelve el diccionario
        return None # No se encontró el libro
    except RedisError as e:
        flash(f"Error al obtener libro por ID: {e}", "danger")
        return None
    except json.JSONDecodeError as e:
        flash(f"Error al decodificar JSON para el libro {book_id}: {e}", "danger")
        return None

def _update_book_in_db(book_id: str, updates: dict):
    """Actualiza la información de un libro existente en KeyDB."""
    r = get_redis_client()
    if r is None:
        return False

    key = f"{BOOK_KEY_PREFIX}{book_id}"
    
    try:
        book_json = r.get(key)
        if not book_json:
            flash(f"No se encontró ningún libro con el ID {book_id}.", "warning")
            return False

        book_data = json.loads(book_json) # Deserializa el libro actual
        updated = False
        for field, value in updates.items():
            if book_data.get(field) != value: # Solo actualiza si el valor es diferente
                book_data[field] = value
                updated = True
        
        if updated:
            r.set(key, json.dumps(book_data)) # Serializa y guarda el libro actualizado
            return True
        return False # No hubo cambios para guardar
    except RedisError as e:
        flash(f"Error al actualizar libro: {e}", "danger")
        return False
    except json.JSONDecodeError as e:
        flash(f"Error al decodificar JSON para actualizar libro {book_id}: {e}", "danger")
        return False

def _delete_book_from_db(book_id: str):
    """Elimina un libro de KeyDB por su ID."""
    r = get_redis_client()
    if r is None:
        return False

    key = f"{BOOK_KEY_PREFIX}{book_id}"
    try:
        result = r.delete(key) # Elimina la clave, devuelve 1 si eliminó, 0 si no existía
        return result > 0
    except RedisError as e:
        flash(f"Error al eliminar libro: {e}", "danger")
        return False

# --- Rutas de la Aplicación Flask ---
# Cada función decorada con @app.route maneja una URL específica.

@app.route('/', methods=['GET', 'POST'])
def index():
    """
    Ruta principal de la aplicación.
    Muestra el listado de libros y maneja la búsqueda.
    """
    search_query = request.args.get('search', '').strip() # Obtiene el parámetro de búsqueda de la URL
    books = _get_all_books_from_db() # Obtiene todos los libros

    if search_query:
        # Filtra los libros si hay una consulta de búsqueda
        filtered_books = []
        query_lower = search_query.lower()
        for book in books:
            if (query_lower in book.get('titulo', '').lower() or
                query_lower in book.get('autor', '').lower() or
                (book.get('genero') and query_lower in book['genero'].lower())):
                filtered_books.append(book)
        books = filtered_books # Actualiza la lista de libros a mostrar
        if not books:
            flash(f"No se encontraron libros que coincidan con '{search_query}'.", "info")

    # Renderiza la plantilla index.html, pasándole la lista de libros y la consulta de búsqueda
    return render_template('index.html', books=books, search_query=search_query)

@app.route('/add', methods=['GET', 'POST'])
def add_book_route():
    """
    Ruta para agregar un nuevo libro.
    GET: Muestra el formulario.
    POST: Procesa los datos del formulario y agrega el libro.
    """
    if request.method == 'POST':
        # Obtiene los datos del formulario
        titulo = request.form['titulo'].strip()
        autor = request.form['autor'].strip()
        genero = request.form.get('genero', '').strip()
        leido = request.form.get('leido') == 'on' # Checkbox envía 'on' si está marcado

        if not titulo or not autor:
            flash('El título y el autor son obligatorios.', 'danger')
        else:
            book = _add_book_to_db(titulo, autor, genero if genero else None, leido)
            if book:
                flash(f'Libro "{titulo}" agregado exitosamente!', 'success')
                return redirect(url_for('index')) # Redirige a la página principal tras el éxito
    # Para solicitudes GET o si hay un error en POST, renderiza el formulario
    return render_template('add_book.html')

@app.route('/edit/<book_id>', methods=['GET', 'POST'])
def edit_book_route(book_id):
    """
    Ruta para editar un libro existente.
    GET: Muestra el formulario pre-rellenado con los datos del libro.
    POST: Procesa los datos del formulario y actualiza el libro.
    """
    book = _get_book_by_id_from_db(book_id) # Obtiene el libro por su ID
    if not book:
        flash('Libro no encontrado.', 'danger')
        return redirect(url_for('index'))

    if request.method == 'POST':
        updates = {}
        new_titulo = request.form['titulo'].strip()
        new_autor = request.form['autor'].strip()
        new_genero = request.form.get('genero', '').strip()
        new_leido = request.form.get('leido') == 'on'

        # Valida que los campos obligatorios no estén vacíos
        if not new_titulo or not new_autor:
            flash('El título y el autor son obligatorios.', 'danger')
            # Vuelve a renderizar la página de edición con los datos actuales para que el usuario pueda corregir
            return render_template('edit_book.html', book=book)

        # Prepara el diccionario de actualizaciones
        updates['titulo'] = new_titulo
        updates['autor'] = new_autor
        updates['genero'] = new_genero if new_genero else None
        updates['leido'] = new_leido

        if _update_book_in_db(book_id, updates):
            flash(f'Libro "{new_titulo}" actualizado exitosamente!', 'success')
            return redirect(url_for('index'))
        else:
            flash('No se realizaron cambios o hubo un error al actualizar.', 'info')
            return redirect(url_for('index')) # O podrías volver a renderizar la misma página de edición

    # Para solicitudes GET, renderiza el formulario con los datos actuales del libro
    return render_template('edit_book.html', book=book)

@app.route('/delete/<book_id>', methods=['GET'])
def confirm_delete_route(book_id):
    """
    Ruta para mostrar la página de confirmación antes de eliminar un libro.
    Se accede vía GET desde la lista de libros.
    """
    book = _get_book_by_id_from_db(book_id)
    if not book:
        flash('Libro no encontrado para eliminar.', 'danger')
        return redirect(url_for('index'))
    # Renderiza la plantilla de confirmación, pasándole los detalles del libro
    return render_template('confirm_delete.html', book=book)

@app.route('/delete/<book_id>/confirm', methods=['POST'])
def delete_book_confirmed_route(book_id):
    """
    Ruta para ejecutar la eliminación del libro después de la confirmación.
    Se accede vía POST desde la página de confirmación.
    """
    book = _get_book_by_id_from_db(book_id) # Obtiene el libro para el mensaje flash
    if not book:
        flash('Libro no encontrado para eliminar.', 'danger')
    else:
        if _delete_book_from_db(book_id):
            flash(f'Libro "{book.get("titulo", "Desconocido")}" eliminado exitosamente!', 'success')
        else:
            flash(f'Error al eliminar libro "{book.get("titulo", "Desconocido")}".', 'danger')
    return redirect(url_for('index')) # Siempre redirige a la página principal después de la operación

# --- Gestión del Ciclo de Vida de la Aplicación Flask ---

@app.before_request
def check_db_connection():
    """
    Hook que se ejecuta antes de cada solicitud.
    Verifica la conexión a KeyDB y muestra un mensaje flash si falla.
    Se excluyen las solicitudes a archivos estáticos para evitar errores innecesarios.
    """
    if get_redis_client() is None and request.endpoint != 'static':
        flash("No se pudo establecer conexión con KeyDB. La aplicación podría no funcionar correctamente.", "danger")

@app.teardown_appcontext
def teardown_db(exception):
    """
    Hook que se ejecuta después de cada solicitud y cuando el contexto de la aplicación se cierra.
    Cierra la conexión a KeyDB de forma segura.
    """
    close_db_connection()

# Ejecuta la aplicación Flask si este script se ejecuta directamente
if __name__ == '__main__':
    app.run(debug=True) # debug=True permite recarga automática y mensajes de error detallados