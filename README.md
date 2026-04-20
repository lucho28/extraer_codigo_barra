# Extraer codigo de barra desde pantalla

Aplicacion web con FastAPI para leer codigos de barra directamente desde una captura de pantalla, sin necesidad de imprimir el comprobante.

Este proyecto se creo para escenarios de diferentes bocas de pago, donde se necesita tomar el codigo de barra desde lo que se ve en pantalla y copiarlo rapido para procesarlo.

## Que hace

- Captura una pantalla o ventana desde el navegador.
- Intenta detectar automaticamente codigos de barra de 50 caracteres.
- Permite seleccionar manualmente una zona si la deteccion automatica falla.
- Muestra el resultado en un modal centrado y permite copiar el codigo.
- Tambien permite extraer codigos desde archivos PDF.

## Stack

- Python 3.13
- FastAPI
- Uvicorn
- Jinja2
- Pillow
- PyMuPDF
- zxing-cpp

## Requisitos

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecucion local

Desde la raiz del proyecto:

```bash
uvicorn main:app --reload
```

Abrir en navegador:

- http://127.0.0.1:8000

## Uso rapido

1. Hacer click en Capturar otra ventana.
2. Elegir la ventana objetivo en el selector del navegador.
3. Esperar la deteccion automatica.
4. Si no detecta, usar Seleccionar zona y marcar manualmente el codigo.
5. Copiar el valor detectado.

## Endpoints principales

- GET /: interfaz web
- POST /decode-capture: recibe imagen de captura y devuelve codigos detectados
- POST /upload: recibe un PDF y devuelve codigos detectados

## Notas importantes

- La deteccion es mas estable cuando el codigo de barras se ve nitido y sin blur.
- En escritorios remotos puede haber compresion de imagen; por eso se aplican variantes de preprocesado y escalado.
- El flujo prioriza codigos de 50 caracteres para ajustarse al caso de uso.

## Estructura del proyecto

- main.py
- requirements.txt
- app/services/barcode_reader.py
- app/templates/index.html
- app/static/styles.css

## Despliegue

Para server Linux:

1. Crear entorno virtual
2. Instalar dependencias con requirements.txt
3. Levantar con Uvicorn o detras de Nginx + systemd

Ejemplo simple:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Licencia

Uso interno.
